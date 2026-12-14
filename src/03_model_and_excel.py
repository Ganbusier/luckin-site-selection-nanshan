"""Phase 3A-1: SQLite Dianping backfill, 500m exact Euclidean features, and macro/micro modeling.

Idempotently rebuilds ONLY `dianping_samples` and `store_buffer_features` in
`data/processed/luckin_nanshan.db` (matching `sql/01_schema.sql`), computes exact
EPSG:32649 500m micro-location features, runs macro blue-ocean analysis and micro OLS
plus sensitivity checks, persists results to SQLite, and exports Stage 3 JSON/CSV files.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import pearsonr, spearmanr
from statsmodels.stats.stattools import jarque_bera

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from geo_utils import CRS_WGS84, to_metric_gdf

DB_PATH = ROOT_DIR / "data" / "processed" / "luckin_nanshan.db"
SAMPLES_CSV = ROOT_DIR / "data" / "manual" / "dianping_samples.csv"
OUT_DIR = ROOT_DIR / "data" / "processed"
DEFAULT_XLSX_PATH = ROOT_DIR / "outputs" / "excel" / "Nanshan_Luckin_Site_Selection_Model.xlsx"

BUFFER_RADIUS_M = 500.0
FEATURE_COLS: List[str] = [
    "office_500m", "residential_500m", "metro_500m",
    "nearest_metro_m", "competitor_500m", "luckin_500m",
]
CORE_TABLES: Tuple[str, ...] = (
    "subdistricts", "grids_1km", "pois_raw", "coffee_stores", "grid_scores",
)

DDL_DIANPING_SAMPLES = """
CREATE TABLE dianping_samples (
    store_id               TEXT PRIMARY KEY REFERENCES coffee_stores(store_id),
    store_name             TEXT NOT NULL,
    subdistrict_cn         TEXT NOT NULL REFERENCES subdistricts(subdistrict_cn),
    prelim_grade           TEXT,
    dianping_review_count  INTEGER,
    dianping_rating        REAL,
    store_scene_note       TEXT,
    collected_date         TEXT,
    data_source            TEXT DEFAULT 'dianping',
    comment                TEXT
);"""

DDL_STORE_BUFFER_FEATURES = """
CREATE TABLE store_buffer_features (
    store_id           TEXT PRIMARY KEY REFERENCES coffee_stores(store_id),
    buffer_radius_m    INTEGER NOT NULL DEFAULT 500,
    office_500m        INTEGER NOT NULL DEFAULT 0,
    residential_500m   INTEGER NOT NULL DEFAULT 0,
    metro_500m         INTEGER NOT NULL DEFAULT 0,
    nearest_metro_m    REAL,
    competitor_500m    INTEGER NOT NULL DEFAULT 0,
    luckin_500m        INTEGER NOT NULL DEFAULT 0,
    predicted_reviews  REAL,
    residual_reviews   REAL
);"""


def _snapshot_core_counts(conn: sqlite3.Connection) -> Dict[str, int]:
    return {t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for t in CORE_TABLES}


def _opt_str(val: Any, default: Optional[str] = None) -> Optional[str]:
    if pd.isna(val) or str(val).strip() == "":
        return default
    return str(val).strip()


def rebuild_stage3_tables(conn: sqlite3.Connection, samples_df: pd.DataFrame) -> None:
    """Idempotently rebuild only `dianping_samples` and `store_buffer_features`."""
    before = _snapshot_core_counts(conn)
    conn.execute("PRAGMA foreign_keys = ON;")

    existing_ids = {r[0] for r in conn.execute("SELECT store_id FROM coffee_stores").fetchall()}
    missing_ids = sorted(set(samples_df["store_id"].astype(str)) - existing_ids)
    if missing_ids:
        raise ValueError(f"Sample store_id(s) not found in coffee_stores: {missing_ids}")

    rows = [
        (
            str(r["store_id"]), str(r["store_name"]), str(r["subdistrict_cn"]),
            _opt_str(r.get("prelim_grade")), int(r["dianping_review_count"]),
            float(r["dianping_rating"]), _opt_str(r.get("store_scene_note")),
            _opt_str(r.get("collected_date")), _opt_str(r.get("data_source"), "dianping"),
            _opt_str(r.get("comment")),
        )
        for _, r in samples_df.iterrows()
    ]
    with conn:
        conn.execute("DROP TABLE IF EXISTS store_buffer_features;")
        conn.execute("DROP TABLE IF EXISTS dianping_samples;")
        conn.execute(DDL_DIANPING_SAMPLES)
        conn.execute(DDL_STORE_BUFFER_FEATURES)
        conn.executemany(
            """INSERT INTO dianping_samples (
                store_id, store_name, subdistrict_cn, prelim_grade,
                dianping_review_count, dianping_rating, store_scene_note,
                collected_date, data_source, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )

    after = _snapshot_core_counts(conn)
    if before != after:
        raise RuntimeError(f"Core table counts changed unexpectedly: {before} -> {after}")


