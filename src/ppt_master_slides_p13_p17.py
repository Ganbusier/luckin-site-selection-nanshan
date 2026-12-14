"""Slides P13-P17 SVG builders for the 17-page Luckin Nanshan PPTX deck."""

from __future__ import annotations

from typing import Any, Dict, List

from ppt_master_svg_helpers import (
    BLUE2, BLUE_BG, BLUE_MID, BORDER, DARK, GOLD, GOLD_BG, GOLD_VIVID, GREEN,
    MUTED, NAVY, ORANGE, RED, TEXT, WHITE, esc, multiline_text, native_bar_chart,
    native_table, page_chrome, render_presets_batch, svg_doc,
)


def _card(x: int, y: int, w: int, h: int, fill: str = WHITE, stroke: str = BORDER, rx: int = 8) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


def render_p13(d: Dict[str, Any]) -> str:
    top3 = d["summary"]["micro"]["top3_residual_stores"]
    short = lambda nm: nm.replace("瑞幸咖啡", "").strip("()")
    img_card = (
        _card(48, 114, 618, 548)
        + '<image href="../images/chart03_ols_fit_clean.png" x="57" y="126" width="600" height="490" preserveAspectRatio="xMidYMid meet"/>'
        f'<text x="357" y="646" font-size="11" fill="{MUTED}" text-anchor="middle">图：ols_30_log1p 实测值 vs 预测值散点分布与正残差 Top 3 超预期标杆门店</text>'
    )
    cats = [short(s["store_name"]).replace("科学园北门店", "北门店").replace("科技园文化广场店", "文化广场店") for s in top3]
    chart = native_bar_chart(
        "p13-top3-chart", 682, 114, 550, 294, cats,
        [
            {"name": "实测评论数", "values": [s["dianping_review_count"] for s in top3], "color": NAVY},
            {"name": "OLS 预测值", "values": [round(s["predicted_reviews"], 1) for s in top3], "color": GOLD},
        ],
        title="正残差 Top 3 门店：实测评论热度 vs 模型预测值", chart_type="column", grouping="clustered",
        vmin=0, vmax=600, major_unit=150, num_fmt="0", show_labels=True,
    )
    rows = [[short(s["store_name"]), f"{s['subdistrict_cn']}·{s['prelim_grade']}级", str(s["dianping_review_count"]), f"{s['predicted_reviews']:.2f}", f"+{s['residual_reviews']:.2f}", f"{s['dianping_review_count']/s['predicted_reviews']:.2f}×"] for s in top3]
    tbl = native_table("p13-top3-table", 682, 424, 550, 238, ["标杆门店", "片区/分级", "实测", "预测", "正残差", "超预期倍率"], rows, [0.30, 0.18, 0.11, 0.13, 0.15, 0.13], ["l", "ctr", "r", "r", "r", "r"], 11.5, 11.5, highlight_rows={0: GOLD_BG})
    return svg_doc("\n".join([page_chrome(13, "12 · 残差诊断专题图", "预测值 vs 实测值分布与正残差 Top 3 超预期门店识别", "以残差分析（Error Analysis）反向挖掘 500m 静态 POI 未捕捉的商业势能"), img_card, chart, tbl]))


