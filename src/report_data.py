"""Data loader for the 14-page 16:9 Luckin Coffee Nanshan consulting PDF report.

Reads all metrics dynamically from SQLite (`luckin_nanshan.db`), Stage 3 outputs,
Amap cache files, and generated workbook/figures on disk so zero numbers are hardcoded.
"""

from __future__ import annotations

import base64
import json
import math
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

import openpyxl
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent

FEATURE_LABELS_CN: Dict[str, str] = {
    "office_500m": "500m 写字楼数",
    "residential_500m": "500m 住宅小区数",
    "metro_500m": "500m 地铁口数",
    "nearest_metro_m": "最近地铁距离 (m)",
    "competitor_500m": "500m 竞品门店数",
    "luckin_500m": "500m 同品牌瑞幸数",
    "is_amap_fallback": "高德兜底哑变量",
}


def _encode_png_data_uri(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Required report figure missing: {path}")
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _inspect_amap_cache(cache_dir: Path) -> Dict[str, Any]:
    """Inspect Amap raw JSON cache for tile count, call count, and API cap hits."""
    files = sorted(cache_dir.glob("*.json")) if cache_dir.exists() else []
    tile_ids = set()
    high_count_files: List[Dict[str, Any]] = []
    multiple_25_files: List[Dict[str, Any]] = []
    tile_31_stats: Dict[str, int] = {}
    tile_38_stats: Dict[str, int] = {}

    for fp in files:
        stem = fp.stem
        parts = stem.split("_")
        if len(parts) >= 2:
            tile_ids.add(parts[1])
        with fp.open("r", encoding="utf-8") as f:
            items = json.load(f)
        cnt = len(items) if isinstance(items, list) else len(items.get("pois", []))
        if cnt >= 200:
            high_count_files.append({"file": fp.name, "count": cnt})
        if cnt >= 50 and cnt % 25 == 0:
            multiple_25_files.append({"file": fp.name, "count": cnt})
        if stem.startswith("tile_031_"):
            tile_31_stats["_".join(parts[2:])] = cnt
        if stem.startswith("tile_038_"):
            tile_38_stats["_".join(parts[2:])] = cnt

    high_count_files.sort(key=lambda x: -x["count"])
    return {
        "tile_count": len(tile_ids),
        "cache_call_count": len(files),
        "high_count_files": high_count_files,
        "multiple_25_files": multiple_25_files,
        "tile_031": tile_31_stats,
        "tile_038": tile_38_stats,
    }


def _inspect_excel_workbook(xlsx_path: Path) -> Dict[str, Any]:
    """Count sheets and native Excel formulas without modifying the workbook."""
    if not xlsx_path.exists():
        return {"exists": False, "path": str(xlsx_path), "sheets": [], "total_formulas": 0}
    wb = openpyxl.load_workbook(xlsx_path, data_only=False, read_only=True)
    sheets = []
    total_formulas = 0
    for name in wb.sheetnames:
        ws = wb[name]
        f_cnt = 0
        for row in ws.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str) and val.startswith("="):
                    f_cnt += 1
        total_formulas += f_cnt
        sheets.append({"name": name, "formulas": f_cnt})
    wb.close()
    return {
        "exists": True,
        "filename": xlsx_path.name,
        "sheet_count": len(sheets),
        "sheets": sheets,
        "total_formulas": total_formulas,
    }


def _compute_simulator_demo(summary: Dict[str, Any], grid_id: str = "NS_G147") -> Dict[str, Any]:
    """Compute exact Sheet 5 OLS log1p prediction for a candidate blue-ocean grid."""
    coefs = summary["micro"]["models"]["ols_30_log1p"]["coefficients"]
    top5 = summary["macro"]["top5_blue_ocean_grids"]
    target = next((g for g in top5 if g["grid_id"] == grid_id), top5[0])
    log_pred = (
        coefs["const"]["coef_exact"]
        + coefs["office_500m"]["coef_exact"] * target["office_poi_count"]
        + coefs["residential_500m"]["coef_exact"] * target["residential_poi_count"]
        + coefs["metro_500m"]["coef_exact"] * target["metro_count"]
        + coefs["nearest_metro_m"]["coef_exact"] * target["nearest_metro_m"]
        + coefs["competitor_500m"]["coef_exact"] * target["competitor_count"]
        + coefs["luckin_500m"]["coef_exact"] * 0
    )
    return {
        "grid_id": target["grid_id"],
        "subdistrict_cn": target["subdistrict_cn"],
        "office_poi_count": target["office_poi_count"],
        "residential_poi_count": target["residential_poi_count"],
        "metro_count": target["metro_count"],
        "nearest_metro_m": target["nearest_metro_m"],
        "competitor_count": target["competitor_count"],
        "log_pred": round(log_pred, 4),
        "pred_reviews": round(math.expm1(log_pred), 2),
    }


