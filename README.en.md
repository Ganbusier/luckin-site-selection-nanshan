# Luckin Coffee Site Selection Model (Nanshan District, Shenzhen)

[中文版 README](README.md) · Spatial site-selection modeling codebase, SQLite warehouse scripts, and four public deliverables for Luckin Coffee in Nanshan District, Shenzhen.

| Study Area | Coffee Stores | Macro Tier Coverage | Blue-Ocean Gaps | Micro Primary Model |
|---|---|---|---|---|
| 8 subdistricts / 203.88 km² | 413 stores (193 Luckin) | 73 S+A grids cover 89.6% of Luckin | 17 A-tier gap grids | R² = 0.217 / MAE = 61.6 |

![Research Framework](outputs/figures/00_research_framework.png)

---

## 1. Public Deliverables

| Deliverable | Link | Purpose & Core Spec |
|---|---|---|
| Native Editable Slide Deck | [17-Page Decoupled PPTX](outputs/report/Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx) | 16:9 presentation deck with native DrawingML tables/charts, Office Math (OMML) equations, and slide-level speaker notes |
| Dynamic Excel Model | [5-Sheet Excel Workbook](outputs/excel/Nanshan_Luckin_Site_Selection_Model.xlsx) | 2,870 native Excel formulas (0 errors); Sheet 1 parameter updates recalculate all 240 grids live, and Sheet 5 simulates candidate demand (`NS_G147` estimate `129.4`) |
| Interactive Map & Figures | [Folium Interactive Map](outputs/maps/nanshan_luckin_site_selection_map.html) | Leaflet layers for 8 subdistricts, 240 tiered grids, 413 branded stores, and Top 5 blue-ocean candidates, paired with five 300-DPI figures |
| SQLite Warehouse & SQL | [Warehouse Schema](sql/01_schema.sql) · [5 Business SQL Queries](sql/02_exploratory_queries.sql) | Schema for 7 normalized tables (`data/processed/luckin_nanshan.db`) and SQL queries for brand share, tier coverage, gap screening, and residual review |

---

## 2. Workflow & Module Map

| Stage | Scripts / Assets | Output |
|---|---|---|
| Boundaries & Framework | [`00_fetch_boundary.py`](src/00_fetch_boundary.py) · [`00_make_framework_diagram.py`](src/00_make_framework_diagram.py) | Fetch and validate Nanshan district/subdistrict boundaries; render the framework diagram |
| Multi-Source Data | [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`dianping_samples.csv`](data/manual/dianping_samples.csv) | Tiled 2 km Amap v3 queries for coffee chains and environment POIs; manual verification of 30 stratified store samples |
| Grids & SQLite Warehouse | [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`02_exploratory_queries.sql`](sql/02_exploratory_queries.sql) | Build 1 km grids, allocate 7th Census population via residential POI shares, populate SQLite, and rank S/A/B/C tiers |
| Regression & Excel Tool | [`03_model_and_excel.py`](src/03_model_and_excel.py) · [`excel_builder.py`](src/excel_builder.py) | Extract 500 m buffer features, fit OLS and source-sensitivity models, and build the 5-sheet dynamic Excel workbook |
| Figures, Map & Deck | [`04_visualize_and_maps.py`](src/04_visualize_and_maps.py) · [`map_builder.py`](src/map_builder.py) · [`05_build_report.py`](src/05_build_report.py) · [`06_build_ppt_master_deck.py`](src/06_build_ppt_master_deck.py) | Generate four empirical figures, the Folium interactive map, and the 17-page native PPTX (plus optional local 14-page report build) |

---

## 3. Empirical Results

### 3.1 Macro 1 km Grid Stratification & Blue-Ocean Screening

Nanshan's 1,795,826 7th Census residents are allocated conservatively across 240 1 km × 1 km grids (`EPSG:32649`) by residential POI share and scored into S/A/B/C tiers using office, population density, metro accessibility, and competitor density factors. Together, the 73 S and A grids account for 77.8% of the district population and 89.6% (173/193) of existing Luckin stores, isolating 17 A-tier blue-ocean grids with zero Luckin presence.