def render_p14(d: Dict[str, Any]) -> str:
    top3 = d["summary"]["micro"]["top3_residual_stores"]
    cols_meta = [
        (NAVY, "因子一 · 超级园区工位体量 + 老店口碑", "科兴科学园北门店", "南头街道 · S 级 · 园区底商", ["500m 环境：34 写字楼 / 8 家瑞幸 / 2 竞品", "表象盲区：单一超级园区仅计为少量写字楼 POI，", "严重低估数万名高黏性 IT 白领日均高频刚需。", "叠加效应：早期标杆老店长期累积点评长尾效应，", "实测 517 条达预测值 105.81 的 4.89 倍。"]),
        (GOLD_VIVID, "因子二 · 标杆综合体双峰目的性客流", "宝能太古城店", "蛇口街道 · A 级 · 商业综合体", ["500m 环境：仅 7 写字楼 / 地铁 166m / 1 瑞幸", "表象盲区：静态写字楼数量少使模型给出低预测", "（50.52 条），未能反映大型 Mall 强聚客力。", "叠加效应：工作日白领 + 周末家庭亲子双峰客流，", "且 4.4 分为全样本最高，实测 299 条（5.92×）。"]),
        (GREEN, "因子三 · 地铁枢纽首排高曝光与快取效率", "科技园文化广场店", "南头街道 · S 级 · 枢纽综合体", ["500m 环境：67 写字楼 / 13 地铁口 / 68m 距地铁", "表象盲区：面临 6 竞品与 4 同品牌激烈分流，", "静态计数无法表达铺位位于高新园主通道首排。", "叠加效应：极短步行接驳与高可见度门头带来极", "高快取转化率，实测 275 条（预测 79.12，3.48×）。"]),
    ]
    triptych = []
    for i, (st, (ac, tag, nm, sub, lines)) in enumerate(zip(top3, cols_meta)):
        x = 48 + i * 402
        triptych.append(
            _card(x, 114, 380, 412)
            + f'<rect x="{x}" y="114" width="380" height="58" rx="8" fill="{ac}"/><rect x="{x}" y="162" width="380" height="10" fill="{ac}"/>'
            f'<text x="{x+18}" y="140" font-size="14.5" font-weight="bold" fill="{WHITE}">#{i+1} {esc(nm)}</text>'
            f'<text x="{x+18}" y="160" font-size="11" fill="#E2E8F0">{esc(sub)}</text>'
            f'<text x="{x+362}" y="150" font-size="15" font-weight="bold" fill="#FEF3C7" text-anchor="end">+{st["residual_reviews"]:.2f}</text>'
            f'<rect x="{x+16}" y="186" width="348" height="44" rx="6" fill="{BLUE_BG}"/>'
            f'<text x="{x+190}" y="213" font-size="12.5" font-weight="bold" fill="{NAVY}" text-anchor="middle">实测 {st["dianping_review_count"]} 条  vs  预测 {st["predicted_reviews"]:.2f} 条</text>'
            f'<text x="{x+18}" y="256" font-size="12.5" font-weight="bold" fill="{ac}">{esc(tag)}</text>'
            + multiline_text(x + 18, 286, lines, 12, TEXT, dy_ratio=2.0)
        )
    fb = (
        _card(48, 544, 1184, 118, "#0F172A", "#1E293B") + f'<rect x="48" y="544" width="6" height="118" rx="3" fill="{GOLD}"/>'
        f'<text x="72" y="574" font-size="14" font-weight="bold" fill="#FDE68A">偏差归因反哺下一阶段特征工程（4 项高价值增量特征入模闭环）</text>'
        + multiline_text(72, 602, [
            "① 门店开业时长（月）与爬坡曲线：剥离老店累计评论长尾偏倚；     ② 写字楼/园区建筑面积与工位人口：替代纯 POI 个数刻画真实需求体量；",
            "③ 商业综合体体量与客流等级哑变量：捕捉周末双峰目的性消费；       ④ 地铁出入口首排动线可见度与 500m 真实步行等时圈：剔除物理隔断。",
        ], 12, "#E2E8F0", dy_ratio=1.85)
    )
    return svg_doc("\n".join([page_chrome(14, "13 · 偏差归因复盘", "从 Top 3 正残差提炼三大未被 500m 静态 POI 捕捉的微观因子", "将统计学残差转化为一线选址踏勘经验与特征迭代方向"), "\n".join(triptych), fb]))


