"""Slides P01-P06 SVG builders for the 17-page Luckin Nanshan PPTX deck."""

from __future__ import annotations

from typing import Any, Dict, List

from ppt_master_svg_helpers import (
    BLUE2, BLUE_BG, BLUE_MID, BORDER, DARK, GOLD, GOLD_BG, GOLD_VIVID, GREEN,
    MUTED, NAVY, RED, TEXT, WHITE, esc, multiline_text, native_bar_chart,
    native_formula_block, native_table, page_chrome, render_presets_batch, svg_doc,
)


def _card(x: int, y: int, w: int, h: int, fill: str = WHITE, stroke: str = BORDER, rx: int = 8) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


def render_p01(d: Dict[str, Any]) -> str:
    db, ex, c = d["db"], d["excel"], d["cache"]
    defs = '<linearGradient id="covGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#061238"/><stop offset="55%" stop-color="#0022AB"/><stop offset="100%" stop-color="#1D39C4"/></linearGradient>'
    caps = [
        ("SQLite 空间数仓", f'{db["table_count"]} 表 · 5 套 SQL · {db["total_stores"]} 店'),
        ("动态公式模型", f'{ex["sheet_count"]}-Sheet · {ex["total_formulas"]:,} 条公式'),
        ("专题图与地图", "4 张纯净高清图 + Folium 地图"),
        ("零爬虫合规交付", "100% 实测数据 · 17 页可编辑 PPTX"),
    ]
    cap_svg = "\n".join(f'<rect x="{72+i*288}" y="534" width="272" height="76" rx="12" fill="#0D277A" stroke="#3B5BDB" stroke-width="1.2"/><rect x="{72+i*288}" y="534" width="6" height="76" rx="3" fill="{GOLD}"/><text x="{92+i*288}" y="564" font-size="14" font-weight="bold" fill="#FDE68A">{esc(t1)}</text><text x="{92+i*288}" y="590" font-size="12" fill="#E2E8F0">{esc(t2)}</text>' for i, (t1, t2) in enumerate(caps))
    body = "\n".join([
        '<rect x="0" y="0" width="1280" height="720" fill="url(#covGrad)"/><rect x="920" y="0" width="360" height="720" fill="#0A194E" fill-opacity="0.45"/>',
        f'<rect x="0" y="0" width="1280" height="6" fill="{GOLD}"/><rect x="72" y="64" width="256" height="32" rx="16" fill="#1E3A8A" stroke="{GOLD}" stroke-width="1.2"/>',
        f'<text x="200" y="85" font-size="13" font-weight="bold" fill="#FDE68A" text-anchor="middle">商业选址建模 · 全栈空间分析研究</text><text x="1208" y="85" font-size="13" fill="#CBD5E1" text-anchor="end">对标岗位：{esc(d["meta"]["target_role"])}</text>',
        f'<rect x="72" y="164" width="76" height="5" rx="2.5" fill="{GOLD}"/>',
        multiline_text(72, 224, ["深圳南山区瑞幸咖啡", "网络规划与选址研究报告"], 44, WHITE, "bold", dy_ratio=1.28),
        multiline_text(72, 336, ["基于 1km 宏观潜力网格（大位置）× 500m 微区位回归诊断（小位置）双层级空间建模", f'融合高德 {c["cache_call_count"]} 次分片 POI、七普 {db["total_population"]:,} 常住人口与 {d["samples"]["n_total"]} 家合规样本门店'], 16, "#DBEAFE", dy_ratio=1.55),
        f'<text x="72" y="440" font-size="14" fill="#E2E8F0">汇报人：{esc(d["meta"]["author"])}   |   范围：深圳市南山区 8 街道（{db["total_land_km2"]} km²）   |   日期：{esc(d["meta"]["report_date"])}</text>',
        cap_svg,
        '<text x="72" y="676" font-size="12" fill="#94A3B8">Luckin Coffee Nanshan Site Selection Research · Native Editable Presentation</text><text x="1208" y="676" font-size="13" font-weight="bold" fill="#FDE68A" text-anchor="end">01 / 17</text>',
    ])
    return svg_doc(body, page_role="cover", bg_fill="#061238", defs=defs)


