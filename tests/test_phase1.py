"""Phase 1 verification test suite (all synthetic fixtures run strictly inside tmp_path)."""

from __future__ import annotations

import importlib.util
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from geo_utils import (
    gcj02_to_wgs84,
    metric_distance_m,
    to_metric_gdf,
    wgs84_to_gcj02,
)


def _load_module(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_census7_csv_valid():
    df = pd.read_csv(ROOT_DIR / "data" / "raw" / "nanshan_subdistricts_census7.csv")
    assert len(df) == 8
    assert int(df["population"].sum()) == 1_795_826
    assert df["subdistrict_cn"].nunique() == 8


def test_nanshan_boundary_geojson_valid():
    gdf = gpd.read_file(ROOT_DIR / "data" / "raw" / "nanshan_boundary.geojson")
    assert len(gdf) >= 1
    assert gdf.crs.to_string() == "EPSG:4326"
    geom = gdf.geometry.union_all()
    assert geom.is_valid
    minx, miny, maxx, maxy = geom.bounds
    assert 113.75 <= minx <= 113.95
    assert 113.95 <= maxx <= 114.08
    assert 22.38 <= miny <= 22.52
    assert 22.58 <= maxy <= 22.68
    area_km2 = float(to_metric_gdf(gdf).geometry.area.sum()) / 1e6
    assert 160.0 <= area_km2 <= 230.0


def test_geo_utils_datum_and_metric_distance():
    # Nanshan High-Tech Park approximate WGS-84 coordinate
    orig_lng, orig_lat = 113.9435, 22.5402
    gcj_lng, gcj_lat = wgs84_to_gcj02(orig_lng, orig_lat)
    # GCJ-02 shift in Shenzhen is ~500m (~0.005 deg lng, ~-0.003 deg lat)
    assert abs(gcj_lng - orig_lng) > 0.001
    assert abs(gcj_lat - orig_lat) > 0.001

    rec_lng, rec_lat = gcj02_to_wgs84(gcj_lng, gcj_lat)
    err_m = metric_distance_m(orig_lng, orig_lat, rec_lng, rec_lat)
    assert err_m < 0.05  # < 5 cm round-trip error

    # Metric distance check: ~1000m north-south
    d = metric_distance_m(113.94, 22.53, 113.94, 22.5390)
    assert 950.0 <= d <= 1050.0


def test_fetch_amap_dry_run():
    res = subprocess.run(
        [sys.executable, str(ROOT_DIR / "src" / "01_fetch_amap_pois.py"), "--dry-run"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Amap POI Acquisition Dry Run" in res.stdout
    assert "Intersecting tiles:" in res.stdout


def test_build_sqlite_and_grids_end_to_end(tmp_path: Path):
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
    rng = np.random.default_rng(123)

    # Synthetic coffee stores across all 8 subdistrict anchors (40 Luckin + 24 competitors)
    store_rows = []
    idx = 0
    for _, a in anchors.iterrows():
        for k in range(5):
            idx += 1
            store_rows.append(
                {
                    "store_id": f"SYN_LK_{idx:03d}",
                    "brand": "Luckin",
                    "name": f"瑞幸咖啡({a['subdistrict_cn']}测试{k+1}店)",
                    "amap_typecode": "050500",
                    "address": f"{a['subdistrict_cn']}测试路{k+1}号",
                    "township": a["subdistrict_cn"],
                    "lng": float(a["lng"]) + rng.uniform(-0.008, 0.008),
                    "lat": float(a["lat"]) + rng.uniform(-0.008, 0.008),
                }
            )
        for brand in ("Starbucks", "Manner", "Cotti"):
            idx += 1
            store_rows.append(
                {
                    "store_id": f"SYN_CP_{idx:03d}",
                    "brand": brand,
                    "name": f"{brand}({a['subdistrict_cn']}店)",
                    "amap_typecode": "050500",
                    "address": f"{a['subdistrict_cn']}商圈",
                    "township": a["subdistrict_cn"],
                    "lng": float(a["lng"]) + rng.uniform(-0.008, 0.008),
                    "lat": float(a["lat"]) + rng.uniform(-0.008, 0.008),
                }
            )
    pd.DataFrame(store_rows).to_csv(raw_dir / "coffee_stores_amap.csv", index=False)

    # Synthetic environment POIs (office, residential, metro)
    env_rows = []
    p_idx = 0
    for _, a in anchors.iterrows():
        for cat, tc, n in [("office", "120201", 8), ("residential", "120302", 8), ("metro", "150500", 2)]:
            for _ in range(n):
                p_idx += 1
                env_rows.append(
                    {
                        "poi_id": f"SYN_ENV_{p_idx:04d}",
                        "name": f"{a['subdistrict_cn']}_{cat}_{p_idx}",
                        "category": cat,
                        "amap_typecode": tc,
                        "address": a["subdistrict_cn"],
                        "township": a["subdistrict_cn"],
                        "lng": float(a["lng"]) + rng.uniform(-0.01, 0.01),
                        "lat": float(a["lat"]) + rng.uniform(-0.01, 0.01),
                    }
                )
    pd.DataFrame(env_rows).to_csv(raw_dir / "environment_pois_amap.csv", index=False)

    mod = _load_module("build_grids", ROOT_DIR / "src" / "02_build_sqlite_and_grids.py")
    mod.run_pipeline(raw_dir=raw_dir, out_dir=out_dir, manual_dir=manual_dir, sql_dir=ROOT_DIR / "sql")

    db_path = out_dir / "luckin_nanshan.db"
    assert db_path.exists()
    assert (out_dir / "nanshan_grids_1km.geojson").exists()
    assert (out_dir / "nanshan_grids_1km.gpkg").exists()

    tmpl_df = pd.read_csv(manual_dir / "dianping_samples_template.csv")
    assert len(tmpl_df) == 30
    assert "dianping_review_count" in tmpl_df.columns
    assert "dianping_rating" in tmpl_df.columns

    conn = sqlite3.connect(db_path)
    try:
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        expected_tables = {
            "subdistricts",
            "grids_1km",
            "pois_raw",
            "coffee_stores",
            "dianping_samples",
            "grid_scores",
            "store_buffer_features",
        }
        assert expected_tables.issubset(tables)

        total_pop = conn.execute("SELECT SUM(est_population) FROM grids_1km").fetchone()[0]
        assert abs(total_pop - 1_795_826) < 1.0

        # Execute all 5 exploratory queries in sql/02_exploratory_queries.sql
        queries_text = (ROOT_DIR / "sql" / "02_exploratory_queries.sql").read_text(encoding="utf-8")
        for stmt in [s.strip() for s in queries_text.split(";") if s.strip()]:
            conn.execute(stmt).fetchall()
    finally:
        conn.close()


def test_framework_diagram_exists_and_coverage():
    img_path = ROOT_DIR / "outputs" / "figures" / "00_research_framework.png"
    assert img_path.exists()
    im = Image.open(img_path).convert("RGB")
    assert im.size == (4800, 2700)
    arr = np.asarray(im)
    non_white = float(np.mean(np.any(arr < 245, axis=-1)))
    assert non_white > 0.15


def test_dotenv_is_gitignored():
    res = subprocess.run(
        ["git", "check-ignore", ".env"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0