def compute_store_buffer_features(conn: sqlite3.Connection, samples_df: pd.DataFrame) -> pd.DataFrame:
    """Compute exact 500m Euclidean micro-location features in EPSG:32649."""
    pois = pd.read_sql_query("SELECT poi_id, category, lng, lat FROM pois_raw", conn)
    stores = pd.read_sql_query(
        "SELECT store_id, brand, name, subdistrict_cn, lng, lat, grid_id FROM coffee_stores", conn
    )
    sample_meta = samples_df.drop(columns=["lng", "lat"], errors="ignore").merge(
        stores[["store_id", "lng", "lat", "grid_id"]], on="store_id", how="left", validate="one_to_one"
    )

    to_utm = lambda df: to_metric_gdf(
        gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["lng"], df["lat"]), crs=CRS_WGS84)
    )
    pois_utm, stores_utm, samples_utm = to_utm(pois), to_utm(stores), to_utm(sample_meta)
    office_utm = pois_utm[pois_utm["category"] == "office"]
    res_utm = pois_utm[pois_utm["category"] == "residential"]
    metro_utm = pois_utm[pois_utm["category"] == "metro"]
    comp_utm = stores_utm[stores_utm["brand"] != "Luckin"]
    luckin_utm = stores_utm[stores_utm["brand"] == "Luckin"]

    feat_rows = []
    for _, row in samples_utm.iterrows():
        pt, sid = row.geometry, str(row["store_id"])
        metro_dists = metro_utm.geometry.distance(pt)
        other_luckin = luckin_utm[luckin_utm["store_id"] != sid]
        feat_rows.append({
            "store_id": sid,
            "buffer_radius_m": int(BUFFER_RADIUS_M),
            "office_500m": int((office_utm.geometry.distance(pt) <= BUFFER_RADIUS_M).sum()),
            "residential_500m": int((res_utm.geometry.distance(pt) <= BUFFER_RADIUS_M).sum()),
            "metro_500m": int((metro_dists <= BUFFER_RADIUS_M).sum()),
            "nearest_metro_m": round(float(metro_dists.min()), 2) if not metro_utm.empty else None,
            "competitor_500m": int((comp_utm.geometry.distance(pt) <= BUFFER_RADIUS_M).sum()),
            "luckin_500m": int((other_luckin.geometry.distance(pt) <= BUFFER_RADIUS_M).sum()),
        })
    return sample_meta.merge(pd.DataFrame(feat_rows), on="store_id", how="left", validate="one_to_one")