def load_report_data(root_dir: Path = ROOT_DIR) -> Dict[str, Any]:
    """Load all grounded database, Stage 3, Excel, cache, and figure assets."""
    db_path = root_dir / "data" / "processed" / "luckin_nanshan.db"
    summary_path = root_dir / "data" / "processed" / "stage3_summary.json"
    features_path = root_dir / "data" / "processed" / "stage3_store_features.csv"
    blue_ocean_path = root_dir / "data" / "processed" / "stage3_blue_ocean_candidates.csv"
    xlsx_path = root_dir / "outputs" / "excel" / "Nanshan_Luckin_Site_Selection_Model.xlsx"
    map_path = root_dir / "outputs" / "maps" / "nanshan_luckin_site_selection_map.html"

    with summary_path.open("r", encoding="utf-8") as f:
        summary: Dict[str, Any] = json.load(f)

    store_df = pd.read_csv(features_path)
    blue_df = pd.read_csv(blue_ocean_path)

    conn = sqlite3.connect(db_path)
    try:
        table_counts = {}
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        for tbl in tables:
            table_counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])

        brand_counts = dict(
            conn.execute(
                "SELECT brand, COUNT(*) FROM coffee_stores GROUP BY brand ORDER BY COUNT(*) DESC"
            ).fetchall()
        )
        poi_counts = dict(
            conn.execute(
                "SELECT category, COUNT(*) FROM pois_raw GROUP BY category ORDER BY COUNT(*) DESC"
            ).fetchall()
        )
        subdistrict_rows = pd.read_sql_query(
            """
            SELECT
                s.subdistrict_cn,
                s.population,
                s.pop_share_pct,
                s.ref_area_km2,
                s.key_zones,
                COUNT(c.store_id) AS total_brand_stores,
                SUM(CASE WHEN c.brand = 'Luckin' THEN 1 ELSE 0 END) AS luckin_stores,
                SUM(CASE WHEN c.brand = 'Starbucks' THEN 1 ELSE 0 END) AS starbucks_stores,
                SUM(CASE WHEN c.brand = 'Manner' THEN 1 ELSE 0 END) AS manner_stores,
                SUM(CASE WHEN c.brand = 'Cotti' THEN 1 ELSE 0 END) AS cotti_stores,
                ROUND(100.0 * SUM(CASE WHEN c.brand = 'Luckin' THEN 1 ELSE 0 END)
                      / NULLIF(COUNT(c.store_id), 0), 1) AS luckin_share_pct,
                ROUND(10000.0 * SUM(CASE WHEN c.brand = 'Luckin' THEN 1 ELSE 0 END)
                      / NULLIF(s.population, 0), 2) AS luckin_per_10k_pop
            FROM subdistricts s
            LEFT JOIN coffee_stores c ON s.subdistrict_cn = c.subdistrict_cn
            GROUP BY s.subdistrict_cn, s.population, s.pop_share_pct, s.ref_area_km2, s.key_zones
            ORDER BY luckin_stores DESC, s.population DESC
            """,
            conn,
        ).to_dict(orient="records")
        total_population = int(
            conn.execute("SELECT SUM(population) FROM subdistricts").fetchone()[0]
        )
        total_land_km2 = round(
            float(conn.execute("SELECT SUM(land_area_km2) FROM grids_1km").fetchone()[0]), 2
        )
    finally:
        conn.close()

    total_stores = int(sum(brand_counts.values()))
    total_competitors = total_stores - int(brand_counts.get("Luckin", 0))
    blue_by_subdistrict = (
        blue_df.groupby("subdistrict_cn").size().sort_values(ascending=False).to_dict()
    )
    sample_stats = {
        "n_total": int(len(store_df)),
        "n_dianping": int((store_df["data_source"] == "dianping").sum()),
        "n_amap_fallback": int((store_df["data_source"] == "amap_fallback").sum()),
        "grade_counts": store_df["prelim_grade"].value_counts().to_dict(),
        "review_min": int(store_df["dianping_review_count"].min()),
        "review_median": round(float(store_df["dianping_review_count"].median()), 1),
        "review_mean": round(float(store_df["dianping_review_count"].mean()), 1),
        "review_max": int(store_df["dianping_review_count"].max()),
        "rating_min": round(float(store_df["dianping_rating"].min()), 1),
        "rating_max": round(float(store_df["dianping_rating"].max()), 1),
    }

    figures = {
        "fig00": _encode_png_data_uri(root_dir / "outputs" / "figures" / "00_research_framework.png"),
        "fig01": _encode_png_data_uri(root_dir / "outputs" / "figures" / "01_nanshan_grid_competition.png"),
        "fig02": _encode_png_data_uri(root_dir / "outputs" / "figures" / "02_blue_ocean_candidates.png"),
        "fig03": _encode_png_data_uri(root_dir / "outputs" / "figures" / "03_micro_correlation_ols.png"),
        "fig04": _encode_png_data_uri(root_dir / "outputs" / "figures" / "04_residual_top3_diagnosis.png"),
    }

    return {
        "meta": {
            "author": "甘灏华 Forrest",
            "report_date": "2026年12月",
            "target_role": "选址开发（模型研究方向）",
        },
        "db": {
            "table_counts": table_counts,
            "table_count": len(table_counts),
            "total_stores": total_stores,
            "total_competitors": total_competitors,
            "brand_counts": brand_counts,
            "poi_counts": poi_counts,
            "total_pois": int(sum(poi_counts.values())),
            "total_population": total_population,
            "total_land_km2": total_land_km2,
            "subdistricts": subdistrict_rows,
        },
        "summary": summary,
        "blue_ocean": {
            "all_candidates": blue_df.to_dict(orient="records"),
            "by_subdistrict": blue_by_subdistrict,
            "top5": summary["macro"]["top5_blue_ocean_grids"],
        },
        "samples": sample_stats,
        "cache": _inspect_amap_cache(root_dir / "data" / "raw" / "cache"),
        "excel": _inspect_excel_workbook(xlsx_path),
        "simulator_demo": _compute_simulator_demo(summary, "NS_G147"),
        "map_exists": map_path.exists(),
        "map_filename": map_path.name if map_path.exists() else "",
        "figures": figures,
    }
