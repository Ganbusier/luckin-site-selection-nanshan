"""Geospatial utilities: GCJ-02 <-> WGS-84 datum transforms, UTM 49N projections, and subdistrict resolution."""

from __future__ import annotations

import math
from typing import Any, Optional, Tuple

import geopandas as gpd
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point
from shapely.geometry.base import BaseGeometry
from shapely.ops import transform as shapely_transform

CRS_WGS84 = "EPSG:4326"
CRS_UTM49N = "EPSG:32649"

# Krasovsky 1940 ellipsoid constants used by GCJ-02
_PI = math.pi
_A = 6378245.0
_EE = 0.00669342162296594323

_TRANSFORMER_TO_UTM = Transformer.from_crs(CRS_WGS84, CRS_UTM49N, always_xy=True)
_TRANSFORMER_TO_WGS = Transformer.from_crs(CRS_UTM49N, CRS_WGS84, always_xy=True)


def _out_of_china(lng: float, lat: float) -> bool:
    """Return True if coordinates fall outside the China bounding box."""
    return not (72.004 <= lng <= 137.8347 and 0.8293 <= lat <= 55.8271)


def _transform_lat(x: float, y: float) -> float:
    ret = (
        -100.0
        + 2.0 * x
        + 3.0 * y
        + 0.2 * y * y
        + 0.1 * x * y
        + 0.2 * math.sqrt(abs(x))
    )
    ret += (20.0 * math.sin(6.0 * x * _PI) + 20.0 * math.sin(2.0 * x * _PI)) * 2.0 / 3.0
    ret += (20.0 * math.sin(y * _PI) + 40.0 * math.sin(y / 3.0 * _PI)) * 2.0 / 3.0
    ret += (160.0 * math.sin(y / 12.0 * _PI) + 320.0 * math.sin(y * _PI / 30.0)) * 2.0 / 3.0
    return ret


def _transform_lng(x: float, y: float) -> float:
    ret = (
        300.0
        + x
        + 2.0 * y
        + 0.1 * x * x
        + 0.1 * x * y
        + 0.1 * math.sqrt(abs(x))
    )
    ret += (20.0 * math.sin(6.0 * x * _PI) + 20.0 * math.sin(2.0 * x * _PI)) * 2.0 / 3.0
    ret += (20.0 * math.sin(x * _PI) + 40.0 * math.sin(x / 3.0 * _PI)) * 2.0 / 3.0
    ret += (150.0 * math.sin(x / 12.0 * _PI) + 300.0 * math.sin(x / 30.0 * _PI)) * 2.0 / 3.0
    return ret


def _delta(lng: float, lat: float) -> Tuple[float, float]:
    dlat = _transform_lat(lng - 105.0, lat - 35.0)
    dlng = _transform_lng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * _PI
    magic = math.sin(radlat)
    magic = 1.0 - _EE * magic * magic
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((_A * (1.0 - _EE)) / (magic * sqrtmagic) * _PI)
    dlng = (dlng * 180.0) / (_A / sqrtmagic * math.cos(radlat) * _PI)
    return dlng, dlat


def wgs84_to_gcj02(lng: float, lat: float) -> Tuple[float, float]:
    """Convert WGS-84 (EPSG:4326) longitude/latitude to GCJ-02."""
    if _out_of_china(lng, lat):
        return lng, lat
    dlng, dlat = _delta(lng, lat)
    return lng + dlng, lat + dlat


def gcj02_to_wgs84(lng: float, lat: float) -> Tuple[float, float]:
    """Convert GCJ-02 longitude/latitude to WGS-84 (EPSG:4326) with iterative refinement."""
    if _out_of_china(lng, lat):
        return lng, lat
    # Two-step iterative inverse reduces residual error to < 0.01 m
    wgs_lng, wgs_lat = lng, lat
    for _ in range(3):
        gcj_lng, gcj_lat = wgs84_to_gcj02(wgs_lng, wgs_lat)
        wgs_lng += lng - gcj_lng
        wgs_lat += lat - gcj_lat
    return wgs_lng, wgs_lat


