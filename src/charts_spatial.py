"""Generate Phase 3B static spatial thematic maps (01 & 02) at 300 DPI."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from viz_common import (
    AMBER_DARK,
    BLUE_LIGHT_BG,
    BLUE_MID,
    BLUE_SECONDARY,
    BORDER_LIGHT,
    BRAND_COLORS,
    BRAND_LABELS_CN,
    GOLD_ACCENT,
    GOLD_LIGHT,
    GOLD_VIVID,
    GRADE_EDGE_COLORS,
    GRADE_FILL_COLORS,
    MAINLAND_UTM_XLIM,
    MAINLAND_UTM_YLIM,
    NAVY_PRIMARY,
    SLATE_BG,
    TEXT_DARK,
    TEXT_MUTED,
    WHITE,
    add_header_and_footer,
    add_metric_scalebar,
    add_north_arrow,
    configure_matplotlib_style,
    draw_rounded_box,
)

# Clean subdistrict label positions in UTM 49N (carefully placed on mainland)
SUBDISTRICT_LABEL_UTM: Dict[str, Tuple[float, float]] = {
    "桃源街道": (806600, 2504200),
    "西丽街道": (800200, 2502700),
    "沙河街道": (807400, 2495800),
    "南头街道": (800300, 2497200),
    "粤海街道": (803400, 2492300),
    "南山街道": (796500, 2494000),
    "招商街道": (796900, 2488600),
    "蛇口街道": (802100, 2488300),
}

# Core Nanshan commercial hub callouts: (label, target_utm, text_utm, ha)
CORE_HUB_CALLOUTS: List[Tuple[str, Tuple[float, float], Tuple[float, float], str]] = [
    ("留仙洞/大学城", (802300, 2500400), (811400, 2502500), "right"),
    ("科技园/高新园", (802400, 2495600), (811400, 2498900), "right"),
    ("前海中心", (798000, 2494300), (793100, 2496800), "left"),
    ("后海/海岸城", (802000, 2492400), (811400, 2492000), "right"),
    ("海上世界/蛇口", (799900, 2487800), (811400, 2487500), "right"),
]

TOP5_POSITIONING = {
    "NS_G149": "高密居住+办公复合缺口（4.91万人）",
    "NS_G163": "近6万人口纯空白蓝海（0竞品）",
    "NS_G147": "前海辐射高办公+地铁枢纽空白",
    "NS_G101": "华侨城/侨香高写字楼密集区",
    "NS_G103": "南头地铁204m成熟社区补点",
}


def _style_map_axis(ax: plt.Axes) -> None:
    ax.set_xlim(*MAINLAND_UTM_XLIM)
    ax.set_ylim(*MAINLAND_UTM_YLIM)
    ax.set_aspect("equal", anchor="W")
    ax.set_facecolor("#F1F5F9")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(BORDER_LIGHT)
        sp.set_linewidth(1.1)


def plot_01_grid_competition(data: Dict[str, Any], out_path: Path) -> Path:
    """Figure 01: 1km S/A/B/C grid choropleth + 4-brand coffee competition overlay."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(16.5, 10.2), dpi=300, facecolor=WHITE)

    add_header_and_footer(
        fig,
        title="南山区 1km 网格综合分级与现磨咖啡竞品空间格局",
        subtitle="基于 240 个 1km×1km 网格综合潜力评分（S/A/B/C）叠加瑞幸（193）与星巴克/Manner/库迪（220）全量门店分布",
        badge_text="投影: UTM 49N (EPSG:32649)\n网格 240 格 · 门店 413 家",
        footer_text="数据来源：高德开放平台 Web API（2026-12 采集，已纠偏至 WGS-84 并投影至 UTM 49N）、南山区第七次人口普查（179.58 万人）。注：外海离岛 16 个 C 级无店网格（含内伶仃岛）未在主视图展开。",
    )

    ax_map = fig.add_axes([0.022, 0.052, 0.545, 0.832])
    _style_map_axis(ax_map)

    grids_utm = data["grids_utm"]
    subs_utm = data["subdistricts_utm"]
    stores_utm = data["stores_utm"]

    # 1. Plot 1km grids by grade
    for grade in ["C", "B", "A", "S"]:
        sub_g = grids_utm[grids_utm["grade"] == grade]
        sub_g.plot(
            ax=ax_map,
            facecolor=GRADE_FILL_COLORS[grade],
            edgecolor=GRADE_EDGE_COLORS[grade],
            linewidth=0.55 if grade in ("B", "C") else 0.85,
            alpha=0.88 if grade in ("S", "A") else 0.82,
            zorder=2,
        )

    # 2. Subdistrict boundaries
    subs_utm.boundary.plot(ax=ax_map, color="#334155", linewidth=1.25, linestyle="--", alpha=0.85, zorder=5)

    # 3. Store markers (competitors first, Luckin on top)
    brand_styles = [
        ("Starbucks", "^", 38, 7),
        ("Manner", "s", 32, 8),
        ("Cotti", "D", 32, 9),
        ("Luckin", "o", 40, 10),
    ]
    for brand, marker, size, z in brand_styles:
        sub_s = stores_utm[stores_utm["brand"] == brand]
        ax_map.scatter(
            sub_s.geometry.x,
            sub_s.geometry.y,
            s=size,
            c=BRAND_COLORS[brand],
            marker=marker,
            edgecolors=WHITE,
            linewidths=0.55,
            alpha=0.92,
            zorder=z,
        )

    # 4. Subdistrict subtle labels
    for sname, (lx, ly) in SUBDISTRICT_LABEL_UTM.items():
        ax_map.text(
            lx, ly, sname,
            fontsize=8.6, fontweight="bold", color="#334155",
            ha="center", va="center", zorder=13,
            bbox=dict(boxstyle="round,pad=0.20", facecolor=WHITE, edgecolor="none", alpha=0.72),
        )

    # 5. Core business hub callouts placed cleanly into border margins
    for label, target, txt_pos, ha in CORE_HUB_CALLOUTS:
        ax_map.annotate(
            label,
            xy=target,
            xytext=txt_pos,
            ha=ha,
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color=NAVY_PRIMARY,
            bbox=dict(boxstyle="round,pad=0.25", facecolor=BLUE_LIGHT_BG, edgecolor=NAVY_PRIMARY, lw=0.8),
            arrowprops=dict(arrowstyle="-|>", color=NAVY_PRIMARY, lw=0.9, shrinkA=2, shrinkB=4),
            zorder=15,
        )

    # 6. Cartographic elements: North arrow, Scale bar, Legend (upper-left open margin)
    add_north_arrow(ax_map, x_frac=0.935, y_frac=0.905)
    add_metric_scalebar(ax_map, x_utm=806400, y_utm=2484700, total_m=4000, segments=2)

    legend_handles = [
        Patch(facecolor=GRADE_FILL_COLORS["S"], edgecolor=GRADE_EDGE_COLORS["S"], label="S 级核心高潜 (25格)"),
        Patch(facecolor=GRADE_FILL_COLORS["A"], edgecolor=GRADE_EDGE_COLORS["A"], label="A 级重点潜力 (48格)"),
        Patch(facecolor=GRADE_FILL_COLORS["B"], edgecolor=GRADE_EDGE_COLORS["B"], label="B 级一般培育 (84格)"),
        Patch(facecolor=GRADE_FILL_COLORS["C"], edgecolor=GRADE_EDGE_COLORS["C"], label="C 级低密远郊 (83格)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=BRAND_COLORS["Luckin"], markersize=7.5, label="瑞幸咖啡 (193)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor=BRAND_COLORS["Starbucks"], markersize=7.5, label="星巴克 (111)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=BRAND_COLORS["Manner"], markersize=7.0, label="Manner (64)"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor=BRAND_COLORS["Cotti"], markersize=6.8, label="库迪咖啡 (45)"),
    ]
    leg = ax_map.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.985),
        ncol=1,
        fontsize=7.7,
        frameon=True,
        facecolor=WHITE,
        edgecolor=BORDER_LIGHT,
        framealpha=0.95,
        handletextpad=0.5,
        title="图例 · 网格分级与品牌",
        title_fontsize=8.2,
    )
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color(NAVY_PRIMARY)
    leg.set_zorder(25)

    # Right Sidebar: Top chart = Brand distribution across 8 subdistricts
    ax_bar = fig.add_axes([0.505, 0.495, 0.475, 0.355])
    piv = (
        stores_utm.groupby(["subdistrict_cn", "brand"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=["Luckin", "Starbucks", "Manner", "Cotti"], fill_value=0)
    )
    piv["total"] = piv.sum(axis=1)
    piv = piv.sort_values("total", ascending=True)

    y_pos = np.arange(len(piv))
    left = np.zeros(len(piv))
    for brand in ["Luckin", "Starbucks", "Manner", "Cotti"]:
        vals = piv[brand].values
        ax_bar.barh(
            y_pos, vals, left=left, height=0.62,
            color=BRAND_COLORS[brand], edgecolor=WHITE, linewidth=0.5,
            label=BRAND_LABELS_CN[brand],
        )
        left += vals
    for idx, tot in enumerate(piv["total"].values):
        lk = piv["Luckin"].iloc[idx]
        ax_bar.text(tot + 2.0, idx, f"{tot} (瑞幸{lk})", va="center", ha="left", fontsize=8.0, color=TEXT_DARK, fontweight="bold")

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(piv.index, fontsize=8.8, color=TEXT_DARK, fontweight="bold")
    ax_bar.set_xlim(0, piv["total"].max() * 1.32)
    ax_bar.set_xlabel("门店数量（家）", fontsize=8.5, color=TEXT_MUTED)
    ax_bar.set_title("各街道现磨咖啡品牌分布（共 413 家）", fontsize=10.8, fontweight="bold", color=NAVY_PRIMARY, pad=10, loc="left")
    ax_bar.grid(axis="x", linestyle=":", alpha=0.5, color=BORDER_LIGHT)
    ax_bar.set_axisbelow(True)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.legend(loc="lower right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.8, ncol=2)

    # Right Sidebar: Bottom panel = Grade summary table & key insights
    ax_info = fig.add_axes([0.455, 0.052, 0.527, 0.388])
    ax_info.set_xlim(0, 1)
    ax_info.set_ylim(0, 1)
    ax_info.axis("off")

    draw_rounded_box(ax_info, 0.0, 0.0, 1.0, 1.0, facecolor=WHITE, edgecolor=BORDER_LIGHT, linewidth=1.0, radius=0.02, zorder=1)
    ax_info.text(0.04, 0.93, "网格分级统计汇总（S / A / B / C）", fontsize=10.5, fontweight="bold", color=NAVY_PRIMARY, va="center", zorder=3)

    headers = ["分级", "网格", "人口(万)", "瑞幸", "竞品", "万店密*", "蓝海"]
    col_x = [0.05, 0.16, 0.29, 0.45, 0.58, 0.72, 0.89]
    draw_rounded_box(ax_info, 0.03, 0.79, 0.94, 0.095, facecolor=NAVY_PRIMARY, edgecolor="none", radius=0.012, zorder=2)
    for cx, h in zip(col_x, headers):
        ax_info.text(cx, 0.838, h, fontsize=8.0, fontweight="bold", color=WHITE, ha="left", va="center", zorder=3)

    grade_rows = data["summary"]["macro"]["grade_summary"]
    for i, row in enumerate(grade_rows):
        ry = 0.70 - i * 0.105
        bg = BLUE_LIGHT_BG if i % 2 == 0 else SLATE_BG
        draw_rounded_box(ax_info, 0.03, ry - 0.042, 0.94, 0.092, facecolor=bg, edgecolor="none", radius=0.01, zorder=2)
        vals = [
            f"{row['grade']} 级",
            f"{row['grid_count']}",
            f"{row['total_est_pop'] / 10000:.1f}",
            f"{row['total_luckin_stores']}",
            f"{row['total_competitor_stores']}",
            f"{row['luckin_per_100k_pop']:.1f}",
            f"{row['luckin_gap_grids']}" if row["luckin_gap_grids"] > 0 else "—",
        ]
        for j, (cx, v) in enumerate(zip(col_x, vals)):
            color = AMBER_DARK if (j == 6 and row["luckin_gap_grids"] > 0) else (NAVY_PRIMARY if j == 0 else TEXT_DARK)
            fw = "bold" if j in (0, 6) else "normal"
            ax_info.text(cx, ry + 0.004, v, fontsize=8.2, fontweight=fw, color=color, ha="left", va="center", zorder=3)

    ax_info.text(0.04, 0.305, "*注：万店密 = 每 10 万常住人口瑞幸门店数；蓝海 = S/A 级中瑞幸数为 0 的缺口网格。", fontsize=7.2, color=TEXT_MUTED, va="center", zorder=3)

    # Insight Box (dynamically computed from actual subdistrict totals)
    draw_rounded_box(ax_info, 0.03, 0.04, 0.94, 0.225, facecolor=GOLD_LIGHT, edgecolor=GOLD_ACCENT, linewidth=0.9, radius=0.015, zorder=2)
    ax_info.text(0.055, 0.225, "核心空间发现", fontsize=8.8, fontweight="bold", color=AMBER_DARK, va="center", zorder=3)
    top3_subs = piv.sort_values("total", ascending=False).head(3)
    s1, s2, s3 = top3_subs.index.tolist()
    c1, c2, c3 = [int(v) for v in top3_subs["total"].tolist()]
    top3_share = (c1 + c2 + c3) / float(piv["total"].sum()) * 100.0
    insight_lines = (
        "1. 头部高度集聚：S+A 级仅占 30.4% 网格，却承载 89.6% 瑞幸与 92.7% 竞品。\n"
        f"2. 街道集中显著：{s1[:2]}（{c1}店）、{s2[:2]}（{c2}店）与{s3[:2]}（{c3}店）前三合计占全区 {top3_share:.1f}%。\n"
        "3. 结构性蓝海：S 级已 100% 覆盖，但 A 级仍有 17 个空白网格待优先落子。"
    )
    ax_info.text(0.055, 0.125, insight_lines, fontsize=7.8, color=TEXT_DARK, va="center", ha="left", linespacing=1.42, zorder=3)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_02_blue_ocean_candidates(data: Dict[str, Any], out_path: Path) -> Path:
    """Figure 02: 17 A-grade Blue Ocean gap grids + Top 5 spotlight cards & sub-score bars."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(16.5, 10.2), dpi=300, facecolor=WHITE)

    add_header_and_footer(
        fig,
        title="南山区高潜低渗蓝海网格筛选与 Top 5 推荐落子位点",
        subtitle="锁定 17 个 A 级瑞幸空白网格（luckin_gap_flag=1），按综合潜力得分排序并剖析 Top 5 优先拓展区",
        badge_text="蓝海候选: 17 个 A 级网格\nTop 5 均集中于核心外溢带",
        footer_text="数据来源：南山区 1km 综合选址模型（人口 25% + 办公 30% + 地铁可达 25% + 竞品验证 20%）；现有 193 家瑞幸门店以浅蓝点标注以凸显空白缺口。",
    )

    ax_map = fig.add_axes([0.022, 0.052, 0.525, 0.832])
    _style_map_axis(ax_map)

    grids_utm = data["grids_utm"]
    subs_utm = data["subdistricts_utm"]
    stores_utm = data["stores_utm"]
    bo_df = data["blue_ocean_df"]
    top5_df = bo_df.head(5).copy()
    top5_ids = set(top5_df["grid_id"].tolist())
    bo_other_ids = set(bo_df["grid_id"].tolist()) - top5_ids

    # 1. Muted base grids
    non_bo = grids_utm[~grids_utm["grid_id"].isin(bo_df["grid_id"])]
    for grade, fc in [("C", "#F8FAFC"), ("B", "#F1F5F9"), ("A", "#E0ECFF"), ("S", "#C7DBFF")]:
        g_sub = non_bo[non_bo["grade"] == grade]
        g_sub.plot(ax=ax_map, facecolor=fc, edgecolor="#CBD5E1", linewidth=0.45, alpha=0.88, zorder=2)

    # 2. Other 12 blue ocean grids
    bo_other = grids_utm[grids_utm["grid_id"].isin(bo_other_ids)]
    bo_other.plot(ax=ax_map, facecolor="#FDE68A", edgecolor="#D97706", linewidth=1.25, alpha=0.92, zorder=4)

    # 3. Top 5 blue ocean grids
    bo_top5 = grids_utm[grids_utm["grid_id"].isin(top5_ids)]
    bo_top5.plot(ax=ax_map, facecolor=GOLD_VIVID, edgecolor=NAVY_PRIMARY, linewidth=2.3, alpha=0.95, zorder=6)

    # 4. Subdistrict boundaries
    subs_utm.boundary.plot(ax=ax_map, color="#475569", linewidth=1.15, linestyle="--", alpha=0.75, zorder=5)

    # 5. Existing Luckin stores (faint backdrop to highlight voids)
    lk_stores = stores_utm[stores_utm["brand"] == "Luckin"]
    ax_map.scatter(
        lk_stores.geometry.x, lk_stores.geometry.y,
        s=18, c=NAVY_PRIMARY, alpha=0.32, edgecolors="none", zorder=7,
    )

    # 6. Subdistrict labels (offset slightly where Top 5 sits)
    sub_lbl_pos = dict(SUBDISTRICT_LABEL_UTM)
    sub_lbl_pos["南山街道"] = (795300, 2494300)
    sub_lbl_pos["南头街道"] = (801650, 2497700)
    sub_lbl_pos["沙河街道"] = (807800, 2495000)
    for sname, (lx, ly) in sub_lbl_pos.items():
        ax_map.text(
            lx, ly, sname,
            fontsize=8.2, fontweight="bold", color="#475569", ha="center", va="center", zorder=8,
            bbox=dict(boxstyle="round,pad=0.16", facecolor=WHITE, edgecolor="none", alpha=0.68),
        )

    # 7. Numbered badges + clean non-overlapping callouts for Top 5
    top5_callouts = {
        "NS_G149": ((811300, 2491200), "right"),
        "NS_G163": ((793100, 2489900), "left"),
        "NS_G147": ((793100, 2496400), "left"),
        "NS_G101": ((811300, 2500400), "right"),
        "NS_G103": ((793100, 2499800), "left"),
    }
    grid_geom_map = grids_utm.set_index("grid_id").geometry
    for _, row in top5_df.iterrows():
        gid = row["grid_id"]
        rank = int(row["rank"])
        pt = grid_geom_map.loc[gid].centroid
        ax_map.scatter([pt.x], [pt.y], s=145, c=NAVY_PRIMARY, edgecolors=WHITE, linewidths=1.3, zorder=14)
        ax_map.text(pt.x, pt.y, str(rank), fontsize=8.0, fontweight="bold", color=WHITE, ha="center", va="center", zorder=15)

        txt_xy, ha = top5_callouts[gid]
        ax_map.annotate(
            f"#{rank} {gid} ({row['subdistrict_cn'][:2]})\n得分 {row['total_score']:.3f}",
            xy=(pt.x, pt.y),
            xytext=txt_xy,
            ha=ha,
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color=NAVY_PRIMARY,
            bbox=dict(boxstyle="round,pad=0.28", facecolor=WHITE, edgecolor=NAVY_PRIMARY, lw=1.1),
            arrowprops=dict(arrowstyle="-|>", color=NAVY_PRIMARY, lw=1.1, shrinkA=2, shrinkB=7),
            zorder=16,
        )

    add_north_arrow(ax_map, x_frac=0.935, y_frac=0.905)
    add_metric_scalebar(ax_map, x_utm=806400, y_utm=2484700, total_m=4000, segments=2)

    legend_handles = [
        Patch(facecolor=GOLD_VIVID, edgecolor=NAVY_PRIMARY, linewidth=1.8, label="Top 5 优先推荐蓝海网格"),
        Patch(facecolor="#FDE68A", edgecolor="#D97706", linewidth=1.1, label="其余 12 个 A 级蓝海网格"),
        Patch(facecolor="#C7DBFF", edgecolor="#94A3B8", label="S 级（瑞幸已 100% 覆盖）"),
        Patch(facecolor="#E0ECFF", edgecolor="#94A3B8", label="A 级（瑞幸已覆盖 31 格）"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=NAVY_PRIMARY, alpha=0.45, markersize=6.5, label="现有瑞幸门店（193 家）"),
    ]
    leg = ax_map.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.015, 0.985),
        fontsize=7.6,
        frameon=True,
        facecolor=WHITE,
        edgecolor=BORDER_LIGHT,
        framealpha=0.95,
        title="图例 · 蓝海缺口识别",
        title_fontsize=8.1,
    )
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color(NAVY_PRIMARY)
    leg.set_zorder(25)

    # Right Sidebar Top: Top 5 Recommendation Feature Cards
    ax_cards = fig.add_axes([0.455, 0.352, 0.527, 0.532])
    ax_cards.set_xlim(0, 1)
    ax_cards.set_ylim(0, 1)
    ax_cards.axis("off")

    ax_cards.text(0.0, 0.975, "Top 5 推荐蓝海网格特征摘要卡片", fontsize=11.0, fontweight="bold", color=NAVY_PRIMARY, va="center")
    card_h = 0.168
    card_gap = 0.022
    for idx, (_, r) in enumerate(top5_df.iterrows()):
        cy = 0.935 - (idx + 1) * card_h - idx * card_gap
        draw_rounded_box(ax_cards, 0.0, cy, 1.0, card_h, facecolor=WHITE, edgecolor=BORDER_LIGHT, linewidth=0.95, radius=0.018, zorder=2)
        draw_rounded_box(ax_cards, 0.0, cy, 0.085, card_h, facecolor=NAVY_PRIMARY if idx < 3 else BLUE_SECONDARY, edgecolor="none", radius=0.015, zorder=3)
        ax_cards.text(0.0425, cy + card_h * 0.5, f"#{int(r['rank'])}", fontsize=11.0, fontweight="bold", color=WHITE, ha="center", va="center", zorder=4)

        gid = r["grid_id"]
        ax_cards.text(0.11, cy + card_h * 0.74, f"{gid} · {r['subdistrict_cn']}（A 级空白）", fontsize=9.3, fontweight="bold", color=TEXT_DARK, va="center", zorder=4)
        ax_cards.text(0.97, cy + card_h * 0.74, f"综合得分 {r['total_score']:.4f}", fontsize=8.6, fontweight="bold", color=AMBER_DARK, ha="right", va="center", zorder=4)

        metrics_str = (
            f"人口 {r['est_population']/10000:.2f}万  |  写字楼 {int(r['office_poi_count'])}  |  "
            f"住宅 {int(r['residential_poi_count'])}  |  距地铁 {int(round(r['nearest_metro_m']))}m  |  竞品 {int(r['competitor_count'])}"
        )
        ax_cards.text(0.11, cy + card_h * 0.44, metrics_str, fontsize=7.9, color=TEXT_MUTED, va="center", zorder=4)
        ax_cards.text(0.11, cy + card_h * 0.17, f"定位：{TOP5_POSITIONING.get(gid, '')}", fontsize=8.0, fontweight="bold", color=BLUE_SECONDARY, va="center", zorder=4)

    # Right Sidebar Bottom: Top 5 Sub-score Contribution Breakdown (exact weights: 25/30/25/20)
    ax_sub = fig.add_axes([0.508, 0.072, 0.472, 0.232])
    weights = [("score_pop", 0.25, "人口(25%)", NAVY_PRIMARY), ("score_office", 0.30, "办公(30%)", BLUE_MID), ("score_metro", 0.25, "地铁(25%)", GOLD_VIVID), ("score_comp", 0.20, "竞品验证(20%)", "#10B981")]
    t5_rev = top5_df.iloc[::-1].reset_index(drop=True)
    y_pos = np.arange(len(t5_rev))
    left = np.zeros(len(t5_rev))
    for col, w, lbl, color in weights:
        contrib = t5_rev[col].values * w
        ax_sub.barh(y_pos, contrib, left=left, height=0.58, color=color, edgecolor=WHITE, linewidth=0.5, label=lbl)
        left += contrib
    for i, tot in enumerate(t5_rev["total_score"].values):
        ax_sub.text(tot + 0.008, i, f"{tot:.3f}", va="center", ha="left", fontsize=8.0, fontweight="bold", color=TEXT_DARK)

    ax_sub.set_yticks(y_pos)
    ax_sub.set_yticklabels([f"#{int(r['rank'])} {r['grid_id']}" for _, r in t5_rev.iterrows()], fontsize=8.4, fontweight="bold", color=TEXT_DARK)
    ax_sub.set_xlim(0, 0.47)
    ax_sub.set_xlabel("加权分项得分贡献", fontsize=8.2, color=TEXT_MUTED)
    ax_sub.set_title("Top 5 蓝海网格四维加权得分拆解", fontsize=9.8, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=7)
    ax_sub.grid(axis="x", linestyle=":", alpha=0.5, color=BORDER_LIGHT)
    ax_sub.set_axisbelow(True)
    ax_sub.spines["top"].set_visible(False)
    ax_sub.spines["right"].set_visible(False)
    ax_sub.legend(loc="lower right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.2, ncol=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path
