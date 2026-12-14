"""Slides P07-P12 SVG builders for the 17-page Luckin Nanshan PPTX deck."""

from __future__ import annotations

from typing import Any, Dict, List

from ppt_master_svg_helpers import (
    BLUE2, BLUE_BG, BLUE_MID, BORDER, DARK, GOLD, GOLD_BG, GOLD_VIVID, GREEN,
    MUTED, NAVY, ORANGE, RED, TEXT, WHITE, esc, multiline_text, native_bar_chart,
    native_formula_block, native_table, page_chrome, render_presets_batch, svg_doc,
)
from report_data import FEATURE_LABELS_CN


def _card(x: int, y: int, w: int, h: int, fill: str = WHITE, stroke: str = BORDER, rx: int = 8) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


def render_p07(d: Dict[str, Any]) -> str:
    gs = {g["grade"]: g for g in d["summary"]["macro"]["grade_summary"]}
    sa_l = gs["S"]["total_luckin_stores"] + gs["A"]["total_luckin_stores"]
    sa_c = gs["S"]["total_competitor_stores"] + gs["A"]["total_competitor_stores"]
    map_card = (
        _card(48, 114, 710, 548)
        + '<image href="../images/map01_grid_competition_clean.png" x="128" y="122" width="550" height="524" preserveAspectRatio="xMidYMid meet"/>'
        f'<text x="403" y="656" font-size="11" fill="{MUTED}" text-anchor="middle">图：南山 240 个 1km 网格综合评级（S/A/B/C）与 413 家品牌门店热力叠加</text>'
    )
    kpis = [
        (776, 114, 222, 114, NAVY, "S+A 级瑞幸承载占比", f"{100*sa_l/d['db']['brand_counts']['Luckin']:.1f}%", f"{sa_l} / {d['db']['brand_counts']['Luckin']} 家 (仅占 30.4% 格)"),
        (1010, 114, 222, 114, GOLD_VIVID, "S+A 级竞品承载占比", f"{100*sa_c/d['db']['total_competitors']:.1f}%", f"{sa_c} / {d['db']['total_competitors']} 家连锁竞品"),
    ]
    kpi_svg = "\n".join(
        _card(x, y, w, h, BLUE_BG if c == NAVY else GOLD_BG, "#BFDBFE" if c == NAVY else "#FDE68A")
        + f'<text x="{x+14}" y="{y+28}" font-size="12" font-weight="bold" fill="{MUTED}">{esc(t)}</text>'
        f'<text x="{x+14}" y="{y+74}" font-size="34" font-weight="bold" fill="{c}">{esc(v)}</text>'
        f'<text x="{x+14}" y="{y+100}" font-size="10.5" fill="{TEXT}">{esc(s)}</text>'
        for x, y, w, h, c, t, v, s in kpis
    )
    insights = [
        ("01 · 科技园—后海—蛇口高密核聚带", NAVY, ["S 级 25 格（陆域 12.3%）承载 39.8% 人口", "并集聚 96 家瑞幸（49.7%），已实现 100% 覆盖。"]),
        ("02 · 桃源大学城形成单品牌优势区", BLUE2, ["瑞幸在桃源街道拿下 66.7% 份额，学生高频", "刚需驱动单品牌密度显著高于星巴克与 Manner。"]),
        ("03 · 外围 B/C 级生态山地自动过滤", GREEN, ["B 级 84 格仅 20 家瑞幸，C 级 83 格 0 家瑞幸，", "模型准确剥离大南山/塘朗山等低潜生态网格。"]),
    ]
    ins_svg = "\n".join(
        _card(776, 244 + i*142, 456, 130) + f'<rect x="776" y="{244+i*142}" width="5" height="130" rx="2" fill="{col}"/>'
        f'<text x="796" y="{274+i*142}" font-size="13.5" font-weight="bold" fill="{col}">{esc(t)}</text>'
        + multiline_text(796, 304 + i*142, lns, 12.5, TEXT, dy_ratio=1.65)
        for i, (t, col, lns) in enumerate(insights)
    )
    return svg_doc("\n".join([page_chrome(7, "06 · 空间竞争热力", "南山 240 个 1km 网格评分与竞争密度空间分布", "S+A 级 30.4% 网格承载 89.6% 瑞幸与 92.7% 连锁竞品"), map_card, kpi_svg, ins_svg]))


