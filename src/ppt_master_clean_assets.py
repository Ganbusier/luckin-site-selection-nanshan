"""Generate 4 clean, borderless 300-DPI visual assets for the ppt-master 17-slide deck."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy import stats

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "src"))

from charts_micro import FEATURE_LABELS_CN
from charts_spatial import SUBDISTRICT_LABEL_UTM
from viz_common import (
    AMBER_DARK, BLUE_LIGHT_BG, BORDER_LIGHT, BRAND_COLORS,
    GOLD_ACCENT, GOLD_LIGHT, GOLD_VIVID, GRADE_EDGE_COLORS, GRADE_FILL_COLORS,
    NAVY_PRIMARY, TEXT_DARK, TEXT_MUTED, WHITE,
    add_metric_scalebar, add_north_arrow, compute_image_content_ratio,
    configure_matplotlib_style, load_all_viz_data,
)

CLEAN_UTM_XLIM = (790200, 815400)
CLEAN_UTM_YLIM = (2484000, 2508800)

CLEAN_HUB_CALLOUTS: List[Tuple[str, Tuple[float, float], Tuple[float, float], str]] = [
    ("留仙洞/大学城", (802300, 2500400), (814400, 2502400), "right"),
    ("科技园/高新园", (802400, 2495600), (814400, 2498400), "right"),
    ("前海中心", (798000, 2494300), (791000, 2496400), "left"),
    ("后海/海岸城", (802000, 2492400), (814400, 2492100), "right"),
    ("海上世界/蛇口", (799900, 2487800), (814400, 2487600), "right"),
]


def _style_clean_map_ax(ax: plt.Axes) -> None:
    ax.set_xlim(*CLEAN_UTM_XLIM)
    ax.set_ylim(*CLEAN_UTM_YLIM)
    ax.set_aspect("equal", anchor="C")
    ax.set_facecolor("#F1F5F9")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#CBD5E1")
        sp.set_linewidth(0.9)


def build_map01_grid_competition(data: Dict[str, Any], out_path: Path) -> Path:
    """Clean 1km S/A/B/C grid choropleth + 413 coffee stores + 8 subdistricts."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(8.6, 8.2), dpi=300, facecolor=WHITE)
    ax = fig.add_axes([0.012, 0.012, 0.976, 0.976])
    _style_clean_map_ax(ax)

    grids_utm, subs_utm, stores_utm = data["grids_utm"], data["subdistricts_utm"], data["stores_utm"]
    for grade in ["C", "B", "A", "S"]:
        grids_utm[grids_utm["grade"] == grade].plot(
            ax=ax, facecolor=GRADE_FILL_COLORS[grade], edgecolor=GRADE_EDGE_COLORS[grade],
            linewidth=0.55 if grade in ("B", "C") else 0.9,
            alpha=0.90 if grade in ("S", "A") else 0.84, zorder=2,
        )
    subs_utm.boundary.plot(ax=ax, color="#334155", linewidth=1.25, linestyle="--", alpha=0.85, zorder=5)

    for brand, marker, size, z in [("Starbucks", "^", 44, 7), ("Manner", "s", 36, 8), ("Cotti", "D", 36, 9), ("Luckin", "o", 46, 10)]:
        sub_s = stores_utm[stores_utm["brand"] == brand]
        ax.scatter(sub_s.geometry.x, sub_s.geometry.y, s=size, c=BRAND_COLORS[brand],
                   marker=marker, edgecolors=WHITE, linewidths=0.6, alpha=0.93, zorder=z)

    for sname, (lx, ly) in SUBDISTRICT_LABEL_UTM.items():
        ax.text(lx, ly, sname, fontsize=9.2, fontweight="bold", color="#334155", ha="center", va="center",
                zorder=13, bbox=dict(boxstyle="round,pad=0.20", facecolor=WHITE, edgecolor="none", alpha=0.76))

    for label, target, txt_pos, ha in CLEAN_HUB_CALLOUTS:
        ax.annotate(label, xy=target, xytext=txt_pos, ha=ha, va="center", fontsize=8.8, fontweight="bold",
                    color=NAVY_PRIMARY, bbox=dict(boxstyle="round,pad=0.28", facecolor=BLUE_LIGHT_BG, edgecolor=NAVY_PRIMARY, lw=0.9),
                    arrowprops=dict(arrowstyle="-|>", color=NAVY_PRIMARY, lw=1.0, shrinkA=2, shrinkB=4), zorder=15)

    add_north_arrow(ax, x_frac=0.935, y_frac=0.905)
    add_metric_scalebar(ax, x_utm=809400, y_utm=2484700, total_m=4000, segments=2)

    handles = [
        Patch(facecolor=GRADE_FILL_COLORS["S"], edgecolor=GRADE_EDGE_COLORS["S"], label="S 级核心高潜 (25格)"),
        Patch(facecolor=GRADE_FILL_COLORS["A"], edgecolor=GRADE_EDGE_COLORS["A"], label="A 级重点潜力 (48格)"),
        Patch(facecolor=GRADE_FILL_COLORS["B"], edgecolor=GRADE_EDGE_COLORS["B"], label="B 级一般培育 (84格)"),
        Patch(facecolor=GRADE_FILL_COLORS["C"], edgecolor=GRADE_EDGE_COLORS["C"], label="C 级低密远郊 (83格)"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=BRAND_COLORS["Luckin"], markersize=8.0, label="瑞幸咖啡 (193)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor=BRAND_COLORS["Starbucks"], markersize=8.0, label="星巴克 (111)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor=BRAND_COLORS["Manner"], markersize=7.2, label="Manner (64)"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor=BRAND_COLORS["Cotti"], markersize=7.0, label="库迪咖啡 (45)"),
    ]
    leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.015, 0.985), ncol=1, fontsize=8.3,
                    frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, framealpha=0.96,
                    handletextpad=0.5, title="图例 · 网格分级与四品牌", title_fontsize=8.8)
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color(NAVY_PRIMARY)
    leg.set_zorder(25)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def build_map02_blue_ocean(data: Dict[str, Any], out_path: Path) -> Path:
    """Clean 17 A-grade Blue Ocean grids + Top 5 callouts + existing Luckin backdrop."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(8.6, 8.2), dpi=300, facecolor=WHITE)
    ax = fig.add_axes([0.012, 0.012, 0.976, 0.976])
    _style_clean_map_ax(ax)

    grids_utm, subs_utm, stores_utm = data["grids_utm"], data["subdistricts_utm"], data["stores_utm"]
    bo_df = data["blue_ocean_df"]
    top5_df = bo_df.head(5).copy()
    top5_ids = set(top5_df["grid_id"].tolist())
    bo_other_ids = set(bo_df["grid_id"].tolist()) - top5_ids

    non_bo = grids_utm[~grids_utm["grid_id"].isin(bo_df["grid_id"])]
    for grade, fc in [("C", "#F8FAFC"), ("B", "#F1F5F9"), ("A", "#E0ECFF"), ("S", "#C7DBFF")]:
        non_bo[non_bo["grade"] == grade].plot(ax=ax, facecolor=fc, edgecolor="#CBD5E1", linewidth=0.45, alpha=0.88, zorder=2)

    grids_utm[grids_utm["grid_id"].isin(bo_other_ids)].plot(ax=ax, facecolor="#FDE68A", edgecolor="#D97706", linewidth=1.35, alpha=0.94, zorder=4)
    grids_utm[grids_utm["grid_id"].isin(top5_ids)].plot(ax=ax, facecolor=GOLD_VIVID, edgecolor=NAVY_PRIMARY, linewidth=2.4, alpha=0.96, zorder=6)
    subs_utm.boundary.plot(ax=ax, color="#475569", linewidth=1.2, linestyle="--", alpha=0.78, zorder=5)

    lk_stores = stores_utm[stores_utm["brand"] == "Luckin"]
    ax.scatter(lk_stores.geometry.x, lk_stores.geometry.y, s=22, c=NAVY_PRIMARY, alpha=0.34, edgecolors="none", zorder=7)

    sub_lbl_pos = dict(SUBDISTRICT_LABEL_UTM)
    sub_lbl_pos["南山街道"] = (795350, 2493350)
    sub_lbl_pos["南头街道"] = (801800, 2497700)
    sub_lbl_pos["沙河街道"] = (807800, 2495000)
    for sname, (lx, ly) in sub_lbl_pos.items():
        ax.text(lx, ly, sname, fontsize=8.8, fontweight="bold", color="#475569", ha="center", va="center",
                zorder=8, bbox=dict(boxstyle="round,pad=0.18", facecolor=WHITE, edgecolor="none", alpha=0.72))

    top5_callouts = {
        "NS_G149": ((814400, 2491200), "right"),
        "NS_G163": ((791000, 2489800), "left"),
        "NS_G147": ((791000, 2496200), "left"),
        "NS_G101": ((814400, 2500400), "right"),
        "NS_G103": ((791000, 2499800), "left"),
    }
    grid_geom_map = grids_utm.set_index("grid_id").geometry
    for _, row in top5_df.iterrows():
        gid, rank = row["grid_id"], int(row["rank"])
        pt = grid_geom_map.loc[gid].centroid
        ax.scatter([pt.x], [pt.y], s=175, c=NAVY_PRIMARY, edgecolors=WHITE, linewidths=1.4, zorder=14)
        ax.text(pt.x, pt.y, str(rank), fontsize=8.6, fontweight="bold", color=WHITE, ha="center", va="center", zorder=15)
        txt_xy, ha = top5_callouts[gid]
        ax.annotate(f"#{rank} {gid} ({row['subdistrict_cn'][:2]})\n综合分 {row['total_score']:.4f}",
                    xy=(pt.x, pt.y), xytext=txt_xy, ha=ha, va="center", fontsize=8.5, fontweight="bold", color=NAVY_PRIMARY,
                    bbox=dict(boxstyle="round,pad=0.30", facecolor=WHITE, edgecolor=NAVY_PRIMARY, lw=1.15),
                    arrowprops=dict(arrowstyle="-|>", color=NAVY_PRIMARY, lw=1.15, shrinkA=2, shrinkB=7), zorder=16)

    add_north_arrow(ax, x_frac=0.935, y_frac=0.905)
    add_metric_scalebar(ax, x_utm=809400, y_utm=2484700, total_m=4000, segments=2)

    handles = [
        Patch(facecolor=GOLD_VIVID, edgecolor=NAVY_PRIMARY, linewidth=1.8, label="Top 5 优先推荐蓝海网格"),
        Patch(facecolor="#FDE68A", edgecolor="#D97706", linewidth=1.1, label="其余 12 个 A 级蓝海网格"),
        Patch(facecolor="#C7DBFF", edgecolor="#94A3B8", label="S 级（瑞幸 100% 覆盖）"),
        Patch(facecolor="#E0ECFF", edgecolor="#94A3B8", label="A 级（瑞幸已覆盖 31 格）"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=NAVY_PRIMARY, alpha=0.48, markersize=7.0, label="现有瑞幸门店（193 家）"),
    ]
    leg = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.015, 0.985), fontsize=8.2,
                    frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, framealpha=0.96,
                    title="图例 · 17 个 A 级蓝海识别", title_fontsize=8.7)
    leg.get_title().set_fontweight("bold")
    leg.get_title().set_color(NAVY_PRIMARY)
    leg.set_zorder(25)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def build_chart03_corr_heatmap(data: Dict[str, Any], out_path: Path) -> Path:
    """Clean 7x7 Pearson correlation matrix heatmap + colorbar (no poster chrome)."""
    configure_matplotlib_style()
    df = data["store_features_df"].copy()
    feat_cols: List[str] = data["summary"]["micro"]["feature_columns"]
    hm_cols = feat_cols + ["log1p_reviews"]
    hm_labels = [FEATURE_LABELS_CN[c] for c in feat_cols] + ["log1p(评论数)"]
    corr_mat = df[hm_cols].corr(method="pearson").values

    fig = plt.figure(figsize=(7.6, 6.2), dpi=300, facecolor=WHITE)
    ax = fig.add_axes([0.19, 0.21, 0.65, 0.74])
    im = ax.imshow(corr_mat, cmap="RdBu_r", vmin=-1.0, vmax=1.0, aspect="auto")

    ax.set_xticks(np.arange(len(hm_cols)))
    ax.set_yticks(np.arange(len(hm_cols)))
    ax.set_xticklabels(hm_labels, fontsize=9.6, rotation=28, ha="right", color=TEXT_DARK, fontweight="bold")
    ax.set_yticklabels(hm_labels, fontsize=9.8, color=TEXT_DARK, fontweight="bold")

    for i in range(len(hm_cols)):
        for j in range(len(hm_cols)):
            val = corr_mat[i, j]
            txt_c = WHITE if abs(val) >= 0.52 else TEXT_DARK
            fw = "bold" if (i == len(hm_cols) - 1 or j == len(hm_cols) - 1 or abs(val) >= 0.5) else "normal"
            ax.text(j, i, f"{val:+.2f}", ha="center", va="center", fontsize=9.5, color=txt_c, fontweight=fw)

    ax.add_patch(plt.Rectangle((-0.5, len(hm_cols) - 1.5), len(hm_cols), 1, fill=False, edgecolor=GOLD_VIVID, linewidth=2.4, zorder=5))
    cbar = fig.colorbar(im, cax=fig.add_axes([0.86, 0.21, 0.030, 0.74]))
    cbar.ax.tick_params(labelsize=9.0, colors=TEXT_DARK)
    cbar.set_label("Pearson r", fontsize=9.5, color=TEXT_MUTED, fontweight="bold")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def build_chart03_ols_fit(data: Dict[str, Any], out_path: Path) -> Path:
    """Clean ols_30_log1p actual vs predicted scatter + fit line + 95% confidence band."""
    configure_matplotlib_style()
    df = data["store_features_df"].copy()
    m_pri = data["summary"]["micro"]["models"]["ols_30_log1p"]
    y_actual = df["log1p_reviews"].values
    y_pred = np.log1p(df["predicted_reviews"].values)

    n = len(y_actual)
    x_bar = float(np.mean(y_pred))
    s_xx = float(np.sum((y_pred - x_bar) ** 2))
    s_err = float(np.sqrt(np.sum((y_actual - y_pred) ** 2) / (n - 2)))
    t_crit = float(stats.t.ppf(0.975, df=n - 2))

    lim_min, lim_max = 2.35, 5.25
    grid_x = np.linspace(lim_min, lim_max, 120)
    ci_half = t_crit * s_err * np.sqrt(1.0 / n + ((grid_x - x_bar) ** 2) / s_xx)

    fig = plt.figure(figsize=(7.6, 6.2), dpi=300, facecolor=WHITE)
    ax = fig.add_axes([0.125, 0.135, 0.845, 0.825])
    ax.fill_between(grid_x, grid_x - ci_half, grid_x + ci_half, color="#DBEAFE", alpha=0.85, label="95% 均值置信带 (CI)")
    ax.plot(grid_x, grid_x, linestyle="--", color=NAVY_PRIMARY, linewidth=1.6, label="拟合线 / 45° 理想线 (实测 = 预测)")

    dp_mask = df["data_source"] == "dianping"
    ax.scatter(y_pred[dp_mask], y_actual[dp_mask], s=84, c=NAVY_PRIMARY, marker="o", edgecolors=WHITE, linewidths=0.9, alpha=0.94, zorder=5, label="大众点评样本 (n=23)")
    ax.scatter(y_pred[~dp_mask], y_actual[~dp_mask], s=98, c=GOLD_VIVID, marker="^", edgecolors=AMBER_DARK, linewidths=0.9, alpha=0.96, zorder=6, label="高德回退样本 (n=7)")

    for sid, (label_txt, offset) in {
        "B0FFKAGW5C": ("科兴科学园北门店 (517)", (-16, -2)),
        "B0I2SSOZL3": ("宝能太古城店 (299)", (-12, 12)),
        "B0FFK04ZDP": ("科技园文化广场店 (275)", (10, 8)),
    }.items():
        row = df[df["store_id"] == sid].iloc[0]
        ax.annotate(label_txt, xy=(float(np.log1p(row["predicted_reviews"])), float(row["log1p_reviews"])),
                    xytext=offset, textcoords="offset points", ha="right" if offset[0] < 0 else "left", va="center",
                    fontsize=8.8, fontweight="bold", color=AMBER_DARK,
                    bbox=dict(boxstyle="round,pad=0.22", facecolor=GOLD_LIGHT, edgecolor=GOLD_ACCENT, lw=0.85),
                    arrowprops=dict(arrowstyle="-|>", color=AMBER_DARK, lw=0.95), zorder=8)

    stats_txt = (
        f"主模型 ols_30_log1p (n=30)\n"
        f"$R^2$ = {m_pri['r_squared']:.4f} | Adj-$R^2$ = {m_pri['adj_r_squared']:.4f}\n"
        f"JB p = {m_pri['resid_jarque_bera_p']:.4f} | MAE = {m_pri['mae_reviews']:.2f}条"
    )
    ax.text(0.975, 0.045, stats_txt, transform=ax.transAxes, ha="right", va="bottom", fontsize=8.8, color=TEXT_DARK,
            bbox=dict(boxstyle="round,pad=0.38", facecolor=WHITE, edgecolor=NAVY_PRIMARY, lw=1.0, alpha=0.96), zorder=9)

    ax.set_xlim(lim_min, lim_max)
    ax.set_ylim(1.35, 6.75)
    ax.set_xlabel("模型预测 log1p(评论数)  [3.0≈19条 · 4.0≈54条 · 4.7≈109条]", fontsize=9.5, color=TEXT_MUTED, fontweight="bold")
    ax.set_ylabel("实测 log1p(评论数)", fontsize=9.8, color=TEXT_MUTED, fontweight="bold")
    ax.tick_params(labelsize=9.0, colors=TEXT_DARK)
    ax.grid(True, linestyle=":", alpha=0.55, color=BORDER_LIGHT)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=8.6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def generate_all_clean_assets(root_dir: Path = ROOT_DIR) -> Dict[str, Path]:
    """Build all 4 clean 300-DPI assets and return their paths."""
    data = load_all_viz_data(root_dir)
    out_dir = root_dir / "outputs" / "ppt_master" / "assets"
    paths = {
        "map01": build_map01_grid_competition(data, out_dir / "map01_grid_competition_clean.png"),
        "map02": build_map02_blue_ocean(data, out_dir / "map02_blue_ocean_clean.png"),
        "corr": build_chart03_corr_heatmap(data, out_dir / "chart03_corr_heatmap_clean.png"),
        "ols": build_chart03_ols_fit(data, out_dir / "chart03_ols_fit_clean.png"),
    }
    for key, p in paths.items():
        (w, h), ratio = compute_image_content_ratio(p)
        print(f"[CLEAN ASSET] {key}: {p.name} ({w}x{h}, non-white={ratio:.1%})")
    return paths


if __name__ == "__main__":
    generate_all_clean_assets()
