"""Fetch and validate Shenzhen Nanshan District boundary and subdistrict polygons."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from scipy.spatial import Voronoi
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from geo_utils import (
    CRS_UTM49N,
    CRS_WGS84,
    to_metric_gdf,
    to_wgs84_gdf,
    transform_geometry_gcj02_to_wgs84,
)

DATAV_NANSHAN_URL = "https://geo.datav.aliyun.com/areas_v3/bound/440305.json"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"

RAW_DIR = ROOT_DIR / "data" / "raw"
BOUNDARY_OUT = RAW_DIR / "nanshan_boundary.geojson"
SUBDISTRICTS_OUT = RAW_DIR / "nanshan_subdistricts.geojson"
ANCHORS_CSV = RAW_DIR / "nanshan_subdistrict_anchors.csv"
CENSUS_CSV = RAW_DIR / "nanshan_subdistricts_census7.csv"


def fetch_nanshan_boundary() -> gpd.GeoDataFrame:
    """Fetch Nanshan District (440305) boundary from Aliyun DataV GeoAtlas and convert GCJ-02 -> WGS-84."""
    print(f"Fetching Nanshan boundary from {DATAV_NANSHAN_URL} ...")
    resp = requests.get(DATAV_NANSHAN_URL, timeout=20)
    resp.raise_for_status()
    geojson_data = resp.json()

    features = geojson_data.get("features", [])
    if not features:
        raise ValueError("DataV GeoJSON returned no features.")

    geoms_wgs84 = []
    for feat in features:
        geom_gcj = shape(feat["geometry"])
        geom_wgs = transform_geometry_gcj02_to_wgs84(geom_gcj)
        if not geom_wgs.is_valid:
            geom_wgs = make_valid(geom_wgs)
        geoms_wgs84.append(geom_wgs)

    merged_geom = unary_union(geoms_wgs84)
    if not merged_geom.is_valid:
        merged_geom = make_valid(merged_geom)

    gdf_wgs = gpd.GeoDataFrame(
        [
            {
                "adcode": "440305",
                "name": "南山区",
                "name_en": "Nanshan District",
                "source": "Aliyun DataV GeoAtlas v3 (GCJ-02 converted to WGS-84)",
                "geometry": merged_geom,
            }
        ],
        crs=CRS_WGS84,
    )

    gdf_utm = to_metric_gdf(gdf_wgs)
    area_km2 = float(gdf_utm.geometry.area.iloc[0]) / 1e6
    centroid = merged_geom.centroid
    print(f"  Centroid (WGS-84): ({centroid.x:.4f}, {centroid.y:.4f})")
    print(f"  Area (EPSG:32649): {area_km2:.2f} km^2")

    if not (160.0 <= area_km2 <= 230.0):
        raise ValueError(f"Unexpected Nanshan boundary area: {area_km2:.2f} km^2")
    if not (113.85 <= centroid.x <= 114.02 and 22.45 <= centroid.y <= 22.62):
        raise ValueError(f"Unexpected Nanshan centroid: ({centroid.x}, {centroid.y})")

    gdf_wgs["area_km2"] = round(area_km2, 2)
    gdf_wgs.to_file(BOUNDARY_OUT, driver="GeoJSON")
    print(f"  Saved canonical WGS-84 boundary -> {BOUNDARY_OUT}")
    return gdf_wgs


def try_fetch_osm_subdistricts(boundary_wgs: gpd.GeoDataFrame) -> Optional[gpd.GeoDataFrame]:
    """Attempt to fetch the 8 Nanshan subdistrict polygons from OSM Overpass API within 20s."""
    census_df = pd.read_csv(CENSUS_CSV)
    expected_names = set(census_df["subdistrict_cn"].tolist())

    minx, miny, maxx, maxy = boundary_wgs.total_bounds
    query = f"""
    [out:json][timeout:18];
    (
      relation["boundary"="administrative"]["admin_level"~"^(8|9)$"]({miny},{minx},{maxy},{maxx});
    );
    out geom;
    """
    print("Querying OSM Overpass API for Nanshan subdistrict polygons (timeout <= 20s) ...")
    try:
        resp = requests.post(OVERPASS_URL, data={"data": query}, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        print(f"  OSM Overpass unavailable or timed out ({exc}). Using Voronoi fallback.")
        return None

    elements = data.get("elements", [])
    found: Dict[str, List[Polygon]] = {}
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name", "")
        matched = next((n for n in expected_names if n in name), None)
        if not matched:
            continue
        # Simple outer ring assembly from members if present
        members = el.get("members", [])
        outer_coords = []
        for m in members:
            if m.get("role") == "outer" and "geometry" in m:
                pts = [(p["lon"], p["lat"]) for p in m["geometry"]]
                if len(pts) >= 4 and pts[0] == pts[-1]:
                    outer_coords.append(Polygon(pts))
        if outer_coords:
            found.setdefault(matched, []).extend(outer_coords)

    if len(found) < 8:
        print(f"  OSM returned {len(found)}/8 clean subdistrict polygons. Using Voronoi fallback.")
        return None

    rows = []
    boundary_geom = boundary_wgs.geometry.iloc[0]
    for name, polys in found.items():
        geom = unary_union(polys).intersection(boundary_geom)
        if not geom.is_valid:
            geom = make_valid(geom)
        if geom.is_empty:
            return None
        rows.append(
            {
                "subdistrict_cn": name,
                "geometry_source": "osm_overpass",
                "geometry": geom,
            }
        )

    gdf = gpd.GeoDataFrame(rows, crs=CRS_WGS84)
    return gdf


def build_voronoi_subdistricts(boundary_wgs: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Build documented Voronoi-clipped-to-Nanshan subdistrict polygons from verified office anchors."""
    anchors = pd.read_csv(ANCHORS_CSV)
    census = pd.read_csv(CENSUS_CSV)
    merged = anchors.merge(census[["subdistrict_cn", "population", "ref_area_km2"]], on="subdistrict_cn")

    boundary_utm = to_metric_gdf(boundary_wgs).geometry.iloc[0]
    anchors_gdf = gpd.GeoDataFrame(
        merged,
        geometry=gpd.points_from_xy(merged["lng"], merged["lat"]),
        crs=CRS_WGS84,
    )
    anchors_utm = to_metric_gdf(anchors_gdf)
    pts = np.array([(geom.x, geom.y) for geom in anchors_utm.geometry])

    # Add 4 far bounding points so all 8 subdistrict Voronoi cells are finite closed polygons
    minx, miny, maxx, maxy = boundary_utm.bounds
    pad = max(maxx - minx, maxy - miny) * 5.0
    far_pts = np.array(
        [
            [minx - pad, miny - pad],
            [maxx + pad, miny - pad],
            [maxx + pad, maxy + pad],
            [minx - pad, maxy + pad],
        ]
    )
    all_pts = np.vstack([pts, far_pts])
    vor = Voronoi(all_pts)

    rows = []
    for idx, row in anchors_utm.iterrows():
        region_idx = vor.point_region[idx]
        vertex_indices = vor.regions[region_idx]
        if -1 in vertex_indices or len(vertex_indices) < 3:
            raise RuntimeError(f"Unexpected unbounded Voronoi cell for {row['subdistrict_cn']}")
        poly_utm = Polygon([vor.vertices[v] for v in vertex_indices])
        clipped_utm = poly_utm.intersection(boundary_utm)
        if not clipped_utm.is_valid:
            clipped_utm = make_valid(clipped_utm)
        rows.append(
            {
                "subdistrict_cn": row["subdistrict_cn"],
                "subdistrict_en": row["subdistrict_en"],
                "population": int(row["population"]),
                "ref_area_km2": float(row["ref_area_km2"]),
                "voronoi_area_km2": round(clipped_utm.area / 1e6, 2),
                "geometry_source": "voronoi_fallback_from_anchors",
                "geometry": clipped_utm,
            }
        )

    gdf_utm = gpd.GeoDataFrame(rows, crs=CRS_UTM49N)
    return to_wgs84_gdf(gdf_utm)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    boundary_wgs = fetch_nanshan_boundary()

    subdistricts_wgs = try_fetch_osm_subdistricts(boundary_wgs)
    if subdistricts_wgs is None:
        subdistricts_wgs = build_voronoi_subdistricts(boundary_wgs)

    subdistricts_wgs.to_file(SUBDISTRICTS_OUT, driver="GeoJSON")
    print(f"  Saved 8 subdistricts ({subdistricts_wgs['geometry_source'].iloc[0]}) -> {SUBDISTRICTS_OUT}")


if __name__ == "__main__":
    main()
