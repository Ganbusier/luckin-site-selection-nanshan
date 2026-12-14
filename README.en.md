# Luckin Coffee Site Selection & Expansion Model (Nanshan District, Shenzhen)

> [中文版 README](README.md) · **Status: ✅ All 5 Phases Complete (4 Core Public Deliverables Verified)**

![Research Framework](outputs/figures/00_research_framework.png)

---

## 1. Core Deliverables & Technical Assets

| Deliverable | Link | Highlights & Verified Metrics |
|---|---|---|
| **Deliverable 1: 17-Page Native Editable PPTX** | [17-Page Decoupled PPTX](outputs/report/Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx) | 17-slide 16:9 visually decoupled native editable deck with native DrawingML tables/charts, Office Math (OMML) equations & full speaker notes, covering competitive landscape, macro/micro models, residual diagnostics & 90-day roadmap |
| **Deliverable 2: 5-Sheet Dynamic Excel Model** | [Dynamic Excel Workbook](outputs/excel/Nanshan_Luckin_Site_Selection_Model.xlsx) | **2,870 native Excel formulas** (zero errors); Sheet 1 parameter tuning recalculates all 240 grids live; Sheet 5 new-site simulator predicts `129.40` for `NS_G147` |
| **Deliverable 3: Interactive Map & 5 High-Res Figures** | [Folium Interactive Map](outputs/maps/nanshan_luckin_site_selection_map.html) | Interactive Leaflet layers for 8 subdistricts, 240 S/A/B/C grids, 413 branded stores & Top 5 blue-ocean grids, plus 5 publication-grade 300-DPI figures |
| **Deliverable 4: SQLite Data Warehouse & SQL** | [Warehouse Schema](sql/01_schema.sql) · [5 Business SQL Queries](sql/02_exploratory_queries.sql) | `data/processed/luckin_nanshan.db` (7 normalized tables) powering subdistrict share, S/A/B/C coverage, blue-ocean screening, Top 3 residuals & POI breakdowns |

---

## 2. Project Overview & Role Alignment

This repository implements an end-to-end **retail site selection & spatial modeling pipeline** for **Luckin Coffee** in **Nanshan District, Shenzhen** (8 subdistricts, `203.88 km²`, `1,795,826` 7th Census residents), directly mapped to the five responsibilities of a **Site Selection & Model Research** role:

| JD Responsibility | Implemented Modules | Verified Output & Business Impact |
|---|---|---|
| **1. Trade-Area Scanning & Competitive Benchmarking** | [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`02_exploratory_queries.sql`](sql/02_exploratory_queries.sql) | Captured **413 branded stores** (**Luckin 193**, **Starbucks 111**, **Manner 64**, **Cotti 45**), quantifying Luckin's 46.7% district share and 66.7% dominance in Taoyuan University Town |
| **2. Compliant Multi-Source Data Pipeline** | [`00_fetch_boundary.py`](src/00_fetch_boundary.py) · [`01_fetch_amap_pois.py`](src/01_fetch_amap_pois.py) · [`dianping_samples.csv`](data/manual/dianping_samples.csv) | **640** Amap v3 API calls across **80** 2km tiles yielding **6,256** environment POIs; exact Dasymetric census allocation; **zero-scraping** manual collection of 30 stratified store samples (23 Dianping + 7 Amap fallback) |
| **3. Two-Tier Macro & Micro Spatial Modeling** | [`02_build_sqlite_and_grids.py`](src/02_build_sqlite_and_grids.py) · [`03_model_and_excel.py`](src/03_model_and_excel.py) | **Macro**: 240 `1km × 1km` grids scored into S(25)/A(48)/B(84)/C(83) identifying **17 A-tier blue-ocean grids**; **Micro**: 500m buffer `ols_30_log1p` regression & fallback sensitivity test |
| **4. Integrated Decision Tool Stack** | [`excel_builder.py`](src/excel_builder.py) · [`map_builder.py`](src/map_builder.py) · [`05_build_report.py`](src/05_build_report.py) · [`06_build_ppt_master_deck.py`](src/06_build_ppt_master_deck.py) | SQLite single source of truth feeding Python spatial analytics, a **2,870-formula** 5-Sheet Excel simulator, an interactive Folium map, and a 17-page native editable PPTX deck (plus optional local 14-page report export) |
| **5. Post-Mortem & Expansion Strategy** | [`charts_micro.py`](src/charts_micro.py) · [`report_pages_part2.py`](src/report_pages_part2.py) | Top 3 positive residual audit (Kexing North Gate `+411.19`, Baoneng All City `+248.48`, Cultural Plaza `+195.88`), Top 5 blue-ocean store format playbooks & proxy caveats |

