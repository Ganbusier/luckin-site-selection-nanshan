"""Generate Deliverable 0: 16:9 Consulting-Grade Research Framework Diagram (Simplified Chinese)."""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT_DIR / "outputs" / "figures" / "00_research_framework.png"

# Luckin Blue & Consulting Palette
NAVY_PRIMARY = "#0022AB"
BLUE_SECONDARY = "#1D39C4"
BLUE_LIGHT_BG = "#EEF2FF"
SLATE_BG = "#F8FAFC"
GOLD_ACCENT = "#C89B3C"
GOLD_LIGHT = "#FEF9EE"
TEXT_DARK = "#1E293B"
TEXT_MUTED = "#475569"
BORDER_LIGHT = "#CBD5E1"
WHITE = "#FFFFFF"


def detect_chinese_font() -> str:
    """Detect an installed macOS/system Chinese font to prevent missing-glyph boxes."""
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
    # Fallback: search by substring
    for f in font_manager.fontManager.ttflist:
        if any(k in f.name for k in ("PingFang", "Hiragino", "Heiti", "CJK", "SC")):
            return f.name
    return "sans-serif"


def draw_rounded_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    facecolor: str,
    edgecolor: str = "none",
    linewidth: float = 1.0,
    radius: float = 1.2,
    zorder: int = 2,
) -> FancyBboxPatch:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