def render_p08(d: Dict[str, Any]) -> str:
    map_card = (
        _card(48, 114, 650, 548)
        + '<image href="../images/map02_blue_ocean_clean.png" x="98" y="122" width="550" height="524" preserveAspectRatio="xMidYMid meet"/>'
        f'<text x="373" y="656" font-size="11" fill="{MUTED}" text-anchor="middle">图：17 个 A 级零瑞幸蓝海缺口网格与 Top 5 优先推荐点位空间分布</text>'
    )
    steps = [
        (718, 124, 514, 64, "#1E293B", "240 个 1km 全区标准网格", "覆盖 203.88 km² 陆域与 1,795,826 七普人口"),
        (748, 220, 454, 64, NAVY, "73 个 S / A 级高潜网格（Top 30%）", "承载 77.8% 人口 · 命中 89.6%（173/193 家）瑞幸"),
        (778, 316, 394, 64, GOLD_VIVID, "17 个 A 级零瑞幸蓝海网格", "S 级 0 空白 · 筛选条件：Grade∈{S,A} 且 瑞幸=0"),
        (808, 412, 334, 64, GREEN, "Top 5 优先落地靶点网格", "NS_G149 / G163 / G147 / G101 / G103"),
    ]
    specs: List[Dict[str, Any]] = []
    for i, (x, y, w, h, col, _, _) in enumerate(steps):
        specs.append({"preset": "roundRect", "id": f"p08-fn-{i}", "frame": [x, y, w, h], "fill": col})
        if i < 3:
            specs.append({"preset": "downArrow", "id": f"p08-arr-{i}", "frame": [963, y + h + 4, 24, 24], "fill": GOLD})
    preset_svg = "\n".join(render_presets_batch(specs))
    fn_txt = "\n".join(
        f'<text x="975" y="{y+28}" font-size="14" font-weight="bold" fill="{WHITE}" text-anchor="middle">{esc(t1)}</text>'
        f'<text x="975" y="{y+49}" font-size="11" fill="#E2E8F0" text-anchor="middle">{esc(t2)}</text>'
        for _, y, _, _, _, t1, t2 in steps
    )
    sub_chips = " · ".join(f"{k} {v}格" for k, v in d["blue_ocean"]["by_subdistrict"].items())
    sub_box = (
        _card(718, 496, 514, 166, BLUE_BG, "#BFDBFE")
        + f'<text x="738" y="526" font-size="13.5" font-weight="bold" fill="{NAVY}">17 个 A 级蓝海网格分街道校验</text>'
        + multiline_text(738, 554, [
            f"街道分布：{sub_chips}",
            "• 沙河（8 格）与南山街道（4 格）合计占 70.6%，构成核心补盲腹地。",
            "• 粤海 / 西丽 / 招商街道的 S+A 网格渗透率已接近饱和，重点转为存量加密。",
            "• 踏勘护栏：核验蓝海格边缘 500m 内相邻网格既有门店，严防自相蚕食。",
        ], 11.5, TEXT, dy_ratio=1.8)
    )
    return svg_doc("\n".join([page_chrome(8, "07 · 验证与蓝海漏斗", "实有门店高度印证网格分级，筛出 17 个 A 级零瑞幸蓝海网格", "89.6% 实有瑞幸命中 S/A 级验证模型效度，层层收敛至 Top 5 候选"), map_card, preset_svg, fn_txt, sub_box]))