def render_p02(d: Dict[str, Any]) -> str:
    db, macro, bc, pc = d["db"], d["summary"]["macro"], d["db"]["brand_counts"], d["db"]["poi_counts"]
    kpis = [
        ("连锁咖啡门店样本", f"{db['total_stores']} 家", f"瑞幸 {bc['Luckin']} (46.7%) · 星 {bc['Starbucks']} / M {bc['Manner']} / 库 {bc['Cotti']}", NAVY),
        ("空间环境 POI 底座", f"{db['total_pois']:,} 条", f"写字楼 {pc['office']:,} · 住宅 {pc['residential']:,} · 咖啡 {pc['cafe_all']:,} · 地铁 {pc['metro']}", BLUE2),
        ("1km 标准研究网格", f"{macro['total_grids']} 格", f"{db['total_land_km2']} km² · 七普 179.6 万人 (S25/A48/B84/C83)", BLUE_MID),
        ("A 级零瑞幸蓝海", f"{macro['blue_ocean_count']} 格", "S 级已 100% 覆盖 · 输出 Top 5 优先落位靶点", GOLD_VIVID),
    ]
    cards = "\n".join(_card(48+i*300, 106, 284, 110) + f'<rect x="{48+i*300}" y="106" width="284" height="5" rx="2" fill="{ac}"/><text x="{64+i*300}" y="134" font-size="12" font-weight="bold" fill="{MUTED}">{esc(lbl)}</text><text x="{64+i*300}" y="174" font-size="30" font-weight="bold" fill="{ac}">{esc(val)}</text><text x="{64+i*300}" y="200" font-size="10" fill="{TEXT}">{esc(sub)}</text>' for i, (lbl, val, sub, ac) in enumerate(kpis))
    rows = [
        ["1. 商圈扫描与竞对对标", "分片采集 4 品牌门店，量化 8 街道与 1km 网格错位格局", f"瑞幸 {bc['Luckin']} vs 竞品 {db['total_competitors']} 家；桃源份额 66.7%"],
        ["2. 合规多源数据融合", "高德 80 分片防截断 + 七普住宅占比落格 + 零爬虫采样", f"{d['cache']['cache_call_count']} 次 JSON 缓存；23 点评 + 7 高德回退样本"],
        ["3. 双层级空间建模", "大位置 1km 四维评分分级 + 小位置 500m 缓冲 log1p OLS", f"筛出 {macro['blue_ocean_count']} A 级蓝海；ols_30_log1p JB p=0.4654"],
        ["4. 工具栈闭环赋能", "SQLite 单一事实源驱动 5-Sheet 动态 Excel 与 Folium 地图", f"{db['table_count']} 张表 / 5 套 SQL / {d['excel']['total_formulas']:,} 条原生公式"],
        ["5. 偏差复盘与拓店建议", "正残差 Top 3 归因反哺特征 + Top 5 场景化开店策略", "科兴北门 +411.19；NS_G149/G163/G147 落地"],
    ]
    tbl = native_table("p02-jd-table", 48, 232, 1184, 326, ["JD 核心职责", "本项目方法论与工程实现", "核心量化产出与业务价值"], rows, [0.22, 0.42, 0.36], ["l", "l", "l"], 12, 12.5)
    insight = _card(48, 574, 1184, 86, BLUE_BG, "#BFDBFE") + f'<rect x="48" y="574" width="6" height="86" rx="3" fill="{NAVY}"/><text x="68" y="601" font-size="13" font-weight="bold" fill="{NAVY}">核心管理结论</text>' + multiline_text(68, 624, ["南山咖啡需求高度集聚于科技园—后海—蛇口带（S+A 级 73 格承载 77.8% 人口、命中 89.6% 瑞幸门店）；S 级已 100% 覆盖。", f"增量拓店窗口锁定 {macro['blue_ocean_count']} 个 A 级零瑞幸蓝海网格（沙河 8 / 南山 4），并由正残差复盘识别园区体量与综合体双峰红利。"], 12, TEXT, dy_ratio=1.5)
    return svg_doc("\n".join([page_chrome(2, "01 · 执行摘要", "构建“宏观找缺口、微观算销量、残差抓非标”三阶选址闭环"), cards, tbl, insight]))


