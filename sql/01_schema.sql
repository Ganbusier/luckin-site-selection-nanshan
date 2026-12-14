-- =============================================================================
-- Luckin Coffee Nanshan Site Selection - SQLite Data Warehouse Schema (7 Tables)
-- Canonical CRS for all lng/lat columns: WGS-84 (EPSG:4326)
-- =============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS store_buffer_features;
DROP TABLE IF EXISTS grid_scores;
DROP TABLE IF EXISTS dianping_samples;
DROP TABLE IF EXISTS coffee_stores;
DROP TABLE IF EXISTS pois_raw;
DROP TABLE IF EXISTS grids_1km;
DROP TABLE IF EXISTS subdistricts;

-- 1. Subdistrict census & reference metadata (8 Nanshan subdistricts)
CREATE TABLE subdistricts (
    subdistrict_cn  TEXT PRIMARY KEY,
    subdistrict_en  TEXT NOT NULL,
    population      INTEGER NOT NULL CHECK (population > 0),
    pop_share_pct   REAL NOT NULL,
    ref_area_km2    REAL NOT NULL,
    key_zones       TEXT,
    source_note     TEXT
);

-- 2. 1km x 1km metric grids clipped to Nanshan land boundary (EPSG:32649)
CREATE TABLE grids_1km (
    grid_id               TEXT PRIMARY KEY,
    subdistrict_cn        TEXT NOT NULL REFERENCES subdistricts(subdistrict_cn),
    center_lng            REAL NOT NULL,
    center_lat            REAL NOT NULL,
    land_area_km2         REAL NOT NULL CHECK (land_area_km2 > 0),
    est_population        REAL NOT NULL DEFAULT 0.0,
    pop_density           REAL NOT NULL DEFAULT 0.0,
    office_poi_count      INTEGER NOT NULL DEFAULT 0,
    residential_poi_count INTEGER NOT NULL DEFAULT 0,
    metro_count           INTEGER NOT NULL DEFAULT 0,
    nearest_metro_m       REAL,
    competitor_count      INTEGER NOT NULL DEFAULT 0,
    luckin_count          INTEGER NOT NULL DEFAULT 0,
    geometry_wkt          TEXT NOT NULL
);

-- 3. Environment POIs from Amap Web Service v3 (deduplicated, WGS-84)
CREATE TABLE pois_raw (
    poi_id          TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    category        TEXT NOT NULL,  -- 'office' | 'residential' | 'metro' | 'cafe_all'
    amap_typecode   TEXT,
    address         TEXT,
    township        TEXT,
    subdistrict_cn  TEXT REFERENCES subdistricts(subdistrict_cn),
    lng             REAL NOT NULL,
    lat             REAL NOT NULL,
    grid_id         TEXT REFERENCES grids_1km(grid_id)
);

-- 4. Branded coffee stores (Luckin, Starbucks, Manner, Cotti)
CREATE TABLE coffee_stores (
    store_id             TEXT PRIMARY KEY,
    brand                TEXT NOT NULL,  -- 'Luckin' | 'Starbucks' | 'Manner' | 'Cotti'
    name                 TEXT NOT NULL,
    address              TEXT,
    township             TEXT,
    subdistrict_cn       TEXT REFERENCES subdistricts(subdistrict_cn),
    lng                  REAL NOT NULL,
    lat                  REAL NOT NULL,
    grid_id              TEXT REFERENCES grids_1km(grid_id),
    is_sample_candidate  INTEGER NOT NULL DEFAULT 0
);

-- 5. Manual Dianping sample table (strictly manual input, zero scraping)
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
);

-- 6. Grid macro-location scores & S/A/B/C grades
CREATE TABLE grid_scores (
    grid_id          TEXT PRIMARY KEY REFERENCES grids_1km(grid_id),
    score_pop        REAL NOT NULL,
    score_office     REAL NOT NULL,
    score_metro      REAL NOT NULL,
    score_comp       REAL NOT NULL,
    total_score      REAL NOT NULL,
    grade            TEXT NOT NULL CHECK (grade IN ('S', 'A', 'B', 'C')),
    luckin_gap_flag  INTEGER NOT NULL DEFAULT 0
);

-- 7. Store 500m micro-location buffer features & OLS residuals (populated in Phase 2/3)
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
);

-- Indexes for analytical queries
CREATE INDEX idx_grids_subdistrict ON grids_1km(subdistrict_cn);
CREATE INDEX idx_pois_category ON pois_raw(category);
CREATE INDEX idx_pois_grid ON pois_raw(grid_id);
CREATE INDEX idx_stores_brand ON coffee_stores(brand);
CREATE INDEX idx_stores_subdistrict ON coffee_stores(subdistrict_cn);
CREATE INDEX idx_stores_grid ON coffee_stores(grid_id);
CREATE INDEX idx_scores_grade ON grid_scores(grade);