def render_p09(d: Dict[str, Any]) -> str:
    strats = {
        "NS_G149": ("社区+办公快取", "南油/大新交界高密居住，选主干道首层兼顾早高峰与外送"),
        "NS_G163": ("高密居住外送店", "5.91 万人口纯空白格，低租金小铺快取+外卖抢占独享心智"),
        "NS_G147": ("前海地铁快取店", "34 办公+10 地铁口 0 竞品，Sheet 5 预估热度 129.40"),
        "NS_G101": ("华侨城精品档口", "31 写字楼+11 咖啡验证需求，切入写字楼首层差异化快取"),
        "NS_G103": ("南头地铁补点", "5 地铁口 204m 成熟社区，严控租金曝光面避开竞品贴脸"),
    }
    top5 = d["blue_ocean"]["top5"]
    rows = [[f"#{g['rank']}", g["grid_id"], g["subdistrict_cn"], f"{g['total_score']:.4f}", f"{g['est_population']:,.0f}", str(g["office_poi_count"]), str(g["residential_poi_count"]), f"{g['nearest_metro_m']:.0f}m", str(g["competitor_count"]), strats[g["grid_id"]][0]] for g in top5]
    tbl = native_table("p09-top5-table", 48, 114, 1184, 224, ["排名", "网格 ID", "街道", "总分", "估计人口", "写字楼", "住宅", "最近地铁", "竞品", "推荐店型"], rows, [0.06, 0.10, 0.09, 0.09, 0.10, 0.08, 0.07, 0.10, 0.07, 0.24], ["ctr", "l", "l", "r", "r", "r", "r", "r", "r", "l"], 11.5, 11.5, highlight_rows={0: BLUE_BG, 2: GOLD_BG})
    sc_map = d["top5_scores"]
    cats = [f"#{g['rank']} {g['grid_id']}" for g in top5]
    chart = native_bar_chart(
        "p09-score-decomp", 48, 354, 620, 308, cats,
        [
            {"name": "写字楼(30%)", "values": [round(0.30 * sc_map[g["grid_id"]]["score_office"], 4) for g in top5], "color": NAVY},
            {"name": "人口(25%)", "values": [round(0.25 * sc_map[g["grid_id"]]["score_pop"], 4) for g in top5], "color": BLUE_MID},
            {"name": "地铁(25%)", "values": [round(0.25 * sc_map[g["grid_id"]]["score_metro"], 4) for g in top5], "color": GREEN},
            {"name": "竞品(20%)", "values": [round(0.20 * sc_map[g["grid_id"]]["score_comp"], 4) for g in top5], "color": GOLD},
        ],
        title="Top 5 蓝海网格四维加权得分拆解（总分=各段之和）", chart_type="bar", grouping="stacked",
        vmin=0.0, vmax=0.45, major_unit=0.10, num_fmt="0.00", cat_label_w=86, show_labels=False,
    )
    strat_box = _card(686, 354, 546, 308) + f'<text x="706" y="384" font-size="14" font-weight="bold" fill="{NAVY}">场景化落位打法与现场踏勘清单</text>' + multiline_text(706, 414, [f"#{g['rank']} {g['grid_id']}：{strats[g['grid_id']][1]}" for g in top5], 11.5, TEXT, dy_ratio=2.48) + f'<rect x="706" y="592" width="506" height="54" rx="6" fill="{GOLD_BG}" stroke="#FDE68A" stroke-width="1"/>' + multiline_text(718, 614, ["踏勘三核验：① 500m 真实步行可达（剔除围墙/高架阻隔）；② 楼宇入驻率", "与铺位租金坪效；③ 将实测 500m POI 输入 Excel Sheet 5 复核预估热度。"], 11, "#78350F", dy_ratio=1.5)
    return svg_doc("\n".join([page_chrome(9, "08 · 大位置落地建议", "Top 5 A 级蓝海推荐网格画像与场景化落位策略", "差异化匹配居住外送、地铁枢纽与高写字楼档口，避免千格一店"), tbl, chart, strat_box]))


def render_p10(d: Dict[str, Any]) -> str:
    corrs = d["summary"]["micro"]["correlations"]
    rows = [[FEATURE_LABELS_CN[col], f"{corrs[col]['pearson_raw_r']:+.4f}", f"{corrs[col]['pearson_log1p_r']:+.4f}", f"{corrs[col]['spearman_rho']:+.4f}", f"{corrs[col]['spearman_p']:.3f}"] for col in d["summary"]["micro"]["feature_columns"]]
    img_card = (
        _card(48, 114, 618, 548)
        + '<image href="../images/chart03_corr_heatmap_clean.png" x="57" y="126" width="600" height="490" preserveAspectRatio="xMidYMid meet"/>'
        f'<text x="357" y="646" font-size="11" fill="{MUTED}" text-anchor="middle">图：30 家抽样瑞幸门店 500m 微区位特征与评论热度相关系数矩阵</text>'
    )
    tbl = native_table("p10-corr-table", 682, 114, 550, 294, ["500m 微区位特征", "Pearson r", "r(log1p)", "Spearman ρ", "ρ p值"], rows, [0.36, 0.16, 0.16, 0.17, 0.15], ["l", "r", "r", "r", "r"], 11.5, 11.5, highlight_rows={3: BLUE_BG, 5: GOLD_BG})
    diag = (
        _card(682, 424, 550, 238, BLUE_BG, "#BFDBFE")
        + f'<text x="702" y="454" font-size="14" font-weight="bold" fill="{NAVY}">单变量相关性与空间共线性诊断</text>'
        + multiline_text(702, 484, [
            "• 地铁可达性呈负向一致信号：nearest_metro_m 与热度呈负相关（Spearman",
            "  ρ = -0.2968），距地铁越近，通勤快取自然流量与曝光越高。",
            "• 同品牌集聚呈正相关（luckin_500m raw r = +0.2986）：反映高势能科技园",
            "  需求溢出导致的“选址内生性”，绝非鼓励无序贴脸加密。",
            "• 多重共线性显著：核心商圈内写字楼、地铁口与同品牌门店同高，单一静",
            "  态 POI 计数（最小 p≈0.11）无法独立决定单店表现，需纳入多元回归。",
        ], 11.5, TEXT, dy_ratio=1.7)
    )
    return svg_doc("\n".join([page_chrome(10, "09 · 小位置特征工程", "基于 EPSG:32649 精确 500m 欧氏缓冲区的微观特征与相关性", "30 家分层抽样门店 6 项微区位特征设计与单变量方向校验"), img_card, tbl, diag]))


