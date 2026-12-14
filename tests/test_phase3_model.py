"""Phase 3 verification test suite: 500m features, OLS modeling, and 5-sheet Excel formulas."""

from __future__ import annotations

import importlib.util
import shutil
import sqlite3
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from excel_builder import ALL_SHEETS, validate_workbook_formulas


def _load_module(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build_synthetic_stage2_workspace(tmp_path: Path) -> Tuple[Path, Path]:
    """Create an isolated synthetic Stage 2 DB & 30-store Dianping CSV inside tmp_path."""
    raw_dir = tmp_path / "raw"
    out_dir = tmp_path / "processed"
    manual_dir = tmp_path / "manual"
    raw_dir.mkdir()

    for fname in (
        "nanshan_boundary.geojson",
        "nanshan_subdistricts.geojson",
        "nanshan_subdistricts_census7.csv",
        "nanshan_subdistrict_anchors.csv",
    ):
        shutil.copy(ROOT_DIR / "data" / "raw" / fname, raw_dir / fname)

    anchors = pd.read_csv(raw_dir / "nanshan_subdistrict_anchors.csv")
    rng = np.random.default_rng(2026)

    store_rows = []
    idx = 0
    for _, a in anchors.iterrows():
        for k in range(5):
            idx += 1
            store_rows.append({
                "store_id": f"SYN_LK_{idx:03d}", "brand": "Luckin",
                "name": f"瑞幸咖啡({a['subdistrict_cn']}合成{k+1}店)",
                "amap_typecode": "050500", "address": f"{a['subdistrict_cn']}测试路{k+1}号",
                "township": a["subdistrict_cn"],
                "lng": float(a["lng"]) + rng.uniform(-0.008, 0.008),
                "lat": float(a["lat"]) + rng.uniform(-0.008, 0.008),
            })
        for brand in ("Starbucks", "Manner", "Cotti"):
            idx += 1
            store_rows.append({
                "store_id": f"SYN_CP_{idx:03d}", "brand": brand,
                "name": f"{brand}({a['subdistrict_cn']}合成店)",
                "amap_typecode": "050500", "address": f"{a['subdistrict_cn']}商圈",
                "township": a["subdistrict_cn"],
                "lng": float(a["lng"]) + rng.uniform(-0.008, 0.008),
                "lat": float(a["lat"]) + rng.uniform(-0.008, 0.008),
            })
    pd.DataFrame(store_rows).to_csv(raw_dir / "coffee_stores_amap.csv", index=False)

    env_rows = []
    p_idx = 0
    for _, a in anchors.iterrows():
        for cat, tc, n in [("office", "120201", 10), ("residential", "120302", 10), ("metro", "150500", 3)]:
            for _ in range(n):
                p_idx += 1
                env_rows.append({
                    "poi_id": f"SYN_ENV_{p_idx:04d}", "name": f"{a['subdistrict_cn']}_{cat}_{p_idx}",
                    "category": cat, "amap_typecode": tc, "address": a["subdistrict_cn"],
                    "township": a["subdistrict_cn"],
                    "lng": float(a["lng"]) + rng.uniform(-0.01, 0.01),
                    "lat": float(a["lat"]) + rng.uniform(-0.01, 0.01),
                })
    pd.DataFrame(env_rows).to_csv(raw_dir / "environment_pois_amap.csv", index=False)

    mod2 = _load_module("build_grids_p3", ROOT_DIR / "src" / "02_build_sqlite_and_grids.py")
    mod2.run_pipeline(raw_dir=raw_dir, out_dir=out_dir, manual_dir=manual_dir, sql_dir=ROOT_DIR / "sql")

    tmpl = pd.read_csv(manual_dir / "dianping_samples_template.csv")
    # Right-skewed synthetic review counts matching real Dianping distribution (triggers ols_30_log1p)
    tmpl["dianping_review_count"] = np.clip(np.round(np.exp(rng.normal(3.8, 1.0, size=len(tmpl)))), 4, 600).astype(int)
    tmpl["dianping_rating"] = np.round(rng.uniform(3.7, 4.6, size=len(tmpl)), 1)
    tmpl["store_scene_note"] = ["园区底商" if i % 3 == 0 else ("综合体" if i % 3 == 1 else "写字楼大堂") for i in range(len(tmpl))]
    tmpl["collected_date"] = "2026-12-11"
    tmpl["data_source"] = ["amap_fallback" if i < 7 else "dianping" for i in range(len(tmpl))]
    tmpl["comment"] = ""
    samples_csv = manual_dir / "dianping_samples.csv"
    tmpl.to_csv(samples_csv, index=False, encoding="utf-8-sig")
    return out_dir / "luckin_nanshan.db", samples_csv


def test_phase3_synthetic_pipeline_and_excel_formulas(tmp_path: Path):
    db_path, samples_csv = _build_synthetic_stage2_workspace(tmp_path)
    out_dir = tmp_path / "stage3_out"
    out_xlsx = tmp_path / "excel" / "synthetic_model.xlsx"

    mod3 = _load_module("model_and_excel_p3", ROOT_DIR / "src" / "03_model_and_excel.py")
    summary = mod3.run_pipeline(
        db_path=db_path,
        samples_csv=samples_csv,
        out_dir=out_dir,
        build_excel=True,
        out_xlsx=out_xlsx,
    )

    assert out_xlsx.exists()
    assert (out_dir / "stage3_summary.json").exists()
    assert (out_dir / "stage3_store_features.csv").exists()
    assert (out_dir / "stage3_residual_top3.csv").exists()
    assert (out_dir / "stage3_blue_ocean_candidates.csv").exists()

    micro = summary["micro"]
    assert micro["sample_size"] == 30
    assert micro["dianping_count"] == 23
    assert micro["amap_fallback_count"] == 7
    assert len(micro["top3_residual_stores"]) == 3
    for key in (
        "ols_30_raw", "ols_30_log1p",
        "ols_23_dianping_raw", "ols_23_dianping_log1p",
        "ols_30_dummy_raw", "ols_30_dummy_log1p",
    ):
        assert key in micro["models"]
        assert 0.0 <= micro["models"][key]["r_squared"] <= 1.0
        assert "coef_exact" in micro["models"][key]["coefficients"]["const"]

    # Check 500m SQLite backfill integrity
    conn = sqlite3.connect(db_path)
    try:
        n_dp = conn.execute("SELECT COUNT(*) FROM dianping_samples").fetchone()[0]
        n_bf = conn.execute("SELECT COUNT(*) FROM store_buffer_features").fetchone()[0]
        min_dist = conn.execute("SELECT MIN(nearest_metro_m) FROM store_buffer_features").fetchone()[0]
        assert n_dp == 30 and n_bf == 30
        assert min_dist is not None and min_dist >= 0.0
    finally:
        conn.close()

    # Validate all 5 Excel sheets, formula syntax & exact numerical parity vs SQLite
    audit = validate_workbook_formulas(out_xlsx, db_path)
    assert tuple(audit["sheets"]) == ALL_SHEETS
    assert audit["syntax_errors"] == []
    assert abs(audit["weight_sum"] - 1.0) < 1e-9
    assert audit["sheet2_max_total_score_err"] < 1e-6
    assert audit["sheet2_grade_mismatches"] == 0
    assert audit["sheet2_gap_mismatches"] == 0
    assert audit["sheet4_max_pred_err"] < 1e-3
    assert audit["sheet4_max_resid_err"] < 1e-3
    assert audit["sheet5_default_pred_reviews"] >= 0.0
    for s_name in ALL_SHEETS:
        assert audit["formula_counts"][s_name] > 0


def test_production_excel_workbook_integrity_readonly():
    """Read-only check on generated production Excel workbook & SQLite DB."""
    xlsx_path = ROOT_DIR / "outputs" / "excel" / "Nanshan_Luckin_Site_Selection_Model.xlsx"
    db_path = ROOT_DIR / "data" / "processed" / "luckin_nanshan.db"
    assert xlsx_path.exists()
    if not db_path.exists():
        pytest.skip("Local SQLite warehouse (data/processed/luckin_nanshan.db) not built yet")

    audit = validate_workbook_formulas(xlsx_path, db_path)
    assert tuple(audit["sheets"]) == ALL_SHEETS
    assert audit["syntax_errors"] == []
    assert audit["n_grids_checked"] == 240
    assert audit["n_stores_checked"] == 30
    assert audit["total_formulas"] >= 2500
    assert audit["sheet2_max_total_score_err"] < 1e-6
    assert audit["sheet2_grade_mismatches"] == 0
    assert audit["sheet2_gap_mismatches"] == 0
    assert audit["sheet4_max_pred_err"] < 1e-3
    assert audit["sheet4_max_resid_err"] < 1e-3


def test_phase3b_figures_and_folium_map_integrity():
    """Verify Phase 3B static 300-DPI PNG figures and WGS-84 Folium interactive HTML map."""
    from viz_common import compute_image_content_ratio

    fig_dir = ROOT_DIR / "outputs" / "figures"
    expected_pngs = [
        "00_research_framework.png",
        "01_nanshan_grid_competition.png",
        "02_blue_ocean_candidates.png",
        "03_micro_correlation_ols.png",
        "04_residual_top3_diagnosis.png",
    ]
    for fname in expected_pngs:
        p = fig_dir / fname
        assert p.exists(), f"Missing figure: {p}"
        assert p.stat().st_size > 150_000, f"Figure unexpectedly small: {p}"
        (w, h), non_white_ratio = compute_image_content_ratio(p)
        assert w >= 3000 and h >= 2000, f"Unexpected low resolution for {fname}: {w}x{h}"
        assert 0.10 <= non_white_ratio <= 0.90, f"Suspicious content ratio for {fname}: {non_white_ratio:.4f}"

    map_path = ROOT_DIR / "outputs" / "maps" / "nanshan_luckin_site_selection_map.html"
    assert map_path.exists(), f"Missing Folium map: {map_path}"
    assert map_path.stat().st_size > 300_000, f"Folium map unexpectedly small: {map_path.stat().st_size}"

    html = map_path.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html
    assert "leaflet" in html.lower()
    assert "L.control.layers" in html
    for token in (
        "1km 综合分级网格",
        "Top 5 推荐蓝海网格高亮",
        "瑞幸咖啡 (193家",
        "星巴克 (111家)",
        "Manner (64家)",
        "库迪咖啡 (45家)",
        "NS_G149",
        "NS_G163",
        "NS_G147",
        "NS_G101",
        "NS_G103",
        "科兴科学园北门店",
        "宝能太古城店",
        "科技园文化广场店",
    ):
        escaped = token.encode("unicode_escape").decode("ascii")
        assert (token in html) or (escaped in html), f"Expected token missing from Folium HTML: {token}"
