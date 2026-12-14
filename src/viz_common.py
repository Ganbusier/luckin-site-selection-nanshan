"""Shared styling, font detection, data loading, and cartographic helpers for Phase 3B visuals."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, Tuple

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Polygon
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent

# Luckin Blue & Consulting Palette (consistent with 00_research_framework.png)
NAVY_PRIMARY = "#0022AB"
BLUE_SECONDARY = "#1D39C4"
BLUE_MID = "#3B82F6"
BLUE_LIGHT_BG = "#EEF2FF"
SLATE_BG = "#F8FAFC"
GOLD_ACCENT = "#C89B3C"
GOLD_VIVID = "#F59E0B"
GOLD_LIGHT = "#FEF3C7"
AMBER_DARK = "#B45309"
TEXT_DARK = "#1E293B"
TEXT_MUTED = "#475569"
BORDER_LIGHT = "#CBD5E1"
WHITE = "#FFFFFF"

# Brand Palette
BRAND_COLORS = {
    "Luckin": "#0022AB",
    "Starbucks": "#00704A",
    "Manner": "#EA580C",
    "Cotti": "#DC2626",
}
BRAND_LABELS_CN = {
    "Luckin": "瑞幸咖啡",
    "Starbucks": "星巴克",
    "Manner": "Manner",
    "Cotti": "库迪咖啡",
}

# Grade Choropleth Palette (clean & legible beneath store markers)
GRADE_FILL_COLORS = {
    "S": "#93B4F7",
    "A": "#CBDDFD",
    "B": "#E2E8F0",
    "C": "#F8FAFC",
}
GRADE_EDGE_COLORS = {
    "S": "#1D4ED8",
    "A": "#60A5FA",
    "B": "#94A3B8",
    "C": "#CBD5E1",
}

# Mainland Nanshan framing bounds in EPSG:32649 (UTM Zone 49N)
# Excludes distant southwest sea islands (Neilingding / Dachan, all Grade C with 0 stores)
MAINLAND_UTM_XLIM = (792600, 812100)
MAINLAND_UTM_YLIM = (2484100, 2509400)


def detect_chinese_font() -> str:
    """Detect an installed macOS/system Chinese font to avoid missing-glyph boxes."""
    preferred = [
        "PingFang SC",
        "Hiragino Sans GB",
        "STHeiti",
        "Heiti TC",
        "Arial Unicode MS",
        "Noto Sans CJK SC",
        "SimHei",
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for font_name in preferred:
        if font_name in available:
            return font_name
    for f in font_manager.fontManager.ttflist:
        if any(k in f.name for k in ("PingFang", "Hiragino", "Heiti", "CJK", "SC")):
            return f.name
    return "sans-serif"


def configure_matplotlib_style() -> str:
    """Apply consistent consulting matplotlib rcParams with verified Chinese font."""
    font_name = detect_chinese_font()
    plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.facecolor"] = WHITE
    plt.rcParams["axes.facecolor"] = WHITE
    plt.rcParams["axes.edgecolor"] = BORDER_LIGHT
    plt.rcParams["axes.linewidth"] = 0.8
    plt.rcParams["savefig.dpi"] = 300
    return font_name


def draw_rounded_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    facecolor: str,
    edgecolor: str = "none",
    linewidth: float = 1.0,
    radius: float = 0.01,
    zorder: int = 2,
    alpha: float = 1.0,
    transform: Any = None,
) -> FancyBboxPatch:
    kwargs: Dict[str, Any] = dict(
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
        alpha=alpha,
    )
    if transform is not None:
        kwargs["transform"] = transform
    patch = FancyBboxPatch((x, y), w, h, **kwargs)
    ax.add_patch(patch)
    return patch


def add_header_and_footer(
    fig: plt.Figure,
    title: str,
    subtitle: str,
    badge_text: str,
    footer_text: str,
) -> None:
    """Draw a uniform Luckin Navy consulting top banner and bottom source footer."""
    bg_ax = fig.add_axes([0, 0, 1, 1], zorder=-10)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")

    # Subtle page background
    draw_rounded_box(bg_ax, 0, 0, 1, 1, facecolor=SLATE_BG, edgecolor="none", radius=0, zorder=0)

    # Top Navy Banner
    draw_rounded_box(bg_ax, 0.018, 0.902, 0.964, 0.082, facecolor=NAVY_PRIMARY, edgecolor="none", radius=0.010, zorder=1)
    draw_rounded_box(bg_ax, 0.018, 0.902, 0.007, 0.082, facecolor=GOLD_ACCENT, edgecolor="none", radius=0.003, zorder=2)

    bg_ax.text(
        0.036, 0.955, title,
        fontsize=17.5, fontweight="bold", color=WHITE, va="center", ha="left", zorder=3,
    )
    bg_ax.text(
        0.036, 0.920, subtitle,
        fontsize=9.8, color="#DCE6FF", va="center", ha="left", zorder=3,
    )

    # Top-right Badge
    draw_rounded_box(
        bg_ax, 0.818, 0.916, 0.150, 0.054,
        facecolor=BLUE_SECONDARY, edgecolor=GOLD_ACCENT, linewidth=1.0, radius=0.006, zorder=2,
    )
    bg_ax.text(
        0.893, 0.943, badge_text,
        fontsize=8.3, color=WHITE, va="center", ha="center", linespacing=1.32, zorder=3,
    )

    # Footer bar
    bg_ax.text(
        0.020, 0.014, footer_text,
        fontsize=8.0, color=TEXT_MUTED, va="center", ha="left", zorder=3,
    )


def add_north_arrow(ax: plt.Axes, x_frac: float = 0.93, y_frac: float = 0.91) -> None:
    """Draw a clean cartographic north arrow in axes fraction coordinates."""
    tr = ax.transAxes
    cx, cy = x_frac, y_frac
    h = 0.048
    w = 0.016
    left_tri = Polygon(
        [(cx, cy + h), (cx - w, cy - h * 0.35), (cx, cy)],
        closed=True, facecolor=NAVY_PRIMARY, edgecolor=NAVY_PRIMARY, linewidth=0.8,
        transform=tr, zorder=20,
    )
    right_tri = Polygon(
        [(cx, cy + h), (cx + w, cy - h * 0.35), (cx, cy)],
        closed=True, facecolor=WHITE, edgecolor=NAVY_PRIMARY, linewidth=0.8,
        transform=tr, zorder=20,
    )
    ax.add_patch(left_tri)
    ax.add_patch(right_tri)
    ax.text(
        cx, cy + h + 0.016, "N",
        fontsize=10.5, fontweight="bold", color=NAVY_PRIMARY,
        ha="center", va="bottom", transform=tr, zorder=21,
    )


def add_metric_scalebar(
    ax: plt.Axes,
    x_utm: float,
    y_utm: float,
    total_m: float = 4000.0,
    segments: int = 2,
) -> None:
    """Draw an accurate UTM meter scalebar (default 0 - 2 - 4 km)."""
    seg_m = total_m / segments
    bar_h = 340.0
    for i in range(segments):
        fc = NAVY_PRIMARY if i % 2 == 0 else WHITE
        rect = plt.Rectangle(
            (x_utm + i * seg_m, y_utm), seg_m, bar_h,
            facecolor=fc, edgecolor=NAVY_PRIMARY, linewidth=0.9, zorder=20,
        )
        ax.add_patch(rect)
    for i in range(segments + 1):
        km_val = int(round((i * seg_m) / 1000.0))
        lbl = f"{km_val} km" if i == segments else f"{km_val}"
        ax.text(
            x_utm + i * seg_m, y_utm + bar_h + 180.0, lbl,
            fontsize=8.2, fontweight="bold", color=TEXT_DARK,
            ha="center", va="bottom", zorder=21,
        )


def load_all_viz_data(root_dir: Path = ROOT_DIR) -> Dict[str, Any]:
    """Load spatial layers, SQLite stores, and Stage 3 modeling tables (read-only)."""
    raw_dir = root_dir / "data" / "raw"
    proc_dir = root_dir / "data" / "processed"

    boundary_wgs = gpd.read_file(raw_dir / "nanshan_boundary.geojson").to_crs(epsg=4326)
    subdistricts_wgs = gpd.read_file(raw_dir / "nanshan_subdistricts.geojson").to_crs(epsg=4326)
    grids_wgs = gpd.read_file(proc_dir / "nanshan_grids_1km.geojson").to_crs(epsg=4326)

    conn = sqlite3.connect(proc_dir / "luckin_nanshan.db")
    try:
        stores_df = pd.read_sql_query(
            """
            SELECT c.store_id, c.brand, c.name, c.address, c.subdistrict_cn,
                   c.lng, c.lat, c.grid_id, c.is_sample_candidate,
                   d.dianping_review_count, d.dianping_rating,
                   d.store_scene_note, d.data_source,
                   b.predicted_reviews, b.residual_reviews
            FROM coffee_stores c
            LEFT JOIN dianping_samples d ON c.store_id = d.store_id
            LEFT JOIN store_buffer_features b ON c.store_id = b.store_id
            """,
            conn,
        )
    finally:
        conn.close()

    stores_wgs = gpd.GeoDataFrame(
        stores_df,
        geometry=gpd.points_from_xy(stores_df["lng"], stores_df["lat"]),
        crs="EPSG:4326",
    )

    with open(proc_dir / "stage3_summary.json", "r", encoding="utf-8") as f:
        summary = json.load(f)

    store_features_df = pd.read_csv(proc_dir / "stage3_store_features.csv")
    blue_ocean_df = pd.read_csv(proc_dir / "stage3_blue_ocean_candidates.csv")
    residual_top3_df = pd.read_csv(proc_dir / "stage3_residual_top3.csv")

    return {
        "boundary_wgs": boundary_wgs,
        "subdistricts_wgs": subdistricts_wgs,
        "grids_wgs": grids_wgs,
        "stores_wgs": stores_wgs,
        "boundary_utm": boundary_wgs.to_crs(epsg=32649),
        "subdistricts_utm": subdistricts_wgs.to_crs(epsg=32649),
        "grids_utm": grids_wgs.to_crs(epsg=32649),
        "stores_utm": stores_wgs.to_crs(epsg=32649),
        "summary": summary,
        "store_features_df": store_features_df,
        "blue_ocean_df": blue_ocean_df,
        "residual_top3_df": residual_top3_df,
    }


def compute_image_content_ratio(image_path: Path, white_threshold: int = 248) -> Tuple[Tuple[int, int], float]:
    """Return ((width, height), non_white_ratio) to verify charts are not blank or broken."""
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        arr = np.asarray(rgb)
        non_white = np.any(arr < white_threshold, axis=2)
        ratio = float(non_white.mean())
        return rgb.size, ratio