def analyze_macro_location(conn: sqlite3.Connection) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """Summarize 240 1km grids by S/A/B/C grade and rank blue-ocean candidate grids."""
    grids = pd.read_sql_query(
        """SELECT g.grid_id, g.subdistrict_cn, gs.grade, gs.total_score,
                  gs.score_pop, gs.score_office, gs.score_metro, gs.score_comp,
                  gs.luckin_gap_flag, g.land_area_km2, g.est_population, g.pop_density,
                  g.office_poi_count, g.residential_poi_count, g.metro_count,
                  g.nearest_metro_m, g.competitor_count, g.luckin_count,
                  g.center_lng, g.center_lat
           FROM grids_1km g JOIN grid_scores gs ON g.grid_id = gs.grid_id""",
        conn,
    )
    poi_cafe = pd.read_sql_query(
        """SELECT grid_id, SUM(CASE WHEN category = 'cafe_all' THEN 1 ELSE 0 END) AS all_cafe_pois
           FROM pois_raw WHERE grid_id IS NOT NULL GROUP BY grid_id""",
        conn,
    )
    grids = grids.merge(poi_cafe, on="grid_id", how="left")
    grids["all_cafe_pois"] = grids["all_cafe_pois"].fillna(0).astype(int)

    grade_summary = []
    for grade in ("S", "A", "B", "C"):
        sub = grids[grids["grade"] == grade]
        pop_sum, lk_sum = float(sub["est_population"].sum()), int(sub["luckin_count"].sum())
        grade_summary.append({
            "grade": grade,
            "grid_count": int(len(sub)),
            "total_land_km2": round(float(sub["land_area_km2"].sum()), 2),
            "total_est_pop": round(pop_sum, 1),
            "total_luckin_stores": lk_sum,
            "total_competitor_stores": int(sub["competitor_count"].sum()),
            "luckin_gap_grids": int(sub["luckin_gap_flag"].sum()),
            "avg_total_score": round(float(sub["total_score"].mean()), 4) if len(sub) else 0.0,
            "luckin_per_100k_pop": round(100000.0 * lk_sum / pop_sum, 2) if pop_sum > 0 else 0.0,
        })

    blue_ocean = (
        grids[grids["luckin_gap_flag"] == 1].sort_values("total_score", ascending=False).reset_index(drop=True)
    )
    blue_ocean.insert(0, "rank", np.arange(1, len(blue_ocean) + 1))
    blue_ocean["is_top5"] = blue_ocean["rank"] <= 5

    top5_cols = [
        "rank", "grid_id", "subdistrict_cn", "grade", "total_score", "est_population",
        "office_poi_count", "residential_poi_count", "metro_count", "nearest_metro_m",
        "competitor_count", "all_cafe_pois", "center_lng", "center_lat",
    ]
    top5 = blue_ocean.head(5)[top5_cols].to_dict(orient="records")
    for rec in top5:
        rec["total_score"] = round(float(rec["total_score"]), 4)
        rec["est_population"] = round(float(rec["est_population"]), 1)
        if rec["nearest_metro_m"] is not None:
            rec["nearest_metro_m"] = round(float(rec["nearest_metro_m"]), 1)

    return {
        "total_grids": int(len(grids)),
        "blue_ocean_count": int(len(blue_ocean)),
        "grade_summary": grade_summary,
        "top5_blue_ocean_grids": top5,
    }, blue_ocean


def fit_ols_model(df: pd.DataFrame, x_cols: List[str], log_target: bool) -> Tuple[Dict[str, Any], pd.Series]:
    """Fit statsmodels OLS on raw or log1p(dianping_review_count) and return stats + predictions."""
    y_raw = df["dianping_review_count"].astype(float)
    y = np.log1p(y_raw) if log_target else y_raw
    X = sm.add_constant(df[x_cols].astype(float), has_constant="add")
    res = sm.OLS(y, X).fit()

    pred_reviews = pd.Series(
        np.expm1(res.fittedvalues) if log_target else res.fittedvalues, index=df.index, dtype=float
    )
    err = y_raw - pred_reviews
    _, jb_p, skew, kurt = jarque_bera(res.resid)
    conf = res.conf_int()

    coefs = {
        str(k): {
            "coef": round(float(res.params[k]), 6),
            "coef_exact": float(res.params[k]),
            "std_err": round(float(res.bse[k]), 6),
            "t_stat": round(float(res.tvalues[k]), 4),
            "p_value": round(float(res.pvalues[k]), 6),
            "ci_low": round(float(conf.loc[k, 0]), 6),
            "ci_high": round(float(conf.loc[k, 1]), 6),
        }
        for k in res.params.index
    }
    return {
        "n_obs": int(res.nobs),
        "target": "log1p(dianping_review_count)" if log_target else "dianping_review_count",
        "log_target": log_target,
        "features": list(x_cols),
        "r_squared": round(float(res.rsquared), 4),
        "adj_r_squared": round(float(res.rsquared_adj), 4),
        "f_statistic": round(float(res.fvalue), 4) if res.fvalue is not None else None,
        "f_pvalue": round(float(res.f_pvalue), 6) if res.f_pvalue is not None else None,
        "aic": round(float(res.aic), 2),
        "bic": round(float(res.bic), 2),
        "rmse_reviews": round(float(np.sqrt(np.mean(err ** 2))), 2),
        "mae_reviews": round(float(np.mean(np.abs(err))), 2),
        "resid_jarque_bera_p": round(float(jb_p), 6),
        "resid_skew": round(float(skew), 4),
        "resid_kurtosis": round(float(kurt), 4),
        "coefficients": coefs,
    }, pred_reviews