def render_p03(d: Dict[str, Any]) -> str:
    stages = [
        ("阶段一 · 大位置扫描", "1km × 1km 网格评分", ["240 网格四维加权归一化", "划分 S(25)/A(48)/B(84)/C(83)", "锁定 17 个 A 级零瑞幸蓝海"], NAVY),
        ("阶段二 · 小位置归因", "500m 缓冲区 OLS 回归", ["EPSG:32649 精确 6 维特征", "30 家分层样本 log1p 建模", "敏感性检验剥离回退口径差"], BLUE2),
        ("阶段三 · 残差复盘", "Top 3 超预期门店诊断", ["定位科兴/太古城/文化广场", "提炼园区体量/双峰/首排因子", "反哺增量特征与踏勘清单"], GOLD),
        ("阶段四 · 工具闭环", "5-Sheet Excel + Folium", ["SQLite 7 表 + 5 套业务 SQL", "2,870 条公式离线实时重算", "Sheet 5 新址模拟器一线赋能"], GREEN),
    ]
    specs: List[Dict[str, Any]] = []
    for i, (_, _, _, col) in enumerate(stages):
        sx = 48 + i * 308
        specs.append({"preset": "roundRect", "id": f"p03-hdr-{i}", "frame": [sx, 126, 260, 56], "fill": col})
        if i < 3:
            specs.append({"preset": "rightArrow", "id": f"p03-arr-{i}", "frame": [sx + 266, 141, 36, 26], "fill": GOLD})
    specs.extend([
        {"preset": "roundRect", "id": "p03-crs-0", "frame": [68, 536, 330, 74], "fill": WHITE, "stroke": NAVY, "stroke_width": 1.5},
        {"preset": "rightArrow", "id": "p03-carr-0", "frame": [412, 561, 44, 24], "fill": NAVY},
        {"preset": "roundRect", "id": "p03-crs-1", "frame": [470, 536, 340, 74], "fill": WHITE, "stroke": BLUE2, "stroke_width": 1.5},
        {"preset": "rightArrow", "id": "p03-carr-1", "frame": [824, 561, 44, 24], "fill": BLUE2},
        {"preset": "roundRect", "id": "p03-crs-2", "frame": [882, 536, 330, 74], "fill": WHITE, "stroke": GREEN, "stroke_width": 1.5},
    ])
    preset_svg = "\n".join(render_presets_batch(specs))
    labels = "\n".join(
        f'<text x="{178 + i*308}" y="150" font-size="14" font-weight="bold" fill="{WHITE}" text-anchor="middle">{esc(t1)}</text>'
        f'<text x="{178 + i*308}" y="170" font-size="11.5" fill="#E2E8F0" text-anchor="middle">{esc(t2)}</text>'
        f'<text x="{66 + i*308}" y="220" font-size="12.5" font-weight="bold" fill="{col}">关键动作与交付</text>'
        + multiline_text(66 + i*308, 254, [f"• {b}" for b in bullets], 12, TEXT, dy_ratio=2.3)
        + f'<rect x="{64 + i*308}" y="408" width="228" height="36" rx="6" fill="{BLUE_BG}"/>'
        f'<text x="{178 + i*308}" y="431" font-size="11.5" font-weight="bold" fill="{NAVY}" text-anchor="middle">Step 0{i+1} · 端到端数据可溯源</text>'
        for i, (t1, t2, bullets, col) in enumerate(stages)
    )
    body = "\n".join([
        page_chrome(3, "02 · 研究框架", "双层级空间选址模型架构与技术链路", "从宏观网格扫描、微观缓冲回归到一线工具赋能的完整闭环"),
        _card(48, 488, 1184, 166, BLUE_BG, "#BFDBFE"),
        "".join(_card(48 + i*308, 188, 260, 272) for i in range(4)),
        preset_svg, labels,
        f'<text x="68" y="518" font-size="14" font-weight="bold" fill="{NAVY}">统一空间坐标系与工程规范（全链路零漂移）</text>',
        multiline_text(233, 566, ["1. 采集层 · GCJ-02", "高德 Web Service v3 原始火星坐标"], 12.5, DARK, "bold", "middle", 1.55),
        multiline_text(640, 566, ["2. 存储与制图层 · WGS-84 (EPSG:4326)", "SQLite / GeoJSON / Folium 统一规范坐标"], 12.5, DARK, "bold", "middle", 1.55),
        multiline_text(1047, 566, ["3. 空间运算层 · UTM 49N (EPSG:32649)", "1km 网格切分 · 500m 精确欧氏缓冲"], 12.5, DARK, "bold", "middle", 1.55),
        f'<text x="68" y="636" font-size="11.5" fill="{MUTED}">方法论原则：小样本坚持白盒可解释 OLS（防黑箱过拟合），用显著正残差反向挖掘线下商业势能并闭环反哺特征工程。</text>',
    ])
    return svg_doc(body)