| Tier | Grids | Mean Score | Luckin Stores | Blue-Ocean Gaps |
|---|---:|---:|---:|---:|
| S | 25 | 0.56 | 96 | 0 |
| A | 48 | 0.31 | 77 | 17 |
| B | 84 | 0.14 | 20 | — |
| C | 83 | 0.04 | 0 | — |

| Grid ID | Subdistrict | Score | Key Profile | Suggested Format |
|---|---|---:|---|---|
| `NS_G149` | Nanshan | 0.397 | 49,104 pop, 64 residential, 24 office, 1 competitor | Community + Office Express |
| `NS_G163` | Nanshan | 0.392 | 59,079 pop, 77 residential, 0 competitors | High-Density Residential Delivery |
| `NS_G147` | Nanshan | 0.303 | 34 office, 10 metro exits (200 m), 0 competitors, Sheet 5 est. 129.4 | Qianhai Metro-Hub Office Express |
| `NS_G101` | Shahe | 0.279 | 31 office, 11 total cafes, 2 chain competitors | OCT Office Kiosk |
| `NS_G103` | Nantou | 0.277 | 5 metro exits (204 m), 13 residential, 2 chain competitors | Nantou Metro Community Fill-In |

![1 km Grid Tiers & Brand Competition](outputs/figures/01_nanshan_grid_competition.png)

![17 A-Tier Blue-Ocean Grids & Top 5 Candidates](outputs/figures/02_blue_ocean_candidates.png)

<details>
<summary>Brand counts, environment POI breakdown, macro weights, and gap distribution</summary>

- Branded coffee stores (`413` total): Luckin 193 (46.7%), Starbucks 111 (26.9%), Manner 64 (15.5%), Cotti 45 (10.9%).
- Environment POIs (`6,256` total across 80 2 km × 2 km tiles and 640 cached Amap calls): `office` 2,474, `residential` 2,149, `cafe_all` 1,167, `metro` 466.
- Macro composite weights: office 30%, population density 25%, metro accessibility 25%, competitor density 20%.
- Subdistrict distribution of the 17 A-tier blue-ocean grids (`luckin_count = 0`): Shahe 8, Nanshan 4, Taoyuan 2, Shekou 2, Nantou 1.

</details>

### 3.2 Micro 500 m OLS Modeling & Positive Residual Audit

Across 30 manually verified stores (23 Dianping + 7 Amap fallback), applying `log1p` to review counts resolves residual non-normality (Jarque-Bera p rises from 0.0002 to 0.4654) and keeps `expm1()` predictions strictly positive. Adding the `is_amap_fallback` indicator increases `R²` to 0.373 (`Adj-R² = 0.173`) and quantifies systematic downward bias in Amap fallback counts (`β = -1.178`, `p = 0.0288`), while Sheet 5 simulation retains `ols_30_log1p` for consistent Dianping-scale extrapolation.

| Specification | R² | Adj-R² | JB p-value | MAE | Role |
|---|---:|---:|---:|---:|---|
| `ols_30_raw` | 0.203 | -0.005 | 0.0002 | 66.8 | Linear baseline; non-normal residuals |
| `ols_30_log1p` | 0.217 | 0.012 | 0.4654 | 61.6 | Primary model for Sheet 5 demand simulation |
| `ols_30_dummy_log1p` | 0.373 | 0.173 | 0.6375 | 57.3 | Source-sensitivity check (`is_amap_fallback` `β = -1.178`, `p = 0.0288`) |

| Store | Subdistrict & Tier | Actual / Pred | Residual | Key Attribution |
|---|---|---:|---:|---|
| Luckin Coffee (Kexing Science Park North Gate) | Nantou · S-tier | 517 / 105.8 | +411.2 | Dense tech-park headcount and mature-store review accumulation not captured by raw office POI counts |
| Luckin Coffee (Baoneng All City) | Shekou · A-tier | 299 / 50.5 | +248.5 | Regional mall weekday and weekend dual-peak footfall offsetting sparse nearby offices (7) |
| Luckin Coffee (High-Tech Park Cultural Plaza) | Nantou · S-tier | 275 / 79.1 | +195.9 | Direct metro frontage (68 m, 13 exits) beside 67 offices supporting high pickup throughput |

