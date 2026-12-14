# AGENTS.md — Luckin Coffee Nanshan Site Selection Project Contract

## Python Environment
- Always use the project virtual environment: `.venv/bin/python` and `.venv/bin/pytest`.
- System Python is 3.9.6 (macOS); keep dependencies compatible with Python 3.9+.

## Pipeline Execution Sequence
1. `00_fetch_boundary.py` — Fetch & validate Nanshan District boundary (and subdistrict polygons/anchors).
2. `00_make_framework_diagram.py` — Generate `outputs/figures/00_research_framework.png`.
3. `01_fetch_amap_pois.py` — Tiled Amap Web Service v3 POI & coffee store acquisition (supports `--dry-run`).
4. `02_build_sqlite_and_grids.py` — Build 1km × 1km metric grids, Dasymetric census allocation, SQLite DB (`data/processed/luckin_nanshan.db`), GeoPackage/GeoJSON exports, and `data/manual/dianping_samples_template.csv`.
5. **Manual Step**: Fill `data/manual/dianping_samples_template.csv` with 25–30 manually collected Dianping store samples (no scraping).
6. Future Phases (`03` / `04` / `05`): Buffer feature modeling & OLS regression, dynamic 5-sheet Excel workbook, consulting report & maps.

## Data Compliance & Guardrails
- **Never commit secrets**: `.env` must remain gitignored; only `.env.example` is tracked.
- **Zero scraping**: Never scrape Dianping or any merchant platform. Dianping metrics are strictly manual entry.
- **No synthetic data in production paths**: Never write fake/synthetic data to `data/processed/` or `data/manual/`. All synthetic fixture tests must run inside `pytest`'s `tmp_path`.

## Coordinate Reference System (CRS) Conventions
- **Raw Amap API responses**: `GCJ-02` (Mars coordinates).
- **Canonical storage & web mapping**: `WGS-84` (`EPSG:4326`). All GeoJSONs and database `lng`/`lat` columns store `WGS-84`.
- **Metric spatial operations** (1km grids, 500m store buffers, area & distance): `UTM Zone 49N` (`EPSG:32649`).