---

## 3. Verified Dataset & Modeling Summary

### 3.1 Multi-Source Dataset & Macro 1km Grid Findings

- **Stores & Environment POIs**: `413` branded coffee stores (`Luckin` **193**, `Starbucks` **111**, `Manner` **64**, `Cotti` **45**) and `6,256` environment POIs (`office` **2,474**, `residential` **2,149**, `cafe_all` **1,167**, `metro` **466**), acquired across **80** `2km × 2km` search tiles (**640** cached calls).
- **Dasymetric Census Conservation & Macro Tiers**: `240` `1km × 1km` metric grids (`EPSG:32649`) strictly conserve **1,795,826** 7th Census residents. Using the 4-factor weighted score (Office `30%`, Population Density `25%`, Metro Accessibility `25%`, Competitor Density `20%`), grids stratify into **S=25** (avg `0.5603`, 96 Luckin, 0 gap), **A=48** (avg `0.3094`, 77 Luckin, 17 gaps), **B=84** (avg `0.1410`, 20 Luckin), and **C=83** (avg `0.0427`, 0 Luckin). Together, **S+A tiers cover 77.8% of Nanshan's population and 89.6% (173/193) of existing Luckin stores**.
- **Top 5 A-Tier Blue-Ocean Grids** (from 17 S/A grids with `luckin_count = 0`: Shahe 8, Nanshan 4, Taoyuan 2, Shekou 2, Nantou 1):
  1. **`NS_G149`** (Nanshan · `0.3968` · 49,104 pop / 64 residential / 24 office / 1 competitor) — Community + Office Express
  2. **`NS_G163`** (Nanshan · `0.3923` · 59,079 pop / 77 residential / 0 competitors) — Pure White-Space High-Density Delivery
  3. **`NS_G147`** (Nanshan · `0.3028` · 34 office / 10 metro exits at 199.5m / 0 competitors) — Qianhai Metro Hub Express (Sheet 5 predicts `129.40`)
  4. **`NS_G101`** (Shahe · `0.2791` · 31 office / 11 total cafes / 2 chain competitors) — OCT Office Kiosk
  5. **`NS_G103`** (Nantou · `0.2768` · 5 metro exits at 203.5m / 2 chain competitors) — Nantou Metro Community Fill-In

![1km Grid Tiers & Brand Competition](outputs/figures/01_nanshan_grid_competition.png)

![17 A-Tier Blue-Ocean Grids & Top 5 Candidates](outputs/figures/02_blue_ocean_candidates.png)

### 3.2 Micro 500m OLS Sensitivity & Top 3 Positive Residual Audit

- **Primary Model (`ols_30_log1p`)**: Across 30 manually sampled stores (23 Dianping + 7 Amap fallback; review range `4–517`, median `46.0`, mean `83.7`, skewness `2.6119`), `log1p` transformation resolves non-normality (`ols_30_raw` JB `p=0.0002`, MAE=`66.84` vs **`ols_30_log1p` `R²=0.2167`, `Adj-R²=0.0124`, JB `p=0.4654`, MAE=`61.58`**) and guarantees strictly positive `expm1()` predictions.
- **Mixed-Source Sensitivity (`ols_30_dummy_log1p`)**: Adding `is_amap_fallback` lifts **`R²` to `0.3727`** (**`Adj-R²=0.1731`**, JB `p=0.6375`, MAE=`57.32`), with **`is_amap_fallback` coef = `-1.1778` (`p=0.0288`)**, confirming systematic downward scale bias in Amap fallback counts while keeping the clean primary specification for Dianping-calibrated simulation.
- **Top 3 Positive Residual Stores**:
  1. **Luckin Coffee (Kexing Science Park North Gate)** (Nantou · S-tier · actual `517` vs pred `105.81` → **`+411.19`**): Mega tech-park daytime headcount & mature-store review accumulation uncaptured by raw office POI counts.
  2. **Luckin Coffee (Baoneng All City)** (Shekou · A-tier · actual `299` vs pred `50.52` → **`+248.48`**): Destination shopping-mall weekday + weekend dual-peak traffic compensating for low surrounding office count (`7`).
  3. **Luckin Coffee (High-Tech Park Cultural Plaza)** (Nantou · S-tier · actual `275` vs pred `79.12` → **`+195.88`**): Prime metro-hub frontage (`67.95m`, 13 exits) & 67 offices driving pickup velocity despite 6 competitors.