def build_diagram(out_path: Path = OUT_PATH) -> Path:
    font_name = detect_chinese_font()
    plt.rcParams["font.sans-serif"] = [font_name]
    plt.rcParams["axes.unicode_minus"] = False

    fig = plt.figure(figsize=(16, 9), dpi=300, facecolor=WHITE)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Background subtle canvas
    draw_rounded_box(ax, 0, 0, 100, 100, facecolor=SLATE_BG, edgecolor="none", radius=0, zorder=0)

    # Top Header Banner
    draw_rounded_box(ax, 2.5, 83.5, 95, 13.5, facecolor=NAVY_PRIMARY, edgecolor="none", radius=1.5, zorder=1)
    # Subtle gold accent bar on header left
    draw_rounded_box(ax, 2.5, 83.5, 0.8, 13.5, facecolor=GOLD_ACCENT, edgecolor="none", radius=0.4, zorder=2)

    ax.text(
        5.2,
        92.2,
        "瑞幸咖啡选址开发模型研究框架（深圳 · 南山区）",
        fontsize=21,
        fontweight="bold",
        color=WHITE,
        va="center",
        ha="left",
        zorder=3,
    )
    ax.text(
        5.2,
        87.0,
        "全链路对齐咖啡连锁选址开发岗位核心职责：商圈扫描 → 合规数据 → 双层级空间建模 → SQL/Python/Excel 闭环 → 复盘与新址落地",
        fontsize=10.8,
        color="#DCE6FF",
        va="center",
        ha="left",
        zorder=3,
    )
    # Top-right badge
    draw_rounded_box(ax, 82.0, 88.0, 13.5, 5.2, facecolor=BLUE_SECONDARY, edgecolor=GOLD_ACCENT, linewidth=1.1, radius=0.8, zorder=2)
    ax.text(
        88.75,
        90.6,
        "CRS: WGS-84 & UTM 49N\n8 街道 · 1km 网格体系",
        fontsize=8.6,
        color=WHITE,
        va="center",
        ha="center",
        linespacing=1.35,
        zorder=3,
    )

    # 5 Columns Definition
    stages: List[dict] = [
        {
            "num": "01",
            "title": "定范围与对标",
            "tag": "城市与竞对基准",
            "accent": NAVY_PRIMARY,
            "blocks": [
                ("空间范围", "深圳市南山区 8 大街道\n1km × 1km 标准化网格\n（EPSG:32649 精确投影）"),
                ("竞对矩阵", "瑞幸咖啡 vs\n星巴克 / Manner / 库迪\n差异化点位与价格带对标"),
                ("核心问题", "识别高潜力渗透缺口区\n量化单店微区位驱动因子"),
            ],
        },
        {
            "num": "02",
            "title": "合规多源数据",
            "tag": "零爬虫 · 可追溯",
            "accent": BLUE_SECONDARY,
            "blocks": [
                ("高德 Web API", "分片矩形搜索（防截断）\n咖啡门店 + 写字楼 / 住宅 /\n地铁出入口环境 POI"),
                ("官方七普人口", "南山区第七次人口普查\n8 街道常住人口（179.58 万）\n按住宅 POI 占比空间分配"),
                ("手工样本采集", "大众点评 25–30 家瑞幸\n分层抽样手工录入（零爬虫）\n评论数 Proxy + 评分 + 场景"),
            ],
        },
        {
            "num": "03",
            "title": "双层级空间建模",
            "tag": "Macro + Micro",
            "accent": NAVY_PRIMARY,
            "blocks": [
                ("大位置 · 网格分级", "1km 网格 4 指标加权评分\n人口 / 办公 / 地铁 / 竞对\n→ S / A / B / C 级与渗透缺口"),
                ("小位置 · 微区位归因", "门店 500m 缓冲区 5 特征\n写字楼/住宅/地铁口/竞品/评分\n→ 相关性 + 简单 OLS 回归"),
                ("模型可解释性", "输出标准回归系数与残差\n定位高表现与低表现异常点"),
            ],
        },
        {
            "num": "04",
            "title": "工具栈闭环落地",
            "tag": "SQL → Py → Excel",
            "accent": BLUE_SECONDARY,
            "blocks": [
                ("SQLite 统一数仓", "7 张规范化业务表与索引\n5 套可复用业务分析 SQL\n支撑区域渗透与偏差查询"),
                ("Python 空间引擎", "GCJ-02 → WGS-84 纠偏\nGeoPandas 空间连接与制图\n自动化可复现流水线"),
                ("5-Sheet 动态 Excel", "原生公式联动（非静态死数）\n支持权重实时调参重算分级\n内置新址预估交互模拟器"),
            ],
        },
        {
            "num": "05",
            "title": "复盘建议与迭代",
            "tag": "业务落地与风控",
            "accent": GOLD_ACCENT,
            "blocks": [
                ("Top 3 偏差复盘", "锁定 OLS 残差最大 3 家门店\n结合实地场景与点评口碑\n诊断模型未捕捉的微区位因子"),
                ("3–5 个推荐新址", "聚焦 S/A 级蓝海空白网格\n给出点位坐标、预估分级\n与周边竞争避让策略"),
                ("局限与迭代流程", "显式标注点评评论数 Proxy\n局限；预留真实杯量接入接口\n形成月度滚动校准闭环"),
            ],
        },
    ]

    col_w = 17.4
    gap = 2.0
    start_x = 2.5
    card_y = 14.5
    card_h = 65.5

    for idx, st in enumerate(stages):
        cx = start_x + idx * (col_w + gap)
        # Card shadow
        draw_rounded_box(ax, cx + 0.25, card_y - 0.35, col_w, card_h, facecolor="#E2E8F0", edgecolor="none", radius=1.2, zorder=1)
        # Main card
        draw_rounded_box(ax, cx, card_y, col_w, card_h, facecolor=WHITE, edgecolor=BORDER_LIGHT, linewidth=1.0, radius=1.2, zorder=2)

        # Card header strip
        header_h = 10.2
        draw_rounded_box(
            ax,
            cx,
            card_y + card_h - header_h,
            col_w,
            header_h,
            facecolor=BLUE_LIGHT_BG if st["accent"] != GOLD_ACCENT else GOLD_LIGHT,
            edgecolor="none",
            radius=1.2,
            zorder=3,
        )
        # Square off bottom of header strip visually with a thin band
        ax.plot(
            [cx + 0.3, cx + col_w - 0.3],
            [card_y + card_h - header_h, card_y + card_h - header_h],
            color=st["accent"],
            linewidth=1.8,
            zorder=4,
        )

        # Step badge
        draw_rounded_box(ax, cx + 1.0, card_y + card_h - 4.2, 3.2, 2.9, facecolor=st["accent"], edgecolor="none", radius=0.5, zorder=4)
        ax.text(cx + 2.6, card_y + card_h - 2.75, st["num"], fontsize=9.5, fontweight="bold", color=WHITE, ha="center", va="center", zorder=5)

        ax.text(cx + 4.8, card_y + card_h - 2.8, st["title"], fontsize=11.8, fontweight="bold", color=TEXT_DARK, ha="left", va="center", zorder=5)
        ax.text(cx + 1.0, card_y + card_h - 7.3, st["tag"], fontsize=8.8, fontweight="bold", color=st["accent"], ha="left", va="center", zorder=5)

        # Sub-blocks inside each column
        block_top = card_y + card_h - header_h - 2.0
        block_h = 16.0
        block_gap = 1.8
        for b_idx, (b_title, b_body) in enumerate(st["blocks"]):
            by = block_top - (b_idx + 1) * block_h - b_idx * block_gap
            draw_rounded_box(ax, cx + 0.9, by, col_w - 1.8, block_h, facecolor=SLATE_BG, edgecolor="#E2E8F0", linewidth=0.8, radius=0.8, zorder=3)
            # Left mini accent bar
            draw_rounded_box(ax, cx + 0.9, by + 2.0, 0.35, block_h - 4.0, facecolor=st["accent"], edgecolor="none", radius=0.15, zorder=4)

            ax.text(cx + 1.8, by + block_h - 2.6, b_title, fontsize=9.6, fontweight="bold", color=NAVY_PRIMARY, ha="left", va="center", zorder=4)
            ax.text(cx + 1.8, by + block_h - 4.8, b_body, fontsize=8.3, color=TEXT_MUTED, ha="left", va="top", linespacing=1.42, zorder=4)

        # Connector arrow to next stage
        if idx < len(stages) - 1:
            arrow_x1 = cx + col_w + 0.25
            arrow_x2 = cx + col_w + gap - 0.25
            arrow_y = card_y + card_h / 2.0
            arr = FancyArrowPatch(
                (arrow_x1, arrow_y),
                (arrow_x2, arrow_y),
                arrowstyle="-|>,head_length=6,head_width=4",
                color=NAVY_PRIMARY,
                linewidth=1.8,
                zorder=5,
            )
            ax.add_patch(arr)

    # Bottom Deliverables Footer Bar
    draw_rounded_box(ax, 2.5, 3.0, 95, 8.8, facecolor=WHITE, edgecolor=NAVY_PRIMARY, linewidth=1.2, radius=1.2, zorder=2)
    draw_rounded_box(ax, 2.5, 3.0, 14.5, 8.8, facecolor=NAVY_PRIMARY, edgecolor="none", radius=1.2, zorder=3)
    ax.text(9.75, 7.4, "四大最终交付物\nDeliverables", fontsize=10.2, fontweight="bold", color=WHITE, ha="center", va="center", linespacing=1.35, zorder=4)

    deliverables: List[Tuple[str, str]] = [
        ("1. 顾问风研究报告", "12–15 页 PDF（含南山空间热力图与选址建议）"),
        ("2. 动态 Excel 模型表", "5-Sheet 原生公式联动 + 新址预估模拟器"),
        ("3. 双语仓库 + SQLite", "中英双语 GitHub 仓库 + 7 表数仓 + 5 套业务 SQL"),
        ("4. 面试 3 分钟口述稿", "紧扣 JD 职责的 STAR 结构化业务陈述"),
    ]
    d_start = 18.8
    d_w = 19.2
    for d_idx, (d_title, d_desc) in enumerate(deliverables):
        dx = d_start + d_idx * d_w
        if d_idx > 0:
            ax.plot([dx - 0.8, dx - 0.8], [4.4, 10.4], color="#E2E8F0", linewidth=1.0, zorder=3)
        ax.text(dx, 8.8, d_title, fontsize=9.6, fontweight="bold", color=NAVY_PRIMARY, ha="left", va="center", zorder=4)
        ax.text(dx, 5.7, d_desc, fontsize=8.0, color=TEXT_MUTED, ha="left", va="center", zorder=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return out_path


if __name__ == "__main__":
    path = build_diagram()
    print(f"Generated framework diagram -> {path}")