def transform_geometry_gcj02_to_wgs84(geom: BaseGeometry) -> BaseGeometry:
    """Transform a Shapely geometry from GCJ-02 to WGS-84."""
    return shapely_transform(lambda x, y, z=None: gcj02_to_wgs84(x, y), geom)


def wgs84_to_utm49n(lng: float, lat: float) -> Tuple[float, float]:
    """Project WGS-84 (lng, lat) to UTM Zone 49N (x_m, y_m)."""
    return _TRANSFORMER_TO_UTM.transform(lng, lat)


def utm49n_to_wgs84(x: float, y: float) -> Tuple[float, float]:
    """Project UTM Zone 49N (x_m, y_m) back to WGS-84 (lng, lat)."""
    return _TRANSFORMER_TO_WGS.transform(x, y)


def to_metric_gdf(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Convert a GeoDataFrame to metric UTM Zone 49N (EPSG:32649)."""
    if gdf.crs is None:
        gdf = gdf.set_crs(CRS_WGS84)
    return gdf.to_crs(CRS_UTM49N)


def to_wgs84_gdf(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Convert a GeoDataFrame to canonical WGS-84 (EPSG:4326)."""
    if gdf.crs is None:
        gdf = gdf.set_crs(CRS_UTM49N)
    return gdf.to_crs(CRS_WGS84)


def metric_distance_m(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    """Compute Euclidean distance in meters in UTM Zone 49N between two WGS-84 points."""
    x1, y1 = wgs84_to_utm49n(lng1, lat1)
    x2, y2 = wgs84_to_utm49n(lng2, lat2)
    return math.hypot(x2 - x1, y2 - y1)


def resolve_subdistrict(
    lng: float,
    lat: float,
    subdistricts_gdf: Optional[gpd.GeoDataFrame] = None,
    anchors_df: Optional[pd.DataFrame] = None,
    text_hint: Optional[str] = None,
    known_names: Optional[Tuple[str, ...]] = None,
) -> Optional[str]:
    """Resolve a point (WGS-84) to one of the Nanshan subdistricts.

    Priority:
    1. Explicit text match (e.g. Amap `township` or `address` containing '粤海街道').
    2. Spatial point-in-polygon against `subdistricts_gdf` (if provided).
    3. Nearest subdistrict anchor in UTM 49N from `anchors_df` (if provided).
    """
    names = known_names or (
        "南山街道",
        "西丽街道",
        "桃源街道",
        "粤海街道",
        "南头街道",
        "沙河街道",
        "蛇口街道",
        "招商街道",
    )

    if text_hint:
        hint = str(text_hint)
        for name in names:
            if name in hint:
                return name

    pt = Point(lng, lat)
    if subdistricts_gdf is not None and not subdistricts_gdf.empty:
        col = "subdistrict_cn" if "subdistrict_cn" in subdistricts_gdf.columns else "name"
        matches = subdistricts_gdf[subdistricts_gdf.geometry.contains(pt)]
        if not matches.empty:
            return str(matches.iloc[0][col])
        # Boundary fallback: nearest polygon in metric CRS
        sub_utm = to_metric_gdf(subdistricts_gdf)
        pt_utm = Point(*wgs84_to_utm49n(lng, lat))
        dists = sub_utm.geometry.distance(pt_utm)
        return str(sub_utm.iloc[int(dists.idxmin())][col])

    if anchors_df is not None and not anchors_df.empty:
        best_name: Optional[str] = None
        best_dist = float("inf")
        for _, row in anchors_df.iterrows():
            d = metric_distance_m(lng, lat, float(row["lng"]), float(row["lat"]))
            if d < best_dist:
                best_dist = d
                best_name = str(row["subdistrict_cn"])
        return best_name

    return None