def render_p11(d: Dict[str, Any]) -> str:
    m_log, m_raw = d["summary"]["micro"]["models"]["ols_30_log1p"], d["summary"]["micro"]["models"]["ols_30_raw"]
    formula = native_formula_block(
        "p11-ols-formula", 48, 114, 1184, 70,
        r"\ln(1 + Y_i) = \beta_0 + \sum_{k=1}^{6} \beta_k X_{ik} + \varepsilon_i",
        "ln(1 + Y_i) = β₀ + β₁·写字楼 + β₂·住宅 + β₃·地铁口 + β₄·地铁距 + β₅·竞品 + β₆·同品牌 + ε_i", 19, NAVY, "center",
    )
    comp = (
        _card(48, 198, 582, 106, BLUE_BG, "#BFDBFE") + f'<rect x="48" y="198" width="6" height="106" rx="3" fill="{NAVY}"/>'
        f'<text x="68" y="226" font-size="14" font-weight="bold" fill="{NAVY}">主模型：ols_30_log1p（对数变换 · 推荐外推）</text>'
        f'<text x="68" y="258" font-size="13" font-weight="bold" fill="{DARK}">R² = {m_log["r_squared"]:.4f}  |  Adj-R² = {m_log["adj_r_squared"]:.4f}  |  JB p = {m_log["resid_jarque_bera_p"]:.4f}  |  MAE = {m_log["mae_reviews"]:.2f}</text>'
        f'<text x="68" y="286" font-size="11.5" fill="{GREEN}">✓ 完美修复右偏（偏度 2.61→-0.01）且 expm1() 保证新址预估恒正</text>'
        + _card(650, 198, 582, 106, WHITE, BORDER) + f'<rect x="650" y="198" width="6" height="106" rx="3" fill="{RED}"/>'
        f'<text x="670" y="226" font-size="14" font-weight="bold" fill="{RED}">对照组：ols_30_raw（原始线性回归）</text>'
        f'<text x="670" y="258" font-size="13" font-weight="bold" fill="{DARK}">R² = {m_raw["r_squared"]:.4f}  |  Adj-R² = {m_raw["adj_r_squared"]:.4f}  |  JB p = {m_raw["resid_jarque_bera_p"]:.4f}  |  MAE = {m_raw["mae_reviews"]:.2f}</text>'
        f'<text x="670" y="286" font-size="11.5" fill="{MUTED}">✗ 残差严重拒绝正态假设（JB p=0.0002），低分点位存在负预测风险</text>'
    )
    dir_note = {"const": "基准对数截距（零特征基线 expm1≈76.5 条）", "office_500m": "略负（受高密商圈共线性与园区体量稀释）", "residential_500m": "略负（住宅区偏外送，线下点评打卡率偏低）", "metro_500m": "正向（多出入口地铁枢纽带来通勤客流曝光）", "nearest_metro_m": "近零（线性效应部分被 500m 地铁口数吸收）", "competitor_500m": "负向（500m 贴身直面竞品存在局部客流分流）", "luckin_500m": "正向（超级高需求商圈加密选址内生性信号）"}
    rows = [["截距 const" if k == "const" else FEATURE_LABELS_CN[k], f"{v['coef']:+.4f}", f"{v['std_err']:.4f}", f"{v['t_stat']:+.2f}", f"{v['p_value']:.4f}", dir_note[k]] for k, v in m_log["coefficients"].items()]
    tbl = native_table("p11-coef-table", 48, 320, 1184, 342, ["自变量", "系数 β", "标准误 SE", "t 值", "p 值", "经济含义与统计诊断"], rows, [0.20, 0.11, 0.11, 0.09, 0.09, 0.40], ["l", "r", "r", "r", "r", "l"], 12, 12, highlight_rows={0: BLUE_BG})
    return svg_doc("\n".join([page_chrome(11, "10 · 小位置主回归模型", "对数变换 OLS（ols_30_log1p）显著改善正偏态残差正态性", "n=30 坚持白盒可解释线性模型，防范小样本黑箱过拟合"), formula, comp, tbl]))