def analyze_micro_location(store_df: pd.DataFrame) -> Tuple[Dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Run Pearson/Spearman correlations, primary OLS (raw vs log1p), and sensitivity checks."""
    df = store_df.copy()
    df["log1p_reviews"] = np.log1p(df["dianping_review_count"].astype(float))
    df["is_amap_fallback"] = (df["data_source"] == "amap_fallback").astype(int)

    correlations = {}
    for col in FEATURE_COLS:
        r_raw, p_raw = pearsonr(df[col], df["dianping_review_count"])
        r_log, p_log = pearsonr(df[col], df["log1p_reviews"])
        rho, p_rho = spearmanr(df[col], df["dianping_review_count"])
        correlations[col] = {
            "pearson_raw_r": round(float(r_raw), 4), "pearson_raw_p": round(float(p_raw), 6),
            "pearson_log1p_r": round(float(r_log), 4), "pearson_log1p_p": round(float(p_log), 6),
            "spearman_rho": round(float(rho), 4), "spearman_p": round(float(p_rho), 6),
        }

    df_23 = df[df["data_source"] == "dianping"].copy()
    dummy_cols = FEATURE_COLS + ["is_amap_fallback"]
    m30_raw, pred_30_raw = fit_ols_model(df, FEATURE_COLS, log_target=False)
    m30_log, pred_30_log = fit_ols_model(df, FEATURE_COLS, log_target=True)
    m23_raw, _ = fit_ols_model(df_23, FEATURE_COLS, log_target=False)
    m23_log, _ = fit_ols_model(df_23, FEATURE_COLS, log_target=True)
    m30_dum_raw, _ = fit_ols_model(df, dummy_cols, log_target=False)
    m30_dum_log, _ = fit_ols_model(df, dummy_cols, log_target=True)

    use_log = (m30_log["adj_r_squared"] >= m30_raw["adj_r_squared"]) and (
        m30_log["resid_jarque_bera_p"] >= m30_raw["resid_jarque_bera_p"]
        or float(df["dianping_review_count"].skew()) > 1.0
    )
    primary_key = "ols_30_log1p" if use_log else "ols_30_raw"
    df["predicted_reviews"] = (pred_30_log if use_log else pred_30_raw).round(2)
    df["residual_reviews"] = (df["dianping_review_count"].astype(float) - df["predicted_reviews"]).round(2)
    df["abs_residual"] = df["residual_reviews"].abs().round(2)

    top3_cols = [
        "store_id", "store_name", "subdistrict_cn", "prelim_grade", "data_source",
        "dianping_review_count", "dianping_rating", "predicted_reviews",
        "residual_reviews", "abs_residual", "store_scene_note",
    ] + FEATURE_COLS
    top3_df = df.sort_values("abs_residual", ascending=False).head(3).reset_index(drop=True)[top3_cols]

    reason = (
        f"Selected log1p(reviews): higher Adj-R2 ({m30_log['adj_r_squared']:.4f} vs {m30_raw['adj_r_squared']:.4f}), "
        f"better normality (JB p={m30_log['resid_jarque_bera_p']:.4f} vs {m30_raw['resid_jarque_bera_p']:.4f}), "
        f"handles skewness ({float(df['dianping_review_count'].skew()):.2f}), guarantees positive predictions."
        if use_log
        else f"Selected raw reviews: higher Adj-R2 ({m30_raw['adj_r_squared']:.4f} vs {m30_log['adj_r_squared']:.4f})."
    )
    return {
        "sample_size": int(len(df)),
        "dianping_count": int((df["data_source"] == "dianping").sum()),
        "amap_fallback_count": int((df["data_source"] == "amap_fallback").sum()),
        "review_skewness": round(float(df["dianping_review_count"].skew()), 4),
        "feature_columns": FEATURE_COLS,
        "correlations": correlations,
        "primary_model_key": primary_key,
        "primary_model_selection_reason": reason,
        "models": {
            "ols_30_raw": m30_raw, "ols_30_log1p": m30_log,
            "ols_23_dianping_raw": m23_raw, "ols_23_dianping_log1p": m23_log,
            "ols_30_dummy_raw": m30_dum_raw, "ols_30_dummy_log1p": m30_dum_log,
        },
        "top3_residual_stores": top3_df.to_dict(orient="records"),
    }, df, top3_df


def write_buffer_features_to_db(conn: sqlite3.Connection, store_df: pd.DataFrame) -> None:
    """Persist computed 500m features, predicted reviews, and residuals to SQLite."""
    rows = [
        (
            str(r["store_id"]), int(r["buffer_radius_m"]), int(r["office_500m"]),
            int(r["residential_500m"]), int(r["metro_500m"]),
            None if pd.isna(r["nearest_metro_m"]) else float(r["nearest_metro_m"]),
            int(r["competitor_500m"]), int(r["luckin_500m"]),
            float(r["predicted_reviews"]), float(r["residual_reviews"]),
        )
        for _, r in store_df.iterrows()
    ]
    with conn:
        conn.execute("DELETE FROM store_buffer_features;")
        conn.executemany(
            """INSERT INTO store_buffer_features (
                store_id, buffer_radius_m, office_500m, residential_500m,
                metro_500m, nearest_metro_m, competitor_500m, luckin_500m,
                predicted_reviews, residual_reviews
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            rows,
        )


def build_excel_workbook(
    summary: Dict[str, Any],
    store_df: pd.DataFrame,
    blue_ocean_df: pd.DataFrame,
    db_path: Path = DB_PATH,
    out_xlsx: Path = DEFAULT_XLSX_PATH,
) -> Optional[Path]:
    """Extension hook for Stage 3A-2 dynamic 5-sheet Excel workbook (`src/excel_builder.py`)."""
    try:
        import excel_builder  # type: ignore
    except ImportError:
        print("[Stage 3A-1] `src/excel_builder.py` not yet present; skipping Excel build.")
        return None
    return excel_builder.build_excel_workbook(
        summary=summary, store_df=store_df, blue_ocean_df=blue_ocean_df,
        db_path=db_path, out_xlsx=out_xlsx,
    )


def run_pipeline(
    db_path: Path = DB_PATH,
    samples_csv: Path = SAMPLES_CSV,
    out_dir: Path = OUT_DIR,
    build_excel: bool = True,
    out_xlsx: Path = DEFAULT_XLSX_PATH,
) -> Dict[str, Any]:
    """Execute Phase 3A end-to-end: DB backfill, 500m features, macro/micro models, exports & Excel."""
    out_dir.mkdir(parents=True, exist_ok=True)
    samples_df = pd.read_csv(samples_csv)

    conn = sqlite3.connect(db_path)
    try:
        rebuild_stage3_tables(conn, samples_df)
        store_feat_df = compute_store_buffer_features(conn, samples_df)
        macro_summary, blue_ocean_df = analyze_macro_location(conn)
        micro_summary, enriched_store_df, top3_df = analyze_micro_location(store_feat_df)
        write_buffer_features_to_db(conn, enriched_store_df)
    finally:
        conn.close()

    summary: Dict[str, Any] = {
        "pipeline_stage": "3A-2" if build_excel else "3A-1",
        "buffer_radius_m": int(BUFFER_RADIUS_M),
        "macro": macro_summary,
        "micro": micro_summary,
    }
    if build_excel:
        built_path = build_excel_workbook(summary, enriched_store_df, blue_ocean_df, db_path, out_xlsx)
        if built_path is not None:
            summary["excel_workbook"] = str(built_path)

    (out_dir / "stage3_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    enriched_store_df.to_csv(out_dir / "stage3_store_features.csv", index=False, encoding="utf-8-sig")
    top3_df.to_csv(out_dir / "stage3_residual_top3.csv", index=False, encoding="utf-8-sig")
    blue_ocean_df.to_csv(out_dir / "stage3_blue_ocean_candidates.csv", index=False, encoding="utf-8-sig")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Stage 3A modeling, SQLite backfill & 5-sheet Excel export.")
    parser.add_argument("--db", type=Path, default=DB_PATH)
    parser.add_argument("--samples-csv", type=Path, default=SAMPLES_CSV)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--build-excel", action="store_true", default=True)
    parser.add_argument("--no-excel", dest="build_excel", action="store_false")
    parser.add_argument("--out-xlsx", type=Path, default=DEFAULT_XLSX_PATH)
    args = parser.parse_args()

    summary = run_pipeline(args.db, args.samples_csv, args.out_dir, args.build_excel, args.out_xlsx)
    micro, macro = summary["micro"], summary["macro"]
    print(f"[OK] Primary model: {micro['primary_model_key']}")
    for k, m in micro["models"].items():
        print(f"  - {k:22s}: n={m['n_obs']}, R2={m['r_squared']:.4f}, AdjR2={m['adj_r_squared']:.4f}, F_p={m['f_pvalue']:.4f}")
    print(f"[OK] Blue-ocean grids: {macro['blue_ocean_count']} / {macro['total_grids']} (Top 5 exported)")
    for r in micro["top3_residual_stores"]:
        print(f"  - Top3 resid: {r['store_id']} {r['store_name']} ({r['subdistrict_cn']}): actual={r['dianping_review_count']}, pred={r['predicted_reviews']}, resid={r['residual_reviews']:+.2f}")
    if "excel_workbook" in summary:
        print(f"[OK] Excel workbook generated: {summary['excel_workbook']}")


if __name__ == "__main__":
    main()