def render_p15(d: Dict[str, Any]) -> str:
    ex, sim, db = d["excel"], d["simulator_demo"], d["db"]
    flow = [
        ("SQLite 单一事实源", f"{db['table_count']} 张规范表 · 5 套 SQL", NAVY),
        ("Python 空间建模引擎", "EPSG:32649 评分 + OLS", BLUE2),
        ("5-Sheet 动态 Excel", f"{ex['total_formulas']:,} 条原生公式零报错", GREEN),
        ("Folium 地图 + PPTX", "交互钻取 + 决策汇报", GOLD),
    ]
    specs: List[Dict[str, Any]] = []
    for i, (_, _, col) in enumerate(flow):
        fx = 48 + i * 308
        specs.append({"preset": "roundRect", "id": f"p15-fl-{i}", "frame": [fx, 114, 260, 68], "fill": col})
        if i < 3:
            specs.append({"preset": "rightArrow", "id": f"p15-ar-{i}", "frame": [fx + 266, 135, 36, 26], "fill": GOLD})
    preset_svg = "\n".join(render_presets_batch(specs))
    fl_txt = "\n".join(
        f'<text x="{178 + i*308}" y="142" font-size="13.5" font-weight="bold" fill="{WHITE}" text-anchor="middle">{esc(t1)}</text>'
        f'<text x="{178 + i*308}" y="164" font-size="11.5" fill="#E2E8F0" text-anchor="middle">{esc(t2)}</text>'
        for i, (t1, t2, _) in enumerate(flow)
    )
    descs = ["参数控制面板：修改 4 维权重与 S/A/B/C 阈值并校验和=1", "240 格实时评级：SUMPRODUCT + PERCENTRANK.INC 联动刷新", "8 街道动态汇总：SUMIFS/COUNTIFS 聚合渗透率与蓝海格数", "30 家样本回归：动态复现 log1p 预测与正残差 Top 3 复盘", "新址销量模拟器：填 500m POI 实时预测热度 + 外推边界告警"]
    srows = [[s["name"], f"{s['formulas']:,}", descs[i]] for i, s in enumerate(ex["sheets"])]
    srows.append(["全工作簿合计（0 公式报错）", f"{ex['total_formulas']:,}", "脱离 Python 离线独立运算，直接赋能一线拓展经理"])
    tbl = native_table("p15-excel-table", 48, 202, 740, 458, ["Excel 工作表", "原生公式数", "业务功能与公式联动机制"], srows, [0.30, 0.14, 0.56], ["l", "r", "l"], 11.5, 12, highlight_rows={5: BLUE_BG})
    demo = (
        _card(806, 202, 426, 458, "#0F172A", "#1E293B") + f'<rect x="806" y="202" width="426" height="5" rx="2" fill="{GOLD}"/>'
        f'<text x="828" y="236" font-size="15" font-weight="bold" fill="#FDE68A">Sheet 5 新址销量预估模拟器实战</text>'
        f'<text x="828" y="262" font-size="12" fill="#CBD5E1">演示点位：蓝海 #3 {sim["grid_id"]}（{sim["subdistrict_cn"]} · 前海枢纽）</text>'
        + _card(828, 282, 382, 134, "#1E293B", "#334155")
        + multiline_text(844, 310, [
            f'写字楼 POI = {sim["office_poi_count"]} 栋       住宅 POI = {sim["residential_poi_count"]} 个',
            f'地铁出入口 = {sim["metro_count"]} 个       最近地铁 = {sim["nearest_metro_m"]} m',
            f'500m 竞品 = {sim["competitor_count"]} 家        同品牌瑞幸 = 0 家',
            "联动引擎：引用 Sheet 1 ols_30_log1p 精确系数",
        ], 12, "#E2E8F0", dy_ratio=2.2)
        + _card(828, 434, 382, 124, WHITE, BORDER)
        + f'<text x="846" y="462" font-size="11.5" fill="{MUTED}">实时原生公式输出 expm1({sim["log_pred"]})</text>'
        f'<text x="846" y="508" font-size="34" font-weight="bold" fill="{NAVY}">{sim["pred_reviews"]:.2f}</text>'
        f'<text x="980" y="504" font-size="13" font-weight="bold" fill="{DARK}">条预测评论热度</text>'
        f'<text x="846" y="540" font-size="11" fill="{GREEN}">≈ 样本中位数（{d["samples"]["review_median"]:.0f} 条）的 2.81 倍 · 强推荐踏勘</text>'
        + multiline_text(828, 586, [
            "• 内置样本 Min–Max 外推边界告警条，防止极端值失真。",
            "• 配合 Folium 交互地图（nanshan_luckin_site_selection_map.html）",
            "  实现街道边界、240 格分层与 413 门店一键钻取。",
        ], 11.5, "#CBD5E1", dy_ratio=1.75)
    )
    return svg_doc("\n".join([page_chrome(15, "14 · 数字化工具闭环", "SQLite + 5-Sheet 动态 Excel 模拟器 + Folium 交互地图赋能拓展团队", "数据产品化交付：零代码调参、离线重算与前线踏勘即席评估"), preset_svg, fl_txt, tbl, demo]))


