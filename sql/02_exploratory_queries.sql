-- =============================================================================
-- Luckin Coffee Nanshan Site Selection - 5 Reusable Business SQL Queries
-- =============================================================================

-- Q1: Brand share & competitive landscape by subdistrict
SELECT
    s.subdistrict_cn,
    s.population,
    COUNT(c.store_id) AS total_brand_stores,
    SUM(CASE WHEN c.brand = 'Luckin' THEN 1 ELSE 0 END) AS luckin_stores,
    SUM(CASE WHEN c.brand = 'Starbucks' THEN 1 ELSE 0 END) AS starbucks_stores,
    SUM(CASE WHEN c.brand = 'Manner' THEN 1 ELSE 0 END) AS manner_stores,
    SUM(CASE WHEN c.brand = 'Cotti' THEN 1 ELSE 0 END) AS cotti_stores,
    ROUND(
        100.0 * SUM(CASE WHEN c.brand = 'Luckin' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(c.store_id), 0),
        1
    ) AS luckin_share_pct
FROM subdistricts s
LEFT JOIN coffee_stores c ON s.subdistrict_cn = c.subdistrict_cn
GROUP BY s.subdistrict_cn, s.population
ORDER BY luckin_stores DESC, s.population DESC;


-- Q2: S/A/B/C grid tier coverage validation (population vs Luckin penetration)
SELECT
    gs.grade,
    COUNT(*) AS grid_count,
    ROUND(SUM(g.land_area_km2), 2) AS total_land_km2,
    ROUND(SUM(g.est_population), 0) AS total_est_pop,
    SUM(g.luckin_count) AS total_luckin_stores,
    SUM(g.competitor_count) AS total_competitor_stores,
    ROUND(100000.0 * SUM(g.luckin_count) / NULLIF(SUM(g.est_population), 0), 2) AS luckin_per_100k_pop
FROM grid_scores gs
JOIN grids_1km g ON gs.grid_id = g.grid_id
GROUP BY gs.grade
ORDER BY CASE gs.grade WHEN 'S' THEN 1 WHEN 'A' THEN 2 WHEN 'B' THEN 3 ELSE 4 END;


-- Q3: High-potential blue-ocean grids (S/A tier with 0 Luckin stores)
SELECT
    g.grid_id,
    g.subdistrict_cn,
    gs.grade,
    ROUND(gs.total_score, 3) AS total_score,
    ROUND(g.est_population, 0) AS est_population,
    g.office_poi_count,
    g.residential_poi_count,
    ROUND(g.nearest_metro_m, 0) AS nearest_metro_m,
    g.competitor_count,
    g.center_lng,
    g.center_lat
FROM grids_1km g
JOIN grid_scores gs ON g.grid_id = gs.grid_id
WHERE gs.grade IN ('S', 'A')
  AND g.luckin_count = 0
ORDER BY gs.total_score DESC
LIMIT 15;


-- Q4: Top 3 residual deviation store review (OLS predicted vs manual Dianping reviews)
SELECT
    c.store_id,
    c.name AS store_name,
    c.subdistrict_cn,
    ds.prelim_grade,
    ds.data_source,
    ds.dianping_review_count,
    ds.dianping_rating,
    ROUND(sbf.predicted_reviews, 1) AS predicted_reviews,
    ROUND(sbf.residual_reviews, 1) AS residual_reviews,
    ROUND(ABS(sbf.residual_reviews), 1) AS abs_residual,
    ds.store_scene_note
FROM store_buffer_features sbf
JOIN coffee_stores c ON sbf.store_id = c.store_id
JOIN dianping_samples ds ON c.store_id = ds.store_id
WHERE sbf.residual_reviews IS NOT NULL
ORDER BY ABS(sbf.residual_reviews) DESC
LIMIT 3;


-- Q5: Candidate new site surrounding POI summary (top S/A blue-ocean grids)
SELECT
    g.grid_id,
    g.subdistrict_cn,
    gs.grade,
    ROUND(gs.total_score, 3) AS total_score,
    SUM(CASE WHEN p.category = 'office' THEN 1 ELSE 0 END) AS office_pois,
    SUM(CASE WHEN p.category = 'residential' THEN 1 ELSE 0 END) AS residential_pois,
    SUM(CASE WHEN p.category = 'metro' THEN 1 ELSE 0 END) AS metro_pois,
    SUM(CASE WHEN p.category = 'cafe_all' THEN 1 ELSE 0 END) AS all_cafe_pois,
    g.center_lng,
    g.center_lat
FROM grids_1km g
JOIN grid_scores gs ON g.grid_id = gs.grid_id
LEFT JOIN pois_raw p ON g.grid_id = p.grid_id
WHERE gs.grade IN ('S', 'A')
  AND g.luckin_count = 0
GROUP BY g.grid_id, g.subdistrict_cn, gs.grade, gs.total_score, g.center_lng, g.center_lat
ORDER BY gs.total_score DESC
LIMIT 10;