![Micro 500m Correlations & OLS Sensitivity](outputs/figures/03_micro_correlation_ols.png)

![Top 3 Positive Residual Diagnostics](outputs/figures/04_residual_top3_diagnosis.png)

---

## 4. CRS, Compliance & Transparent Limitations

- **Coordinate Reference Systems**: Raw Amap API `GCJ-02` → canonical storage & web maps in `WGS-84` (`EPSG:4326`) → metric 1km grids, land area & 500m Euclidean buffers in `UTM Zone 49N` (`EPSG:32649`).
- **Compliance Guardrails**:
  - **Zero Scraping**: Dianping metrics in [`dianping_samples.csv`](data/manual/dianping_samples.csv) are 100% manually collected.
  - **Secrets & Test Isolation**: `.env` is strictly gitignored (only `.env.example` is tracked); all synthetic test fixtures run inside `pytest`'s `tmp_path` with zero contamination of production data.
- **Disclosed Limitations**:
  1. **Amap High-Density Tile Cap**: Cache and log inspection of the 80 2km tiles (640 calls) shows pagination cap hits in ultra-dense CBD tiles — notably **Tile 38 `office` returned `225 / 287`** reported POIs and **Tile 31 `cafe_all` returned `50 / 53`** (alongside Tile 50 `office` 207, Tile 51 `office` 204, Tile 37 `residential` 201). Production refresh should subdivide CBD tiles to 500m.
  2. **Proxy & Store-Age Accumulation**: Review counts measure cumulative platform visibility rather than daily cup volume or revenue, creating tenure bias between mature and newly opened stores.
  3. **Boundary & Commercial Constraints**: Open DataV boundaries and anchor/text-assisted Voronoi subdistrict assignments introduce minor edge approximations; rent, utility/engineering feasibility, and 15-minute delivery isochrones await Phase 2 enterprise data integration.

---

## 5. End-to-End Reproduction & Verification

```bash
# 1. Create and activate virtual environment (Python 3.9+)
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# 2. Configure Amap Web Service API Key (keep .env local and untracked)
cp .env.example .env
# Edit .env and set AMAP_API_KEY=...

# 3. Phase 0: Validate boundaries & generate framework diagram
.venv/bin/python src/00_fetch_boundary.py
.venv/bin/python src/00_make_framework_diagram.py

# 4. Phase 1: Dry-run & execute tiled Amap POI acquisition
.venv/bin/python src/01_fetch_amap_pois.py --dry-run
.venv/bin/python src/01_fetch_amap_pois.py

# 5. Phase 2: Build 1km grids, Dasymetric census allocation, SQLite DB & sample template
.venv/bin/python src/02_build_sqlite_and_grids.py
# (Manual step) Populate 30 stratified stores in data/manual/dianping_samples.csv (zero scraping)

# 6. Phase 3: 500m buffer features, OLS models, 5-Sheet Dynamic Excel, figures & Folium map
.venv/bin/python src/03_model_and_excel.py
.venv/bin/python src/04_visualize_and_maps.py

# 7. Phase 4 (optional local build): Generate 14-page 16:9 consulting report (Playwright DOM overflow audit; kept local-only)
.venv/bin/python src/05_build_report.py

# 8. Phase 5 (optional local rebuild): Generate 17-page 16:9 decoupled native editable PPTX (native tables/charts, OMML & notes)
.venv/bin/python src/06_build_ppt_master_deck.py

# 9. Run full automated test suite (Phase 1 + Phase 3 + Phase 4 + Phase 5; local-only artifact checks skip cleanly on fresh clone)
.venv/bin/pytest -v
```

> **Roadmap Status**:
> - [x] **Phase 1**: Project scaffolding, research framework diagram, SQLite & 1km grid infrastructure (Completed)
> - [x] **Phase 2**: 80-tile / 640-call live Amap POI acquisition & manual 30-store zero-scraping entry (Completed)
> - [x] **Phase 3**: 500m micro features, 6 OLS specifications, 2,870-formula 5-Sheet Excel, 4 thematic 300-DPI figures & Folium map (Completed)
> - [x] **Phase 4**: 14-page consulting report generator (Playwright DOM zero-overflow audit), bilingual READMEs & security checks (Completed)
> - [x] **Phase 5**: 17-page 16:9 visually decoupled native editable PPTX deck (native tables/charts, OMML equations & full speaker notes) & full `pytest` verification (Completed)
