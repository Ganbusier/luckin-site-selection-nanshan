"""Fetch branded coffee stores and environment POIs in Nanshan via tiled Amap Web Service v3 API."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import geopandas as gpd
import pandas as pd
import requests
from dotenv import load_dotenv
from shapely.geometry import Point, box

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from geo_utils import (
    CRS_UTM49N,
    CRS_WGS84,
    gcj02_to_wgs84,
    to_metric_gdf,
    to_wgs84_gdf,
    wgs84_to_gcj02,
)

AMAP_POLYGON_URL = "https://restapi.amap.com/v3/place/polygon"
RAW_DIR = ROOT_DIR / "data" / "raw"
CACHE_DIR = RAW_DIR / "cache"
BOUNDARY_PATH = RAW_DIR / "nanshan_boundary.geojson"
STORES_OUT = RAW_DIR / "coffee_stores_amap.csv"
ENV_POIS_OUT = RAW_DIR / "environment_pois_amap.csv"

# 4 target coffee brands (searched with types=050500 to avoid non-cafe false positives)
BRAND_QUERIES: List[Tuple[str, str, str]] = [
    ("Luckin", "瑞幸咖啡", "050500"),
    ("Starbucks", "星巴克", "050500"),
    ("Manner", "Manner", "050500"),
    ("Cotti", "库迪咖啡", "050500"),
]

# 4 environment POI categories
ENV_QUERIES: List[Tuple[str, str, str]] = [
    ("office", "", "120201"),
    ("residential", "", "120302"),
    ("metro", "", "150500|150501"),
    ("cafe_all", "", "050500"),
]


def build_search_tiles(boundary_path: Path, tile_size_m: float = 2000.0) -> List[Tuple[int, Tuple[float, float, float, float]]]:
    """Generate 2km x 2km metric tiles intersecting Nanshan boundary, returning WGS-84 bboxes."""
    boundary_wgs = gpd.read_file(boundary_path)
    boundary_utm = to_metric_gdf(boundary_wgs)
    geom_utm = boundary_utm.geometry.union_all()

    minx, miny, maxx, maxy = geom_utm.bounds
    tiles_utm = []
    x = minx
    tile_idx = 0
    while x < maxx:
        y = miny
        while y < maxy:
            cell = box(x, y, x + tile_size_m, y + tile_size_m)
            if cell.intersects(geom_utm):
                tile_idx += 1
                tiles_utm.append({"tile_id": tile_idx, "geometry": cell})
            y += tile_size_m
        x += tile_size_m

    tiles_gdf_utm = gpd.GeoDataFrame(tiles_utm, crs=CRS_UTM49N)
    tiles_gdf_wgs = to_wgs84_gdf(tiles_gdf_utm)

    result = []
    for _, row in tiles_gdf_wgs.iterrows():
        b = row.geometry.bounds  # (min_lng, min_lat, max_lng, max_lat) in WGS-84
        result.append((int(row["tile_id"]), b))
    return result


def normalize_brand(name: str, expected_brand: str) -> Optional[str]:
    """Strict brand normalization & false-positive filtering."""
    low = name.lower().strip()
    if expected_brand == "Luckin":
        if "瑞幸" in name or "luckin" in low:
            if any(bad in name for bad in ("总部", "仓库", "供应链")):
                return None
            return "Luckin"
    elif expected_brand == "Starbucks":
        if "星巴克" in name or "starbucks" in low:
            return "Starbucks"
    elif expected_brand == "Manner":
        if re.search(r"\bmanner\b", low) or "manner咖啡" in low:
            return "Manner"
    elif expected_brand == "Cotti":
        if "库迪" in name or "cotti" in low:
            return "Cotti"
    return None


def bbox_wgs84_to_amap_polygon_str(bbox_wgs: Tuple[float, float, float, float]) -> str:
    """Convert WGS-84 bbox to GCJ-02 closed rectangle string for Amap place/polygon."""
    min_lng, min_lat, max_lng, max_lat = bbox_wgs
    sw_lng, sw_lat = wgs84_to_gcj02(min_lng, min_lat)
    ne_lng, ne_lat = wgs84_to_gcj02(max_lng, max_lat)
    coords = [
        f"{sw_lng:.6f},{sw_lat:.6f}",
        f"{ne_lng:.6f},{sw_lat:.6f}",
        f"{ne_lng:.6f},{ne_lat:.6f}",
        f"{sw_lng:.6f},{ne_lat:.6f}",
        f"{sw_lng:.6f},{sw_lat:.6f}",
    ]
    return ";".join(coords)


def fetch_tile_pois(
    api_key: str,
    tile_id: int,
    bbox_wgs: Tuple[float, float, float, float],
    query_tag: str,
    keywords: str,
    types: str,
    cache_dir: Path,
    sleep_sec: float = 0.38,
    max_retries: int = 6,
    session: Optional[requests.Session] = None,
) -> List[dict]:
    """Fetch all pages for one tile & query type, with JSON caching and QPS backoff."""
    cache_file = cache_dir / f"tile_{tile_id:03d}_{query_tag}.json"
    if cache_file.exists():
        with cache_file.open("r", encoding="utf-8") as f:
            return json.load(f)

    if session is None:
        session = requests.Session()
        session.trust_env = False

    polygon_str = bbox_wgs84_to_amap_polygon_str(bbox_wgs)
    all_pois: List[dict] = []
    page = 1
    offset = 25
    reported_count = 0

    while True:
        params = {
            "key": api_key,
            "polygon": polygon_str,
            "types": types,
            "offset": offset,
            "page": page,
            "extensions": "base",
        }
        if keywords:
            params["keywords"] = keywords

        payload = None
        for attempt in range(max_retries):
            try:
                resp = session.get(AMAP_POLYGON_URL, params=params, timeout=15)
                resp.raise_for_status()
                payload = resp.json()
            except requests.RequestException as exc:
                if attempt == max_retries - 1:
                    raise RuntimeError(f"Amap request failed on tile {tile_id} ({query_tag}): {exc}") from exc
                time.sleep(min(1.0 * (2 ** attempt), 15.0))
                continue

            if payload.get("status") == "1":
                break

            info = str(payload.get("info", "Unknown Amap API error"))
            infocode = str(payload.get("infocode", ""))
            if ("QPS" in info or infocode in ("10019", "10020", "10021")) and attempt < max_retries - 1:
                time.sleep(min(1.2 * (2 ** attempt), 15.0))
                continue
            raise RuntimeError(f"Amap API error on tile {tile_id} ({query_tag}): {info} (infocode={infocode})")

        assert payload is not None
        if page == 1:
            try:
                reported_count = int(payload.get("count", 0))
            except (TypeError, ValueError):
                reported_count = 0

        pois = payload.get("pois", [])
        all_pois.extend(pois)

        if len(pois) < offset or page >= 35:
            if page >= 35:
                print(f"  [WARN] Tile {tile_id} ({query_tag}) reached page cap (35 pages / {len(all_pois)} POIs); consider smaller tiles.")
            elif len(pois) == 0 and reported_count > len(all_pois):
                print(
                    f"  [WARN] Tile {tile_id} ({query_tag}) returned {len(all_pois)} of {reported_count} reported POIs (possible API cap)."
                )
            break
        page += 1
        time.sleep(sleep_sec)

    cache_dir.mkdir(parents=True, exist_ok=True)
    with cache_file.open("w", encoding="utf-8") as f:
        json.dump(all_pois, f, ensure_ascii=False)

    time.sleep(sleep_sec)
    return all_pois


def parse_and_clip_pois(
    raw_items: List[Tuple[str, dict]],
    boundary_geom,
    is_brand: bool,
) -> pd.DataFrame:
    """Deduplicate by Amap ID, convert GCJ-02 -> WGS-84, and clip to Nanshan boundary."""
    seen_ids = set()
    rows = []
    for tag, poi in raw_items:
        poi_id = str(poi.get("id", "")).strip()
        if not poi_id or poi_id in seen_ids:
            continue

        loc = str(poi.get("location", ""))
        if "," not in loc:
            continue
        gcj_lng_s, gcj_lat_s = loc.split(",", 1)
        try:
            wgs_lng, wgs_lat = gcj02_to_wgs84(float(gcj_lng_s), float(gcj_lat_s))
        except ValueError:
            continue

        if not boundary_geom.contains(Point(wgs_lng, wgs_lat)):
            continue

        name = str(poi.get("name", "")).strip()
        if is_brand:
            brand = normalize_brand(name, tag)
            if brand is None:
                continue
        else:
            brand = None

        seen_ids.add(poi_id)
        addr = poi.get("address", "")
        if isinstance(addr, list):
            addr = ""
        township = poi.get("adname", "")
        if isinstance(township, list):
            township = ""

        row = {
            "poi_id" if not is_brand else "store_id": poi_id,
            "name": name,
            "amap_typecode": str(poi.get("typecode", "")),
            "address": str(addr),
            "township": str(township),
            "lng": round(wgs_lng, 6),
            "lat": round(wgs_lat, 6),
        }
        if is_brand:
            row["brand"] = brand
        else:
            row["category"] = tag
        rows.append(row)

    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Nanshan POIs & coffee stores from Amap v3.")
    parser.add_argument("--dry-run", action="store_true", help="Print tile/quota plan without network calls.")
    parser.add_argument("--tile-size-m", type=float, default=2000.0, help="Metric tile size in meters.")
    args = parser.parse_args()

    load_dotenv(ROOT_DIR / ".env")
    env_exists = (ROOT_DIR / ".env").exists()
    api_key = os.getenv("AMAP_API_KEY", "").strip()
    key_configured = bool(api_key and api_key != "your_amap_web_service_key_here")

    if not BOUNDARY_PATH.exists():
        raise FileNotFoundError(f"Boundary not found: {BOUNDARY_PATH}. Run src/00_fetch_boundary.py first.")

    tiles = build_search_tiles(BOUNDARY_PATH, tile_size_m=args.tile_size_m)
    total_queries = len(BRAND_QUERIES) + len(ENV_QUERIES)
    est_min_calls = len(tiles) * total_queries
    est_max_calls = est_min_calls * 3  # assuming avg ~1-3 pages per tile

    if args.dry_run:
        print("=== Amap POI Acquisition Dry Run ===")
        print(f"  Boundary file     : {BOUNDARY_PATH}")
        print(f"  Tile size         : {args.tile_size_m:.0f}m x {args.tile_size_m:.0f}m")
        print(f"  Intersecting tiles: {len(tiles)}")
        print(f"  Query categories  : {total_queries} ({len(BRAND_QUERIES)} brands + {len(ENV_QUERIES)} env POI types)")
        print(f"  Est. API calls    : {est_min_calls} - {est_max_calls} (Amap free tier: 5,000/day)")
        print(f"  .env present      : {env_exists}")
        print(f"  AMAP_API_KEY ready: {key_configured}")
        return

    if not key_configured:
        raise RuntimeError(
            "AMAP_API_KEY is missing or still placeholder in .env. "
            "Copy .env.example to .env and set your Amap Web Service key."
        )

    boundary_geom = gpd.read_file(BOUNDARY_PATH).geometry.union_all()
    session = requests.Session()
    session.trust_env = False

    brand_raw: List[Tuple[str, dict]] = []
    for brand, kw, types in BRAND_QUERIES:
        print(f"Fetching brand: {brand} ({kw}) across {len(tiles)} tiles ...")
        for tid, bbox in tiles:
            pois = fetch_tile_pois(api_key, tid, bbox, f"brand_{brand}", kw, types, CACHE_DIR, session=session)
            for p in pois:
                brand_raw.append((brand, p))

    stores_df = parse_and_clip_pois(brand_raw, boundary_geom, is_brand=True)
    stores_df.to_csv(STORES_OUT, index=False, encoding="utf-8-sig")
    print(f"Saved {len(stores_df)} branded coffee stores -> {STORES_OUT}")

    env_raw: List[Tuple[str, dict]] = []
    for cat, kw, types in ENV_QUERIES:
        print(f"Fetching environment POIs: {cat} (types={types}) across {len(tiles)} tiles ...")
        for tid, bbox in tiles:
            pois = fetch_tile_pois(api_key, tid, bbox, f"env_{cat}", kw, types, CACHE_DIR, session=session)
            for p in pois:
                env_raw.append((cat, p))

    env_df = parse_and_clip_pois(env_raw, boundary_geom, is_brand=False)
    env_df.to_csv(ENV_POIS_OUT, index=False, encoding="utf-8-sig")
    print(f"Saved {len(env_df)} environment POIs -> {ENV_POIS_OUT}")


if __name__ == "__main__":
    main()
