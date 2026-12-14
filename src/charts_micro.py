"""Generate Phase 3B micro-location modeling & residual diagnosis charts (03 & 04) at 300 DPI."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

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
    GOLD_ACCENT,
    GOLD_LIGHT,
    GOLD_VIVID,
    NAVY_PRIMARY,
    SLATE_BG,
    TEXT_DARK,
    TEXT_MUTED,
    WHITE,
    add_header_and_footer,
    configure_matplotlib_style,
    draw_rounded_box,
)

FEATURE_LABELS_CN = {
    "office_500m": "500m 写字楼",
    "residential_500m": "500m 住宅",
    "metro_500m": "500m 地铁口",
    "nearest_metro_m": "最近地铁距",
    "competitor_500m": "500m 竞品",
    "luckin_500m": "500m 同品牌",
    "is_amap_fallback": "高德回退哑变量",
}

TOP3_DIAGNOSIS_NOTES = {
    "B0FFKAGW5C": (
        "超级科技园核心动线口",
        "科兴科学园聚集数万高粘性IT白领，北门为主通勤入口；\n"
        "500m内虽有8家瑞幸仍供不应求，体现超级单园区\n"
        "高楼宇含金量与开业时长累积，静态POI计数难以充分刻画。",
    ),
    "B0I2SSOZL3": (
        "高端综合体工作日+周末双峰",
        "宝能太古城为蛇口成熟标杆商业综合体（评分4.4全样本领先），\n"
        "距地铁166m且周边瑞幸仅1家；综合体强目的性客流\n"
        "带来显著超额评论转化，弥补周边办公POI较少的表象。",
    ),
    "B0FFK04ZDP": (
        "高新园核心地铁68m强曝光",
        "紧贴高新园地铁站（68m，13个地铁口）与67栋写字楼，\n"
        "兼具综合体一层高可见度与通勤快取效率；即使500m\n"
        "存在6家竞品仍跑出3.5×预测表现，验证头部点位护城河。",
    ),
}


def _short_store_name(full_name: str) -> str:
    s = full_name.replace("luckin coffee ", "").replace("瑞幸咖啡", "")
    s = s.strip("()（） ")
    return s if len(s) <= 13 else s[:12] + "…"


def plot_03_micro_correlation_ols(data: Dict[str, Any], out_path: Path) -> Path:
    """Figure 03: 500m correlation matrix + univariate bars + ols_30_log1p fit + 30 vs 23 sensitivity."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(16.5, 10.4), dpi=300, facecolor=WHITE)

    add_header_and_footer(
        fig,
        title="小位置 500m 微区位相关性分析、OLS 拟合与样本口径敏感性检验",
        subtitle="基于 30 家分层抽样瑞幸门店（23 家大众点评 + 7 家高德回退），检验 500m 特征共线性、log1p 主模型拟合及口径稳健性",
        badge_text="主模型: ols_30_log1p\n$R^2$=0.217 · JB p=0.465",
        footer_text="数据来源：30 家手工合规采样门店（严禁爬虫）+ 高德 500m 缓冲区 POI 统计（EPSG:32649）。注：因评论数右偏（偏度=2.61），主模型采用 log1p(评论数) 目标变换。",
    )

    df = data["store_features_df"].copy()
    micro = data["summary"]["micro"]
    feat_cols: List[str] = micro["feature_columns"]

    # Panel A (Top-Left): 7x7 Correlation Matrix Heatmap
    ax_hm = fig.add_axes([0.078, 0.518, 0.375, 0.335])
    hm_cols = feat_cols + ["log1p_reviews"]
    hm_labels = [FEATURE_LABELS_CN[c] for c in feat_cols] + ["log1p(评论数)"]
    corr_mat = df[hm_cols].corr(method="pearson").values

    im = ax_hm.imshow(corr_mat, cmap="RdBu_r", vmin=-1.0, vmax=1.0, aspect="auto")
    ax_hm.set_xticks(np.arange(len(hm_cols)))
    ax_hm.set_yticks(np.arange(len(hm_cols)))
    ax_hm.set_xticklabels(hm_labels, fontsize=7.8, rotation=28, ha="right", color=TEXT_DARK)
    ax_hm.set_yticklabels(hm_labels, fontsize=8.0, color=TEXT_DARK)
    ax_hm.set_title("A. 500m 特征与 log1p(评论数) 相关性热力矩阵 (Pearson r)", fontsize=10.2, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=9)

    for i in range(len(hm_cols)):
        for j in range(len(hm_cols)):
            val = corr_mat[i, j]
            txt_c = WHITE if abs(val) >= 0.52 else TEXT_DARK
            fw = "bold" if (i == len(hm_cols) - 1 or j == len(hm_cols) - 1) else "normal"
            ax_hm.text(j, i, f"{val:+.2f}", ha="center", va="center", fontsize=7.4, color=txt_c, fontweight=fw)

    # Highlight target row & column
    rect_r = plt.Rectangle((-0.5, len(hm_cols) - 1.5), len(hm_cols), 1, fill=False, edgecolor=GOLD_VIVID, linewidth=2.0, zorder=5)
    ax_hm.add_patch(rect_r)
    cbar = fig.colorbar(im, ax=ax_hm, fraction=0.042, pad=0.025)
    cbar.ax.tick_params(labelsize=7.5)

    # Panel B (Bottom-Left): Univariate Pearson r vs Spearman rho bar chart
    ax_corr = fig.add_axes([0.095, 0.088, 0.365, 0.315])
    corrs = micro["correlations"]
    ordered_feats = sorted(feat_cols, key=lambda c: corrs[c]["pearson_log1p_r"])
    y_pos = np.arange(len(ordered_feats))
    r_vals = [corrs[c]["pearson_log1p_r"] for c in ordered_feats]
    rho_vals = [corrs[c]["spearman_rho"] for c in ordered_feats]

    h = 0.35
    ax_corr.barh(y_pos + h / 2, r_vals, height=h, color=NAVY_PRIMARY, alpha=0.90, label="Pearson r (对 log1p 评论数)")
    ax_corr.barh(y_pos - h / 2, rho_vals, height=h, color=GOLD_VIVID, alpha=0.90, label="Spearman ρ (秩相关)")
    ax_corr.axvline(0, color=TEXT_DARK, linewidth=0.9)

    for idx, (rv, sv) in enumerate(zip(r_vals, rho_vals)):
        ax_corr.text(rv + (0.012 if rv >= 0 else -0.012), idx + h / 2, f"{rv:+.2f}", va="center", ha="left" if rv >= 0 else "right", fontsize=7.5, color=NAVY_PRIMARY, fontweight="bold")
        ax_corr.text(sv + (0.012 if sv >= 0 else -0.012), idx - h / 2, f"{sv:+.2f}", va="center", ha="left" if sv >= 0 else "right", fontsize=7.5, color=AMBER_DARK, fontweight="bold")

    ax_corr.set_yticks(y_pos)
    ax_corr.set_yticklabels([FEATURE_LABELS_CN[c] for c in ordered_feats], fontsize=8.4, color=TEXT_DARK, fontweight="bold")
    ax_corr.set_xlim(-0.42, 0.36)
    ax_corr.set_xlabel("相关系数（n = 30，均未达 p<0.05 显著阈值）", fontsize=8.2, color=TEXT_MUTED)
    ax_corr.set_title("B. 单变量相关性方向对比（地铁距离负向、同品牌集聚正向）", fontsize=10.2, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=8)
    ax_corr.grid(axis="x", linestyle=":", alpha=0.55, color=BORDER_LIGHT)
    ax_corr.set_axisbelow(True)
    ax_corr.spines["top"].set_visible(False)
    ax_corr.spines["right"].set_visible(False)
    ax_corr.legend(loc="lower right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.5)

    # Panel C (Top-Right): ols_30_log1p Predicted vs Actual Scatter (log1p scale)
    ax_sc = fig.add_axes([0.535, 0.518, 0.440, 0.335])
    y_actual = df["log1p_reviews"].values
    y_pred = np.log1p(df["predicted_reviews"].values)
    resid_log = y_actual - y_pred
    sigma = float(np.std(resid_log, ddof=7))

    lim_min, lim_max = 1.4, 6.7
    grid_x = np.linspace(lim_min, lim_max, 100)
    ax_sc.fill_between(grid_x, grid_x - sigma, grid_x + sigma, color=BLUE_LIGHT_BG, alpha=0.72, label=f"±1σ 残差带 (±{sigma:.2f})")
    ax_sc.plot(grid_x, grid_x, linestyle="--", color=NAVY_PRIMARY, linewidth=1.25, label="45° 理想拟合线 (实测 = 预测)")

    dp_mask = df["data_source"] == "dianping"
    fb_mask = ~dp_mask
    ax_sc.scatter(y_pred[dp_mask], y_actual[dp_mask], s=62, c=NAVY_PRIMARY, marker="o", edgecolors=WHITE, linewidths=0.7, alpha=0.92, zorder=5, label="大众点评样本 (n=23)")
    ax_sc.scatter(y_pred[fb_mask], y_actual[fb_mask], s=76, c=GOLD_VIVID, marker="^", edgecolors=AMBER_DARK, linewidths=0.8, alpha=0.95, zorder=6, label="高德回退样本 (n=7)")

    # Annotate Top 3 positive residual stores + key low point
    annot_cfg = {
        "B0FFKAGW5C": ("科兴科学园北门店 (517)", (-16, -2)),
        "B0I2SSOZL3": ("宝能太古城店 (299)", (-12, 10)),
        "B0FFK04ZDP": ("科技园文化广场店 (275)", (8, 8)),
    }
    for sid, (label_txt, offset) in annot_cfg.items():
        row = df[df["store_id"] == sid].iloc[0]
        px, py = float(np.log1p(row["predicted_reviews"])), float(row["log1p_reviews"])
        ax_sc.annotate(
            label_txt,
            xy=(px, py),
            xytext=offset,
            textcoords="offset points",
            ha="right" if offset[0] < 0 else "left",
            va="center",
            fontsize=7.6,
            fontweight="bold",
            color=AMBER_DARK,
            bbox=dict(boxstyle="round,pad=0.18", facecolor=GOLD_LIGHT, edgecolor=GOLD_ACCENT, lw=0.7),
            arrowprops=dict(arrowstyle="-|>", color=AMBER_DARK, lw=0.8),
            zorder=8,
        )

    m_pri = micro["models"]["ols_30_log1p"]
    stats_txt = (
        f"ols_30_log1p (n=30)\n"
        f"$R^2$ = {m_pri['r_squared']:.3f} | Adj-$R^2$ = {m_pri['adj_r_squared']:.3f}\n"
        f"F = {m_pri['f_statistic']:.2f} (p={m_pri['f_pvalue']:.2f})\n"
        f"JB p = {m_pri['resid_jarque_bera_p']:.3f} | MAE = {m_pri['mae_reviews']:.1f}条"
    )
    ax_sc.text(
        0.975, 0.055, stats_txt, transform=ax_sc.transAxes,
        ha="right", va="bottom", fontsize=7.6, color=TEXT_DARK,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=WHITE, edgecolor=NAVY_PRIMARY, lw=0.9, alpha=0.95),
        zorder=9,
    )

    ax_sc.set_xlim(2.4, 5.2)
    ax_sc.set_ylim(1.4, 6.75)
    ax_sc.set_xlabel("模型预测 log1p(评论数)  [参考: 3.0≈19条, 4.0≈54条, 4.7≈109条]", fontsize=8.2, color=TEXT_MUTED)
    ax_sc.set_ylabel("实测 log1p(评论数)", fontsize=8.4, color=TEXT_MUTED)
    ax_sc.set_title("C. 主模型 ols_30_log1p 预测 vs 实测散点图（按数据来源分色）", fontsize=10.2, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=9)
    ax_sc.grid(True, linestyle=":", alpha=0.5, color=BORDER_LIGHT)
    ax_sc.spines["top"].set_visible(False)
    ax_sc.spines["right"].set_visible(False)
    ax_sc.legend(loc="upper left", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.4)

    # Panel D (Bottom-Right): 30 vs 23 vs 30+Dummy Sensitivity Comparison (t-statistics)
    ax_sens = fig.add_axes([0.555, 0.088, 0.420, 0.315])
    sens_feats = feat_cols + ["is_amap_fallback"]
    y_idx = np.arange(len(sens_feats))
    model_specs = [
        ("ols_30_log1p", "全样本 n=30 (主模型)", NAVY_PRIMARY, "o", 0.22),
        ("ols_23_dianping_log1p", "纯点评 n=23 (剔除回退)", "#0D9488", "s", 0.0),
        ("ols_30_dummy_log1p", "全样本 n=30 + 回退哑变量", GOLD_VIVID, "^", -0.22),
    ]

    ax_sens.axvline(0, color=TEXT_DARK, linewidth=0.9)
    ax_sens.axvline(-1.96, color="#DC2626", linestyle="--", linewidth=0.85, alpha=0.7)
    ax_sens.axvline(1.96, color="#DC2626", linestyle="--", linewidth=0.85, alpha=0.7)
    ax_sens.axvspan(-1.96, 1.96, color=SLATE_BG, alpha=0.75, zorder=0)

    for m_key, m_lbl, color, marker, dy in model_specs:
        coefs = micro["models"][m_key]["coefficients"]
        xs, ys = [], []
        for i, f in enumerate(sens_feats):
            if f in coefs:
                xs.append(coefs[f]["t_stat"])
                ys.append(i + dy)
        ax_sens.scatter(xs, ys, s=55, c=color, marker=marker, edgecolors=WHITE, linewidths=0.6, zorder=5, label=m_lbl)
        for xv, yv in zip(xs, ys):
            ax_sens.plot([0, xv], [yv, yv], color=color, linewidth=1.3, alpha=0.65, zorder=3)

    # Callout on is_amap_fallback significance
    t_fb = micro["models"]["ols_30_dummy_log1p"]["coefficients"]["is_amap_fallback"]["t_stat"]
    ax_sens.annotate(
        f"显著负向 t={t_fb:.2f}\n(p=0.029, 口径偏低)",
        xy=(t_fb, 6 - 0.22),
        xytext=(-1.62, 5.10),
        fontsize=7.3, fontweight="bold", color="#B91C1C",
        bbox=dict(boxstyle="round,pad=0.20", facecolor="#FEF2F2", edgecolor="#FCA5A5", lw=0.7),
        arrowprops=dict(arrowstyle="-|>", color="#B91C1C", lw=0.8),
        zorder=8,
    )

    ax_sens.set_yticks(y_idx)
    ax_sens.set_yticklabels([FEATURE_LABELS_CN[f] for f in sens_feats], fontsize=8.3, color=TEXT_DARK, fontweight="bold")
    ax_sens.set_xlim(-2.95, 2.55)
    ax_sens.set_xlabel("OLS 回归 t-统计量（红色虚线为 ±1.96, α=0.05 显著边界）", fontsize=8.1, color=TEXT_MUTED)
    ax_sens.set_title("D. 30 家 vs 23 家敏感性对比（微区位方向一致，高德回退口径偏低）", fontsize=10.2, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=8)
    ax_sens.grid(axis="x", linestyle=":", alpha=0.5, color=BORDER_LIGHT)
    ax_sens.spines["top"].set_visible(False)
    ax_sens.spines["right"].set_visible(False)
    ax_sens.legend(loc="lower right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


def plot_04_residual_top3_diagnosis(data: Dict[str, Any], out_path: Path) -> Path:
    """Figure 04: 30-store residual ranking + Top 3 actual vs predicted + micro-location diagnosis cards."""
    configure_matplotlib_style()
    fig = plt.figure(figsize=(16.5, 10.4), dpi=300, facecolor=WHITE)

    add_header_and_footer(
        fig,
        title="30 家抽样门店 OLS 残差复盘与 Top 3 超预期门店微区位诊断",
        subtitle="识别模型偏差最大的 Top 3 标杆门店，通过 500m 微区位特征与实地业态场景解剖“静态 POI 未捕捉的隐性红利”",
        badge_text="残差 Top 3 均为正偏差\n最高超额 +411 条评论",
        footer_text="数据来源：ols_30_log1p 残差计算（残差 = 实测评论数 - 模型预测评论数）；标 * 门店为高德 App 回退采集口径（n=7）。",
    )

    df = data["store_features_df"].copy()
    top3 = data["residual_top3_df"].copy()
    top3_ids = set(top3["store_id"].tolist())

    # Panel A (Left, full height): Sorted horizontal residual bars for all 30 stores
    ax_res = fig.add_axes([0.138, 0.072, 0.345, 0.780])
    df_sorted = df.sort_values("residual_reviews", ascending=True).reset_index(drop=True)
    y_pos = np.arange(len(df_sorted))

    colors = []
    for _, r in df_sorted.iterrows():
        if r["store_id"] in top3_ids:
            colors.append(GOLD_VIVID)
        elif r["residual_reviews"] >= 0:
            colors.append(BLUE_MID)
        elif r["data_source"] == "amap_fallback":
            colors.append("#94A3B8")
        else:
            colors.append("#CBD5E1")

    ax_res.barh(y_pos, df_sorted["residual_reviews"].values, height=0.68, color=colors, edgecolor=WHITE, linewidth=0.4, zorder=3)
    ax_res.axvline(0, color=TEXT_DARK, linewidth=1.0, zorder=4)

    y_labels = []
    for _, r in df_sorted.iterrows():
        nm = _short_store_name(r["store_name"])
        if r["data_source"] == "amap_fallback":
            nm = f"* {nm}"
        y_labels.append(nm)

    ax_res.set_yticks(y_pos)
    ax_res.set_yticklabels(y_labels, fontsize=7.6, color=TEXT_DARK)
    # Bold Top 3 labels
    for tick_lbl, (_, r) in zip(ax_res.get_yticklabels(), df_sorted.iterrows()):
        if r["store_id"] in top3_ids:
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color(AMBER_DARK)

    for idx, r in df_sorted.iterrows():
        rv = float(r["residual_reviews"])
        ha = "left" if rv >= 0 else "right"
        dx = 6.0 if rv >= 0 else -6.0
        fw = "bold" if r["store_id"] in top3_ids else "normal"
        col = AMBER_DARK if r["store_id"] in top3_ids else TEXT_MUTED
        ax_res.text(rv + dx, idx, f"{rv:+.0f}", va="center", ha=ha, fontsize=7.1, fontweight=fw, color=col)

    ax_res.set_xlim(-125, 485)
    ax_res.set_xlabel("残差 = 实测评论数 - OLS 预测评论数（条）", fontsize=8.3, color=TEXT_MUTED)
    ax_res.set_title("A. 30 家样本门店残差全景排序（* 为高德回退样本）", fontsize=10.3, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=10)
    ax_res.grid(axis="x", linestyle=":", alpha=0.5, color=BORDER_LIGHT)
    ax_res.set_axisbelow(True)
    ax_res.spines["top"].set_visible(False)
    ax_res.spines["right"].set_visible(False)

    leg_handles = [
        Patch(facecolor=GOLD_VIVID, label="残差 Top 3 超预期标杆"),
        Patch(facecolor=BLUE_MID, label="其他正残差门店"),
        Patch(facecolor="#CBD5E1", label="点评负残差门店"),
        Patch(facecolor="#94A3B8", label="高德回退负残差 (*)"),
    ]
    ax_res.legend(handles=leg_handles, loc="lower right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.4)

    # Panel B (Top-Right): Top 3 Actual vs Predicted Grouped Bar Comparison
    ax_top = fig.add_axes([0.548, 0.540, 0.428, 0.312])
    x = np.arange(len(top3))
    w = 0.33
    actuals = top3["dianping_review_count"].values
    preds = top3["predicted_reviews"].values
    names_short = [_short_store_name(n) for n in top3["store_name"]]

    b1 = ax_top.bar(x - w / 2, actuals, width=w, color=NAVY_PRIMARY, edgecolor=WHITE, label="实测评论数（大众点评）", zorder=3)
    b2 = ax_top.bar(x + w / 2, preds, width=w, color="#93C5FD", edgecolor=WHITE, label="OLS 预测评论数（ols_30_log1p）", zorder=3)

    for i, (act, prd, res) in enumerate(zip(actuals, preds, top3["residual_reviews"].values)):
        mult = act / max(prd, 1e-6)
        ax_top.text(i - w / 2, act + 12, f"{int(act)}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY_PRIMARY)
        ax_top.text(i + w / 2, prd + 12, f"{prd:.1f}", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=BLUE_SECONDARY)
        ax_top.text(
            i, max(act, prd) + 56,
            f"残差 +{res:.1f}  ({mult:.1f}×预测)",
            ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=AMBER_DARK,
            bbox=dict(boxstyle="round,pad=0.22", facecolor=GOLD_LIGHT, edgecolor=GOLD_ACCENT, lw=0.8),
        )

    ax_top.set_xticks(x)
    ax_top.set_xticklabels([f"Top {i+1}\n{nm}" for i, nm in enumerate(names_short)], fontsize=8.8, fontweight="bold", color=TEXT_DARK)
    ax_top.set_ylim(0, 645)
    ax_top.set_ylabel("评论数（条）", fontsize=8.4, color=TEXT_MUTED)
    ax_top.set_title("B. 残差 Top 3 门店：实测评论数 vs OLS 预测对比", fontsize=10.3, fontweight="bold", color=NAVY_PRIMARY, loc="left", pad=10)
    ax_top.grid(axis="y", linestyle=":", alpha=0.55, color=BORDER_LIGHT)
    ax_top.set_axisbelow(True)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.legend(loc="upper right", frameon=True, facecolor=WHITE, edgecolor=BORDER_LIGHT, fontsize=7.8)

    # Panel C (Bottom-Right): Top 3 Micro-location Feature & Scene Diagnosis Cards
    ax_diag = fig.add_axes([0.520, 0.056, 0.460, 0.435])
    ax_diag.set_xlim(0, 1)
    ax_diag.set_ylim(0, 1)
    ax_diag.axis("off")

    med_off = df["office_500m"].median()
    med_res = df["residential_500m"].median()
    med_met = df["nearest_metro_m"].median()
    ax_diag.text(
        0.0, 0.968,
        f"C. Top 3 门店微区位特征与业务归因剖析（对比 30 店中位数：办公 {med_off:.0f} / 住宅 {med_res:.0f} / 距地铁 {med_met:.0f}m）",
        fontsize=9.3, fontweight="bold", color=NAVY_PRIMARY, va="center",
    )

    card_h = 0.285
    card_gap = 0.032
    for idx, (_, r) in enumerate(top3.iterrows()):
        cy = 0.922 - (idx + 1) * card_h - idx * card_gap
        draw_rounded_box(ax_diag, 0.0, cy, 1.0, card_h, facecolor=WHITE, edgecolor=BORDER_LIGHT, linewidth=1.0, radius=0.018, zorder=2)
        draw_rounded_box(ax_diag, 0.0, cy, 0.014, card_h, facecolor=GOLD_VIVID if idx == 0 else NAVY_PRIMARY, edgecolor="none", radius=0.005, zorder=3)

        sid = r["store_id"]
        tag_title, desc = TOP3_DIAGNOSIS_NOTES[sid]
        short_nm = _short_store_name(r["store_name"])

        ax_diag.text(
            0.035, cy + card_h * 0.81,
            f"Top {idx+1} · {short_nm}（{r['subdistrict_cn']} · {r['prelim_grade']}级 · {r['store_scene_note']}）",
            fontsize=8.9, fontweight="bold", color=TEXT_DARK, va="center", zorder=4,
        )
        draw_rounded_box(ax_diag, 0.725, cy + card_h * 0.69, 0.255, card_h * 0.23, facecolor=BLUE_LIGHT_BG, edgecolor="none", radius=0.01, zorder=3)
        ax_diag.text(0.852, cy + card_h * 0.805, tag_title, fontsize=7.5, fontweight="bold", color=NAVY_PRIMARY, ha="center", va="center", zorder=4)

        feat_line = (
            f"评分 {r['dianping_rating']:.1f}  |  500m办公 {int(r['office_500m'])}  |  住宅 {int(r['residential_500m'])}  |  "
            f"地铁口 {int(r['metro_500m'])} (最近{int(round(r['nearest_metro_m']))}m)  |  竞品 {int(r['competitor_500m'])}  |  同品牌 {int(r['luckin_500m'])}"
        )
        ax_diag.text(0.035, cy + card_h * 0.56, feat_line, fontsize=7.6, fontweight="bold", color=AMBER_DARK, va="center", zorder=4)
        ax_diag.text(0.035, cy + card_h * 0.24, desc, fontsize=7.6, color=TEXT_MUTED, va="center", ha="left", linespacing=1.35, zorder=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path