def render_p16(d: Dict[str, Any]) -> str:
    pairs = [
        (48, 118, RED, "风险 01 · 评论数 Proxy 口径与店龄偏倚", ["• 局限：大众点评评论数为累计曝光代理指标，不直接等同于", "  门店日均杯量或营收；老店长尾累积会放大正残差。", "• 缓解：定位为横向相对排序工具；入职 M1 立即对接内部 POS", "  日均杯量、客单价与开业月数，剥离店龄生命周期影响。"]),
        (652, 118, GOLD_VIVID, "风险 02 · n=30 小样本自由度与外推边界", ["• 局限：30 家手工样本仅支撑 6 维基础特征（5:1），高阶交叉项", "  或树模型极易过拟合，且向极端高密区外推存在不确定性。", "• 缓解：坚持白盒 log1p OLS 与透明系数披露；在 Excel Sheet 5", "  内置样本 Min–Max 范围校验条，超出训练域即触发人工复核。"]),
        (48, 398, BLUE2, "风险 03 · 跨平台量级差与高德分片上限", ["• 局限：7 家高德回退样本基数偏低（β=-1.1778, p=0.0288）；", "  Tile 38 写字楼（225/287）与 Tile 31 咖啡（50/53）触及返数上限。", "• 缓解：敏感性模型显式剥离平台口径差；生产迭代对 Tile 38/", "  50/51 等核心商务区二次加密为 500m 子瓦片彻底消除截断。"]),
        (652, 398, GREEN, "风险 04 · 工程合规红线与商业约束缺口", ["• 红线：严守零爬虫铁律（30 样本 100% 人工录入）、.env 密钥", "  永不入库、生产目录零合成数据、pytest 严格沙箱隔离。", "• 边界披露：公开 DataV 区界/Voronoi 街道划分在边缘存在微差，", "  且模型尚未接入物业租金、工程水电条件与 15 分钟外卖等时圈。"]),
    ]
    cards = "\n".join(
        _card(x, y, 580, 260) + f'<rect x="{x}" y="{y}" width="580" height="44" rx="8" fill="{col}"/><rect x="{x}" y="{y+36}" width="580" height="8" fill="{col}"/>'
        f'<text x="{x+18}" y="{y+28}" font-size="14" font-weight="bold" fill="{WHITE}">{esc(t)}</text>'
        + multiline_text(x + 20, y + 76, lns, 12.2, TEXT, dy_ratio=2.15)
        for x, y, col, t, lns in pairs
    )
    return svg_doc(page_chrome(16, "15 · 数据边界与风控", "Proxy 口径局限、小样本自由度约束与工程合规红线", "秉持审慎科学原则，显式披露方法局限、风险对策与合规底线") + "\n" + cards)