![Micro 500 m Correlations & OLS Sensitivity](outputs/figures/03_micro_correlation_ols.png)

![Top 3 Positive Residual Diagnostics](outputs/figures/04_residual_top3_diagnosis.png)

<details>
<summary>Sample distribution and modeling specification notes</summary>

- Stratified 30-store review counts span `4–517`, with median `46.0`, mean `83.7`, and skewness `2.612` (strongly right-skewed).
- The six 500 m buffer predictors are `office_500m`, `residential_500m`, `metro_500m`, `nearest_metro_m`, `competitor_500m`, and `luckin_500m`.
- Seven stores unlisted on Dianping use Amap App review counts as fallback; `ols_30_dummy_log1p` diagnoses that source offset, whereas `ols_30_log1p` is used for out-of-sample simulation.

</details>

---

## 4. CRS, Compliance & Limitations

- Coordinate Reference Systems: raw Amap `GCJ-02` responses are transformed to `WGS-84` (`EPSG:4326`) for storage and web mapping; 1 km grids, area calculations, and 500 m Euclidean buffers run in `UTM Zone 49N` (`EPSG:32649`).
- Compliance Guardrails: [`dianping_samples.csv`](data/manual/dianping_samples.csv) is 100% manually collected with zero scraping; `.env` is gitignored (only `.env.example` is tracked); all synthetic test fixtures execute inside `pytest`'s `tmp_path`.
- Method & Data Limitations:
  1. Amap pagination cap: ultra-dense core tiles hit per-category return limits under 2 km tiling; future production refreshes should subdivide high-density CBD tiles to 500 m (see tile breakdown below).
  2. Proxy and tenure bias: review counts measure cumulative platform visibility rather than daily cups or revenue, favoring mature stores over newly opened locations.
  3. Boundary approximations and missing commercial constraints: open DataV boundaries and anchor/text-assisted Voronoi subdistrict assignments introduce minor edge approximations; rent, utility/engineering feasibility, and 15-minute delivery isochrones are not yet modeled.

<details>
<summary>Per-tile Amap API pagination cap breakdown</summary>

- Cache audit across 80 2 km × 2 km tiles (640 API calls) identifies return caps in dense core tiles:
  - Tile 38 `office`: returned `225 / 287`
  - Tile 31 `cafe_all`: returned `50 / 53`
  - Other high-count tiles near cap thresholds: Tile 50 `office` (207), Tile 51 `office` (204), Tile 37 `residential` (201)

</details>

---

## 5. Reproduction & Testing

```bash
# 1. Install dependencies (Python 3.9+)
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. Configure local Amap API Key (never commit .env)
cp .env.example .env

# 3. Phase 0: Validate boundaries & render framework diagram
.venv/bin/python src/00_fetch_boundary.py
.venv/bin/python src/00_make_framework_diagram.py

# 4. Phase 1: Dry-run & execute tiled Amap POI acquisition
.venv/bin/python src/01_fetch_amap_pois.py --dry-run
.venv/bin/python src/01_fetch_amap_pois.py

# 5. Phase 2: Build 1 km grids, census allocation & SQLite warehouse
.venv/bin/python src/02_build_sqlite_and_grids.py
# Manual step: verify and populate data/manual/dianping_samples.csv

# 6. Phase 3: 500 m regression, dynamic Excel, figures & Folium map
.venv/bin/python src/03_model_and_excel.py
.venv/bin/python src/04_visualize_and_maps.py

# 7. Optional local builds: 14-page report (local-only) & 17-page native PPTX
.venv/bin/python src/05_build_report.py
.venv/bin/python src/06_build_ppt_master_deck.py

# 8. Run automated test suite
.venv/bin/pytest -v
```
