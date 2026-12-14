"""Build 1km metric grids, Dasymetric census allocation, SQLite DB, GIS exports, and Dianping template."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Optional

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point, box

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from geo_utils import (
    CRS_UTM49N,
    CRS_WGS84,
    resolve_subdistrict,
    to_metric_gdf,
    to_wgs84_gdf,
)


def _minmax_norm(series: pd.Series) -> pd.Series:
    s = series.astype(float)
    s_min, s_max = s.min(), s.max()
    if s_max - s_min < 1e-12:
        return pd.Series(np.zeros(len(s)), index=s.index)
    return (s - s_min) / (s_max - s_min)


def build_1km_grids(
    boundary_wgs: gpd.GeoDataFrame,
    subdistricts_gdf: Optional[gpd.GeoDataFrame],
    anchors_df: Optional[pd.DataFrame],
    min_land_area_km2: float = 0.10,
) -> gpd.GeoDataFrame:
    """Create 1km x 1km EPSG:32649 grids clipped to Nanshan boundary and assign primary subdistrict."""
    boundary_utm = to_metric_gdf(boundary_wgs)
    land_geom = boundary_utm.geometry.union_all()

    minx, miny, maxx, maxy = land_geom.bounds
    # Align grid origin to clean 1000m multiples
    x0 = np.floor(minx / 1000.0) * 1000.0
    y0 = np.floor(miny / 1000.0) * 1000.0

    cells = []
    x = x0
    while x < maxx:
        y = y0
        while y < maxy:
            cell = box(x, y, x + 1000.0, y + 1000.0)
            if cell.intersects(land_geom):
                clipped = cell.intersection(land_geom)
                area_km2 = clipped.area / 1e6
                if area_km2 >= min_land_area_km2 and not clipped.is_empty:
                    cells.append({"land_area_km2": area_km2, "geometry": clipped})
            y += 1000.0
        x += 1000.0

    grids_utm = gpd.GeoDataFrame(cells, crs=CRS_UTM49N)
    # Sort deterministically from north-to-south, west-to-east
    centroids_utm = grids_utm.geometry.centroid
    grids_utm["_cx"] = centroids_utm.x
    grids_utm["_cy"] = centroids_utm.y
    grids_utm = grids_utm.sort_values(by=["_cy", "_cx"], ascending=[False, True]).reset_index(drop=True)
    grids_utm["grid_id"] = [f"NS_G{i + 1:03d}" for i in range(len(grids_utm))]
    grids_utm = grids_utm.drop(columns=["_cx", "_cy"])

    grids_wgs = to_wgs84_gdf(grids_utm)
    # Compute centroids in WGS-84 via UTM centroid projection to avoid geographic centroid warnings
    cent_wgs = to_wgs84_gdf(gpd.GeoDataFrame(geometry=grids_utm.geometry.centroid, crs=CRS_UTM49N))
    grids_wgs["center_lng"] = cent_wgs.geometry.x.round(6)
    grids_wgs["center_lat"] = cent_wgs.geometry.y.round(6)

    grids_wgs["subdistrict_cn"] = [
        resolve_subdistrict(
            float(row["center_lng"]),
            float(row["center_lat"]),
            subdistricts_gdf=subdistricts_gdf,
            anchors_df=anchors_df,
        )
        for _, row in grids_wgs.iterrows()
    ]
    return grids_wgs


def assign_points_to_grids(
    df: pd.DataFrame,
    grids_wgs: gpd.GeoDataFrame,
    subdistricts_gdf: Optional[gpd.GeoDataFrame],
    anchors_df: Optional[pd.DataFrame],
) -> pd.DataFrame:
    """Resolve subdistrict and spatial grid_id for a point DataFrame (lng, lat)."""
    if df.empty:
        out = df.copy()
        out["subdistrict_cn"] = pd.Series(dtype=str)
        out["grid_id"] = pd.Series(dtype=str)
        return out

    pts_gdf = gpd.GeoDataFrame(
        df.copy(),
        geometry=gpd.points_from_xy(df["lng"], df["lat"]),
        crs=CRS_WGS84,
    )
    joined = gpd.sjoin(pts_gdf, grids_wgs[["grid_id", "geometry"]], how="left", predicate="within")
    # Handle duplicate matches on exact grid boundary by keeping first
    joined = joined[~joined.index.duplicated(keep="first")].copy()

    # Nearest grid fallback for points near coastline/boundary
    missing_mask = joined["grid_id"].isna()
    if missing_mask.any():
        grids_utm = to_metric_gdf(grids_wgs[["grid_id", "geometry"]])
        pts_missing_utm = to_metric_gdf(joined.loc[missing_mask, ["geometry"]])
        nearest = gpd.sjoin_nearest(pts_missing_utm, grids_utm, how="left")
        nearest = nearest[~nearest.index.duplicated(keep="first")]
        joined.loc[missing_mask, "grid_id"] = nearest["grid_id"].values

    subdistricts = []
    for _, row in joined.iterrows():
        hint = f"{row.get('township', '')} {row.get('address', '')}"
        sub = resolve_subdistrict(
            float(row["lng"]),
            float(row["lat"]),
            subdistricts_gdf=subdistricts_gdf,
            anchors_df=anchors_df,
            text_hint=hint,
        )
        subdistricts.append(sub)
    joined["subdistrict_cn"] = subdistricts
    return pd.DataFrame(joined.drop(columns=["geometry", "index_right"], errors="ignore"))


def allocate_dasymetric_population(grids_wgs: gpd.GeoDataFrame, census_df: pd.DataFrame) -> gpd.GeoDataFrame:
    """Allocate 7th Census subdistrict population to grids proportional to residential POIs (area fallback)."""
    grids = grids_wgs.copy()
    grids["est_population"] = 0.0

    pop_map = dict(zip(census_df["subdistrict_cn"], census_df["population"]))
    for sub_name, total_pop in pop_map.items():
        mask = grids["subdistrict_cn"] == sub_name
        if not mask.any():
            continue
        res_counts = grids.loc[mask, "residential_poi_count"].astype(float)
        if res_counts.sum() > 0:
            weights = res_counts / res_counts.sum()
        else:
            areas = grids.loc[mask, "land_area_km2"].astype(float)
            weights = areas / areas.sum()
        grids.loc[mask, "est_population"] = weights * float(total_pop)

    grids["pop_density"] = grids["est_population"] / grids["land_area_km2"]
    return grids


def compute_preliminary_scores(grids: gpd.GeoDataFrame) -> pd.DataFrame:
    """Compute default-weighted (0.25/0.30/0.25/0.20) macro scores and S/A/B/C grades."""
    score_pop = _minmax_norm(grids["pop_density"])
    score_office = _minmax_norm(grids["office_poi_count"])
    metro_prox = 1.0 / (1.0 + grids["nearest_metro_m"].fillna(3000.0) / 500.0)
    score_metro = _minmax_norm(metro_prox)
    score_comp = _minmax_norm(grids["competitor_count"])

    total_score = 0.25 * score_pop + 0.30 * score_office + 0.25 * score_metro + 0.20 * score_comp

    # Rank-based S/A/B/C grading (top 10% S, next 20% A, next 35% B, bottom 35% C)
    pct_rank = total_score.rank(pct=True, method="min")
    grades = np.where(
        pct_rank >= 0.90,
        "S",
        np.where(pct_rank >= 0.70, "A", np.where(pct_rank >= 0.35, "B", "C")),
    )
    luckin_gap = ((np.isin(grades, ["S", "A"])) & (grids["luckin_count"] == 0)).astype(int)

    return pd.DataFrame(
        {
            "grid_id": grids["grid_id"].values,
            "score_pop": score_pop.round(4).values,
            "score_office": score_office.round(4).values,
            "score_metro": score_metro.round(4).values,
            "score_comp": score_comp.round(4).values,
            "total_score": total_score.round(4).values,
            "grade": grades,
            "luckin_gap_flag": luckin_gap,
        }
    )


def select_stratified_dianping_sample(
    stores_df: pd.DataFrame,
    scores_df: pd.DataFrame,
    target_n: int = 30,
    seed: int = 42,
) -> pd.DataFrame:
    """Select a stratified sample of up to 30 Luckin stores balanced across subdistricts & grades."""
    luckin = stores_df[stores_df["brand"] == "Luckin"].copy()
    if luckin.empty:
        return pd.DataFrame(
            columns=[
                "store_id",
                "store_name",
                "brand",
                "subdistrict_cn",
                "prelim_grade",
                "lng",
                "lat",
                "address",
                "dianping_review_count",
                "dianping_rating",
                "store_scene_note",
                "collected_date",
            ]
        )

    luckin = luckin.merge(scores_df[["grid_id", "grade"]], on="grid_id", how="left")
    luckin["prelim_grade"] = luckin["grade"].fillna("C")

    if len(luckin) <= target_n:
        sampled = luckin.copy()
    else:
        # Proportional stratified allocation by (subdistrict_cn, prelim_grade)
        rng = np.random.default_rng(seed)
        luckin["_rand"] = rng.random(len(luckin))
        first_pick = (
            luckin.sort_values("_rand")
            .groupby(["subdistrict_cn", "prelim_grade"], as_index=False)
            .head(1)
            .reset_index(drop=True)
        )
        if len(first_pick) >= target_n:
            sampled = first_pick.nsmallest(target_n, "_rand")
        else:
            remaining_needed = target_n - len(first_pick)
            rest = luckin[~luckin["store_id"].isin(first_pick["store_id"])]
            extra = rest.nsmallest(remaining_needed, "_rand")
            sampled = pd.concat([first_pick, extra], ignore_index=True)

    sampled = sampled.sort_values(["subdistrict_cn", "prelim_grade", "store_id"]).reset_index(drop=True)
    return pd.DataFrame(
        {
            "store_id": sampled["store_id"],
            "store_name": sampled["name"],
            "brand": sampled["brand"],
            "subdistrict_cn": sampled["subdistrict_cn"],
            "prelim_grade": sampled["prelim_grade"],
            "lng": sampled["lng"],
            "lat": sampled["lat"],
            "address": sampled["address"].fillna(""),
            "dianping_review_count": "",
            "dianping_rating": "",
            "store_scene_note": "",
            "collected_date": "",
        }
    )


def run_pipeline(raw_dir: Path, out_dir: Path, manual_dir: Path, sql_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    manual_dir.mkdir(parents=True, exist_ok=True)

    boundary_wgs = gpd.read_file(raw_dir / "nanshan_boundary.geojson")
    census_df = pd.read_csv(raw_dir / "nanshan_subdistricts_census7.csv")

    sub_path = raw_dir / "nanshan_subdistricts.geojson"
    subdistricts_gdf = gpd.read_file(sub_path) if sub_path.exists() else None
    anchors_path = raw_dir / "nanshan_subdistrict_anchors.csv"
    anchors_df = pd.read_csv(anchors_path) if anchors_path.exists() else None

    stores_path = raw_dir / "coffee_stores_amap.csv"
    env_path = raw_dir / "environment_pois_amap.csv"
    stores_raw = pd.read_csv(stores_path) if stores_path.exists() else pd.DataFrame(
        columns=["store_id", "brand", "name", "amap_typecode", "address", "township", "lng", "lat"]
    )
    env_raw = pd.read_csv(env_path) if env_path.exists() else pd.DataFrame(
        columns=["poi_id", "name", "category", "amap_typecode", "address", "township", "lng", "lat"]
    )

    grids_wgs = build_1km_grids(boundary_wgs, subdistricts_gdf, anchors_df)
    stores_df = assign_points_to_grids(stores_raw, grids_wgs, subdistricts_gdf, anchors_df)
    env_df = assign_points_to_grids(env_raw, grids_wgs, subdistricts_gdf, anchors_df)

    # Aggregate POI & store counts per grid
    for cat, col in [
        ("office", "office_poi_count"),
        ("residential", "residential_poi_count"),
        ("metro", "metro_count"),
    ]:
        counts = env_df[env_df["category"] == cat].groupby("grid_id").size()
        grids_wgs[col] = grids_wgs["grid_id"].map(counts).fillna(0).astype(int)

    luckin_counts = stores_df[stores_df["brand"] == "Luckin"].groupby("grid_id").size()
    comp_counts = stores_df[stores_df["brand"] != "Luckin"].groupby("grid_id").size()
    grids_wgs["luckin_count"] = grids_wgs["grid_id"].map(luckin_counts).fillna(0).astype(int)
    grids_wgs["competitor_count"] = grids_wgs["grid_id"].map(comp_counts).fillna(0).astype(int)

    # Metric distance from each grid centroid to nearest metro POI
    metro_df = env_df[env_df["category"] == "metro"]
    if not metro_df.empty:
        metro_utm = to_metric_gdf(
            gpd.GeoDataFrame(metro_df, geometry=gpd.points_from_xy(metro_df["lng"], metro_df["lat"]), crs=CRS_WGS84)
        )
        grid_cent_utm = to_metric_gdf(
            gpd.GeoDataFrame(
                grids_wgs[["grid_id"]],
                geometry=gpd.points_from_xy(grids_wgs["center_lng"], grids_wgs["center_lat"]),
                crs=CRS_WGS84,
            )
        )
        metro_union = metro_utm.geometry.union_all()
        grids_wgs["nearest_metro_m"] = grid_cent_utm.geometry.distance(metro_union).round(1).values
    else:
        grids_wgs["nearest_metro_m"] = np.nan

    # Dasymetric population allocation
    grids_wgs = allocate_dasymetric_population(grids_wgs, census_df)
    scores_df = compute_preliminary_scores(grids_wgs)

    # Stratified 30-store Dianping sample template
    sample_df = select_stratified_dianping_sample(stores_df, scores_df, target_n=30)
    sample_ids = set(sample_df["store_id"].tolist())
    stores_df["is_sample_candidate"] = stores_df["store_id"].isin(sample_ids).astype(int)

    # Write SQLite database
    db_path = out_dir / "luckin_nanshan.db"
    if db_path.exists():
        db_path.unlink()

    schema_sql = (sql_dir / "01_schema.sql").read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema_sql)

        census_df.to_sql("subdistricts", conn, if_exists="append", index=False)

        grids_sql = pd.DataFrame(
            {
                "grid_id": grids_wgs["grid_id"],
                "subdistrict_cn": grids_wgs["subdistrict_cn"],
                "center_lng": grids_wgs["center_lng"],
                "center_lat": grids_wgs["center_lat"],
                "land_area_km2": grids_wgs["land_area_km2"].round(4),
                "est_population": grids_wgs["est_population"].round(2),
                "pop_density": grids_wgs["pop_density"].round(2),
                "office_poi_count": grids_wgs["office_poi_count"],
                "residential_poi_count": grids_wgs["residential_poi_count"],
                "metro_count": grids_wgs["metro_count"],
                "nearest_metro_m": grids_wgs["nearest_metro_m"],
                "competitor_count": grids_wgs["competitor_count"],
                "luckin_count": grids_wgs["luckin_count"],
                "geometry_wkt": grids_wgs.geometry.to_wkt(),
            }
        )
        grids_sql.to_sql("grids_1km", conn, if_exists="append", index=False)

        if not env_df.empty:
            pois_sql = env_df[
                ["poi_id", "name", "category", "amap_typecode", "address", "township", "subdistrict_cn", "lng", "lat", "grid_id"]
            ]
            pois_sql.to_sql("pois_raw", conn, if_exists="append", index=False)

        if not stores_df.empty:
            stores_sql = stores_df[
                ["store_id", "brand", "name", "address", "township", "subdistrict_cn", "lng", "lat", "grid_id", "is_sample_candidate"]
            ]
            stores_sql.to_sql("coffee_stores", conn, if_exists="append", index=False)

        scores_df.to_sql("grid_scores", conn, if_exists="append", index=False)
        conn.commit()
    finally:
        conn.close()

    # Export QGIS-ready GeoPackage and GeoJSON
    grids_export = grids_wgs.merge(scores_df, on="grid_id", how="left")
    grids_export.to_file(out_dir / "nanshan_grids_1km.geojson", driver="GeoJSON")
    grids_export.to_file(out_dir / "nanshan_grids_1km.gpkg", layer="grids_1km", driver="GPKG")

    # Export Dianping manual template CSV
    sample_df.to_csv(manual_dir / "dianping_samples_template.csv", index=False, encoding="utf-8-sig")

    print(f"Built {len(grids_wgs)} 1km grids -> {db_path}")
    print(f"Total allocated population: {grids_wgs['est_population'].sum():,.0f}")
    print(f"Exported GeoJSON/GPKG -> {out_dir}")
    print(f"Generated {len(sample_df)}-store Dianping template -> {manual_dir / 'dianping_samples_template.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 1km grids, SQLite DB, and Dianping template.")
    parser.add_argument("--raw-dir", type=Path, default=ROOT_DIR / "data" / "raw")
    parser.add_argument("--out-dir", type=Path, default=ROOT_DIR / "data" / "processed")
    parser.add_argument("--manual-dir", type=Path, default=ROOT_DIR / "data" / "manual")
    parser.add_argument("--sql-dir", type=Path, default=ROOT_DIR / "sql")
    args = parser.parse_args()
    run_pipeline(args.raw_dir, args.out_dir, args.manual_dir, args.sql_dir)


if __name__ == "__main__":
    main()