def render_p04(d: Dict[str, Any]) -> str:
    c, db, s = d["cache"], d["db"], d["samples"]
    quads = [
        (48, 118, NAVY, WHITE, "01 · 高德 Web Service v3 分片采集", f'{c["tile_count"]} 瓦片 · {c["cache_call_count"]} 次缓存', [
            "南山陆域切分为 80 个 2km×2km 矩形瓦片，防高频核心区单次返回截断。",
            "逐片采集 4 品牌咖啡 + 4 类环境 POI（写字楼/住宅/地铁/全量咖啡）。",
            f'按 poi_id 全局去重并 GCJ-02 → WGS-84 纠偏，入库 {db["total_stores"]} 店与 {db["total_pois"]:,} POI。',
        ]),
        (652, 118, BLUE2, WHITE, "02 · 七普人口 Dasymetric 空间分配", f'常住人口 {db["total_population"]:,} 人守恒', [
            "依据南山区七普公报 8 大街道权威常住人口（南山街道 33.22 万居首）。",
            "打破行政均分假设：街道内按各 1km 网格住宅 POI 占比精准分配常住人口。",
            "无住宅 POI 的山地/工业网格按陆域面积兜底，严格保证全区人口总额守恒。",
        ]),
        (48, 398, GREEN, WHITE, "03 · 30 家分层抽样瑞幸门店（人工核验）", f'{s["n_dianping"]} 点评 + {s["n_amap_fallback"]} 高德回退', [
            f'跨 8 街道均衡抽样：S 级 {s["grade_counts"]["S"]} 家、A 级 {s["grade_counts"]["A"]} 家、B 级 {s["grade_counts"]["B"]} 家。',
            f'人工核验录入评论热度与评分：评论跨度 {s["review_min"]}–{s["review_max"]} 条（中位数 {s["review_median"]}）。',
            "点评未收录新店/楼宇店以高德 App 兜底并显式标注 data_source='amap_fallback'。",
        ]),
        (652, 398, GOLD, GOLD_BG, "04 · 零爬虫合规红线与工程风控", "0 爬虫 · 0 密钥泄漏 · 100% 可复现", [
            "严禁对大众点评或任何商户平台发起自动化爬虫，全部手工录入 CSV 留痕。",
            ".env 严格列入 .gitignore 永不入库；生产目录零合成数据，pytest 隔离于 tmp_path。",
            "建模阶段显式设置纯点评对照与 is_amap_fallback 哑变量检验，透明披露混合口径。",
        ]),
    ]
    q_svg = "\n".join(
        _card(x, y, 580, 260, bg, "#FDE68A" if bg == GOLD_BG else BORDER)
        + f'<rect x="{x}" y="{y}" width="580" height="44" rx="8" fill="{ac}"/><rect x="{x}" y="{y+36}" width="580" height="8" fill="{ac}"/>'
        f'<text x="{x+18}" y="{y+28}" font-size="14" font-weight="bold" fill="{WHITE}">{esc(t)}</text>'
        f'<text x="{x+562}" y="{y+27}" font-size="11.5" font-weight="bold" fill="#FEF3C7" text-anchor="end">{esc(b)}</text>'
        + multiline_text(x + 20, y + 78, [f"▪ {ln}" for ln in lns], 12.5, TEXT, dy_ratio=2.35)
        for x, y, ac, bg, t, b, lns in quads
    )
    return svg_doc(page_chrome(4, "03 · 数据底座", "多源合规空间数据底座与零爬虫工程规范", "高德分片采集 × 七普人口落格 × 30 家人工核验样本 × 合规护栏") + "\n" + q_svg)