def render_p12(d: Dict[str, Any]) -> str:
    models = d["summary"]["micro"]["models"]
    specs = [
        ("ols_30_log1p", "主模型 · n=30 log1p", "选定主模型（白盒外推）"),
        ("ols_30_raw", "对照 · n=30 原始值", "残差非正态（JB p=0.0002）"),
        ("ols_23_dianping_raw", "纯点评 · n=23 原始值", "剔除高德兜底后方向一致"),
        ("ols_23_dianping_log1p", "纯点评 · n=23 log1p", "纯点评对数稳健对照"),
        ("ols_30_dummy_raw", "含回退哑变量 · 原始值", "初步剥离平台量级差"),
        ("ols_30_dummy_log1p", "含回退哑变量 · log1p", "R² 跃升至 0.3727（p=0.0288）"),
    ]
    rows = [[lbl, str(models[k]["n_obs"]), f"{models[k]['r_squared']:.4f}", f"{models[k]['adj_r_squared']:.4f}", f"{models[k]['resid_jarque_bera_p']:.4f}", f"{models[k]['mae_reviews']:.2f}", f"{models[k]['rmse_reviews']:.2f}", note] for k, lbl, note in specs]
    tbl = native_table("p12-sens-table", 48, 114, 1184, 294, ["模型配置", "样本 n", "R²", "Adj-R²", "JB p 值", "MAE (条)", "RMSE (条)", "核心结论"], rows, [0.22, 0.07, 0.09, 0.09, 0.09, 0.09, 0.10, 0.25], ["l", "r", "r", "r", "r", "r", "r", "l"], 11.5, 11.5, highlight_rows={0: BLUE_BG, 5: GOLD_BG})
    dum = models["ols_30_dummy_log1p"]["coefficients"]["is_amap_fallback"]
    left_c = (
        _card(48, 426, 580, 236, GOLD_BG, "#FDE68A") + f'<rect x="48" y="426" width="580" height="40" rx="8" fill="{GOLD}"/>'
        f'<text x="68" y="452" font-size="13.5" font-weight="bold" fill="{WHITE}">核心发现：统计精准量化跨平台评论量级差</text>'
        + multiline_text(68, 492, [
            f"• 引入 is_amap_fallback 哑变量后，R² 由 0.2167 跃升至 0.3727",
            f"  （Adj-R² 由 0.0124 升至 0.1731，MAE 降至 57.32 条，JB p=0.6375）。",
            f"• is_amap_fallback 系数 β = {dum['coef']:.4f}（t = {dum['t_stat']:.2f}, p = {dum['p_value']:.4f}），",
            "  在 5% 水平显著：高德兜底样本评论基数约为大众点评的 exp(-1.1778)≈30.8%。",
            "• 证明未解释方差中相当比例来自跨平台数据源差异，而非空间模型失效。",
        ], 12, TEXT, dy_ratio=1.85)
    )
    right_c = (
        _card(652, 426, 580, 236, BLUE_BG, "#BFDBFE") + f'<rect x="652" y="426" width="580" height="40" rx="8" fill="{NAVY}"/>'
        f'<text x="672" y="452" font-size="13.5" font-weight="bold" fill="{WHITE}">工程决策：诊断模型与外推模拟器分层解耦</text>'
        + multiline_text(672, 492, [
            "• 统计归因层使用 ols_30_dummy_log1p：证明控制平台口径后空间解释力",
            "  显著增强，且 23 家纯点评回归各特征符号保持稳健一致。",
            "• 业务外推层（Excel Sheet 5）沿用无哑变量 ols_30_log1p：面向新址",
            "  评估时目标口径是主流大众点评热度，无需模拟“点评未收录”状态。",
            "• 样本/特征比保持 5:1，配合 Min-Max 告警条防止向极端高密区外推失真。",
        ], 12, TEXT, dy_ratio=1.85)
    )
    return svg_doc("\n".join([page_chrome(12, "11 · 跨平台敏感性检验", "引入高德回退虚拟变量将解释力 R² 提升至 0.3727", "6 组 OLS 敏感性对照验证混合样本稳健性并精准剥离平台基数差"), tbl, left_c, right_c]))


def render_p07_p12(d: Dict[str, Any]) -> Dict[str, str]:
    return {f"slide_{i:02d}.svg": fn(d) for i, fn in enumerate([render_p07, render_p08, render_p09, render_p10, render_p11, render_p12], 7)}