def render_p17(d: Dict[str, Any]) -> str:
    phases = [
        ("M1 · 第 1 个月", "真实 POS 数据回灌", NAVY, [
            "因变量升级：用内部日均杯量、客单价、",
            "新老客占比与外卖结构替换评论 Proxy。",
            "消除口径差：彻底去除 amap_fallback",
            "混合偏差，引入开业月数与爬坡曲线。",
            "交付目标：南山全量 193 店稳态基线库。",
        ]),
        ("M2 · 第 2 个月", "500m 加密与财务耦合", GOLD, [
            "二次加密采集：Tile 38/50/51 等超密",
            "商务区拆分为 500m 子瓦片消除截断。",
            "高阶特征融合：接入甲级写字楼体量、",
            "15 分钟骑行等时圈、租金坪效与可见度。",
            "交付目标：多模型时序交叉验证重训。",
        ]),
        ("M3 · 第 3 个月起", "全城月度 SOP 与后验飞轮", GREEN, [
            "月度滚动更新：自动拉取新开业竞品 →",
            "刷新全城 1km 蓝海 → 拓展持模拟器踏勘。",
            "投委会量化支撑：输出杯量区间与 ROI",
            "回本周期测算，防跨格 500m 蚕食。",
            "90 天后验复盘：对比实测残差反哺算法。",
        ]),
    ]
    specs: List[Dict[str, Any]] = []
    for i, (_, _, col, _) in enumerate(phases):
        px = 48 + i * 404
        specs.append({"preset": "roundRect", "id": f"p17-ph-{i}", "frame": [px, 118, 376, 60], "fill": col})
        if i < 2:
            specs.append({"preset": "rightArrow", "id": f"p17-ar-{i}", "frame": [px + 380, 136, 20, 24], "fill": GOLD})
    preset_svg = "\n".join(render_presets_batch(specs))
    # Draw cards BEFORE preset_svg so header text sits on top of preset headers
    card_bgs = "".join(_card(48 + i*404, 184, 376, 332) for i in range(3))
    pills = ["里程碑 · 193 店 POS 实测基线库", "里程碑 · 500m 加密 + 租金/外卖模型", "里程碑 · 全城月度滚动 SOP 飞轮"]
    card_txts = "\n".join(
        f'<text x="{236 + i*404}" y="143" font-size="14" font-weight="bold" fill="{WHITE}" text-anchor="middle">{esc(m)}</text>'
        f'<text x="{236 + i*404}" y="165" font-size="12" fill="#FEF3C7" text-anchor="middle">{esc(sub)}</text>'
        + multiline_text(68 + i*404, 224, lns, 12.2, TEXT, dy_ratio=2.45)
        + f'<rect x="{68 + i*404}" y="454" width="336" height="40" rx="6" fill="{BLUE_BG}"/><text x="{236 + i*404}" y="479" font-size="12" font-weight="bold" fill="{col}" text-anchor="middle">{esc(pills[i])}</text>'
        for i, (m, sub, col, lns) in enumerate(phases)
    )
    closing = (
        _card(48, 536, 1184, 126, "#061238", "#1E3A8A") + f'<rect x="48" y="536" width="1184" height="5" rx="2" fill="{GOLD}"/>'
        f'<text x="74" y="576" font-size="16" font-weight="bold" fill="#FDE68A">结语：从「静态单次报告」演进为「可复用、可调参、可迭代的商业选址系统」</text>'
        + multiline_text(74, 606, [
            "本项目以 100% 零爬虫合规数据交付 SQLite 数仓、2,870 条公式动态 Excel 模拟器、Folium 交互地图与 17 页原生可编辑汇报，",
            "可直接复用至一线城市核心商圈加密与空白市场补盲决策，持续驱动单店产出与网络效率提升。",
        ], 12.5, "#E2E8F0", dy_ratio=1.65)
        + f'<text x="1206" y="592" font-size="15" font-weight="bold" fill="{WHITE}" text-anchor="end">{esc(d["meta"]["author"])}</text>'
        f'<text x="1206" y="618" font-size="12" fill="#CBD5E1" text-anchor="end">{esc(d["meta"]["report_date"])} · 感谢审阅</text>'
    )
    return svg_doc("\n".join([page_chrome(17, "16 · 滚动迭代路线图", "从单区静态选址走向全城月度滚动更新与实测 POS 闭环", "90 天演进蓝图：真实杯量回灌 → 空间/财务耦合 → 区域选址 SOP 飞轮"), card_bgs, preset_svg, card_txts, closing]))


def render_p13_p17(d: Dict[str, Any]) -> Dict[str, str]:
    return {f"slide_{i:02d}.svg": fn(d) for i, fn in enumerate([render_p13, render_p14, render_p15, render_p16, render_p17], 13)}