def render_p05(d: Dict[str, Any]) -> str:
    subs = d["db"]["subdistricts"]
    cats = [r["subdistrict_cn"].replace("街道", "") for r in subs]
    chart = native_bar_chart(
        "p05-subdistrict-chart", 614, 114, 618, 344, cats,
        [
            {"name": "瑞幸", "values": [r["luckin_stores"] for r in subs], "color": NAVY},
            {"name": "星巴克", "values": [r["starbucks_stores"] for r in subs], "color": GREEN},
            {"name": "Manner", "values": [r["manner_stores"] for r in subs], "color": GOLD},
            {"name": "库迪", "values": [r["cotti_stores"] for r in subs], "color": RED},
        ],
        title="南山 8 街道 4 品牌门店分布（合计 413 家）", chart_type="bar", grouping="stacked",
        vmin=0, vmax=110, major_unit=20, num_fmt="0", cat_label_w=54, show_labels=False,
    )
    brands = [
        ("瑞幸 · 193 家 (46.7%)", ["科技园带高密快取卡位，桃源", "大学城夺得 66.7% 绝对份额。"], NAVY),
        ("星巴克 · 111 家 (26.9%)", ["重仓粤海(27)与核心商圈，", "聚焦第三空间商务大店。"], GREEN),
        ("Manner · 64 家 (15.5%)", ["精准锚定南头(17)/粤海(15)", "及招商甲级写字楼与商业体。"], GOLD),
        ("库迪 · 45 家 (10.9%)", ["南头(11)/西丽(10)平价跟随，", "核心商务带密度弱于瑞幸。"], RED),
    ]
    bcards = "\n".join(
        _card(614 + (i % 2)*314, 472 + (i // 2)*96, 304, 86)
        + f'<rect x="{614 + (i % 2)*314}" y="{472 + (i // 2)*96}" width="5" height="86" rx="2" fill="{col}"/>'
        f'<text x="{630 + (i % 2)*314}" y="{499 + (i // 2)*96}" font-size="13" font-weight="bold" fill="{col}">{esc(bt)}</text>'
        + multiline_text(630 + (i % 2)*314, 522 + (i // 2)*96, lns, 11.5, TEXT, dy_ratio=1.45)
        for i, (bt, lns, col) in enumerate(brands)
    )
    map_card = (
        _card(48, 114, 550, 548)
        + '<image href="../images/map01_grid_competition_clean.png" x="56" y="122" width="534" height="509" preserveAspectRatio="xMidYMid meet"/>'
        f'<text x="323" y="652" font-size="11" fill="{MUTED}" text-anchor="middle">图：南山 8 街道 4 品牌门店空间集聚与 1km 网格热力分布（EPSG:4326）</text>'
    )
    return svg_doc("\n".join([page_chrome(5, "04 · 宏观格局", "南山 8 街道咖啡竞争格局与四品牌错位定位", "413 家连锁咖啡门店分街道交叉统计与生态位剖析"), map_card, chart, bcards]))


def render_p06(d: Dict[str, Any]) -> str:
    formula = native_formula_block(
        "p06-score-formula", 48, 114, 1184, 70,
        r"S_{\mathrm{total}} = 0.30\,\tilde{O} + 0.25\,\tilde{P} + 0.25\,\tilde{M} + 0.20\,\tilde{C}",
        "S_total = 0.30 · Õ(写字楼) + 0.25 · P̃(人口) + 0.25 · M̃(地铁) + 0.20 · C̃(竞品)", 20, NAVY, "center",
    )
    dims = [
        ("写字楼 POI 密度 Õ", 30, "办公刚需与工作日订单主力（Min-Max 归一化）", NAVY),
        ("七普常住人口 P̃", 25, "按住宅 POI 占比 Dasymetric 精准分配基本盘", BLUE2),
        ("地铁可达性 M̃", 25, "1 / (1 + 最近地铁距离 / 500m) 空间衰减函数", GREEN),
        ("竞品门店密度 C̃", 20, "成熟咖啡商圈与消费者心智教育度正向信号", GOLD),
    ]
    bars = [_card(48, 200, 520, 456), f'<text x="68" y="232" font-size="14" font-weight="bold" fill="{DARK}">四维供需评分权重配置（Sheet 1 可实时调参）</text>']
    for i, (nm, w, desc, col) in enumerate(dims):
        by = 258 + i * 94
        bars.append(
            f'<text x="68" y="{by+16}" font-size="13" font-weight="bold" fill="{DARK}">{esc(nm)}</text>'
            f'<text x="548" y="{by+16}" font-size="14" font-weight="bold" fill="{col}" text-anchor="end">{w}%</text>'
            f'<rect x="68" y="{by+26}" width="480" height="14" rx="7" fill="#E2E8F0"/>'
            f'<rect x="68" y="{by+26}" width="{int(w * 11.5)}" height="14" rx="7" fill="{col}"/>'
            f'<text x="68" y="{by+60}" font-size="11.5" fill="{MUTED}">{esc(desc)}</text>'
        )
    tmap = {"S": "Top 10% 核心", "A": "70-90% 高潜", "B": "35-70% 培育", "C": "Bottom 35%"}
    grows = [[f"{g['grade']} 级", tmap[g["grade"]], str(g["grid_count"]), f"{g['total_est_pop']/10000:.1f}万", str(g["total_luckin_stores"]), str(g["total_competitor_stores"]), f"{g['avg_total_score']:.4f}", str(g["luckin_gap_grids"])] for g in d["summary"]["macro"]["grade_summary"]]
    tbl = native_table("p06-grade-table", 588, 200, 644, 310, ["分级", "百分位口径", "格数", "人口", "瑞幸", "竞品", "均分", "蓝海"], grows, [0.09, 0.19, 0.09, 0.13, 0.10, 0.10, 0.16, 0.14], ["ctr", "l", "r", "r", "r", "r", "r", "r"], 12, 12, highlight_rows={0: BLUE_BG, 1: GOLD_BG})
    note = _card(588, 526, 644, 130, BLUE_BG, "#BFDBFE") + f'<text x="608" y="556" font-size="13.5" font-weight="bold" fill="{NAVY}">分级区分度与动态联动机制</text>' + multiline_text(608, 582, [
        "• S 级均分 0.5603 为 C 级（0.0427）的 13.1 倍，等级梯度清晰显著。",
        "• 240 格评分与 S/A/B/C 百分位阈值封装进 Excel Sheet 1-2，支持无代码调参。",
        "• 竞品权重设为正向 20%，避免把未经咖啡消费验证的空白荒地误判为蓝海。",
    ], 12, TEXT, dy_ratio=1.65)
    return svg_doc("\n".join([page_chrome(6, "05 · 大位置方法论", "1km 网格四维供需评分模型与 S/A/B/C 分级体系", "Min-Max 归一化加权公式与 240 个标准网格分层统计"), formula, "\n".join(bars), tbl, note]))


def render_p01_p06(d: Dict[str, Any]) -> Dict[str, str]:
    return {f"slide_0{i}.svg": fn(d) for i, fn in enumerate([render_p01, render_p02, render_p03, render_p04, render_p05, render_p06], 1)}
