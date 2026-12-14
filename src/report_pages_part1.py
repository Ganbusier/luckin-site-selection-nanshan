"""Pages 01-07 builders for the 14-page Luckin Coffee Nanshan consulting PDF report."""

from __future__ import annotations

from typing import Any, Dict, List

from report_styles import esc, slide_shell


def render_p01(d: Dict[str, Any]) -> str:
    db, ex, c = d["db"], d["excel"], d["cache"]
    return f"""
<section class="slide cover-slide" data-page="01">
  <div style="display:flex;justify-content:space-between;align-items:center;">
    <span class="badge" style="background:rgba(200,155,60,0.2);color:#FDE68A;border:1px solid #C89B3C;padding:4px 12px;font-size:11px;">
      商业选址建模 · 全栈空间分析案例研究
    </span>
    <span style="font-size:12px;color:#CBD5E1;">对标岗位：{esc(d["meta"]["target_role"])}</span>
  </div>
  <div style="display:flex;flex-direction:column;gap:16px;margin:auto 0;max-width:1050px;">
    <div class="cover-accent-bar"></div>
    <h1 style="font-size:40px;font-weight:800;line-height:1.18;letter-spacing:0.5px;">
      深圳南山区瑞幸咖啡<br/>网络规划与选址研究报告
    </h1>
    <p style="font-size:16.5px;color:#DBEAFE;line-height:1.5;max-width:900px;">
      基于 <b>1km 宏观潜力网格（大位置）</b> × <b>500m 微区位回归诊断（小位置）</b> 双层级空间建模，
      融合高德 {c["cache_call_count"]} 次分片 POI、七普 {db["total_population"]:,} 常住人口与 {d["samples"]["n_total"]} 家合规样本门店，
      构建从商圈扫描到新址预估落地的端到端选址决策系统。
    </p>
    <div style="display:flex;gap:24px;margin-top:4px;font-size:13px;color:#E2E8F0;">
      <span>汇报人：<b style="color:#FFFFFF;">{esc(d["meta"]["author"])}</b></span>
      <span>研究范围：<b style="color:#FFFFFF;">深圳市南山区 8 大街道（{db["total_land_km2"]} km²）</b></span>
      <span>完成时间：<b style="color:#FFFFFF;">{esc(d["meta"]["report_date"])}</b></span>
    </div>
  </div>
  <div class="grid-4" style="gap:14px;">
    <div style="background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.22);border-radius:8px;padding:11px 14px;">
      <div style="font-size:10.5px;color:#FDE68A;font-weight:700;">交付一 · SQLite 空间数仓</div>
      <div style="font-size:14px;font-weight:700;margin:3px 0;">{db["table_count"]} 张规范表 + 5 套业务 SQL</div>
      <div style="font-size:10.5px;color:#CBD5E1;">{db["total_stores"]} 家品牌门店 · {db["total_pois"]:,} 条环境 POI · 240 网格</div>
    </div>
    <div style="background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.22);border-radius:8px;padding:11px 14px;">
      <div style="font-size:10.5px;color:#FDE68A;font-weight:700;">交付二 · 动态模型工作簿</div>
      <div style="font-size:14px;font-weight:700;margin:3px 0;">{ex["sheet_count"]}-Sheet · {ex["total_formulas"]:,} 条公式</div>
      <div style="font-size:10.5px;color:#CBD5E1;">权重实时重算分级 + 新址销量预估模拟器</div>
    </div>
    <div style="background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.22);border-radius:8px;padding:11px 14px;">
      <div style="font-size:10.5px;color:#FDE68A;font-weight:700;">交付三 · 可视化与地图</div>
      <div style="font-size:14px;font-weight:700;margin:3px 0;">5 张 300DPI 图表 + 交互地图</div>
      <div style="font-size:10.5px;color:#CBD5E1;">Folium 多图层选址地图 + 残差诊断专题图</div>
    </div>
    <div style="background:rgba(255,255,255,0.1);border:1px solid rgba(255,255,255,0.22);border-radius:8px;padding:11px 14px;">
      <div style="font-size:10.5px;color:#FDE68A;font-weight:700;">交付四 · 顾问咨询报告</div>
      <div style="font-size:14px;font-weight:700;margin:3px 0;">14 页 16:9 高清决策报告</div>
      <div style="font-size:10.5px;color:#CBD5E1;">零爬虫合规 · 100% 实测数据可复现 · 01 / 14</div>
    </div>
  </div>
</section>"""


def render_p02(d: Dict[str, Any]) -> str:
    db, macro = d["db"], d["summary"]["macro"]
    bc, pc = db["brand_counts"], db["poi_counts"]
    jd_rows = [
        ("1. 商圈扫描与竞对对标", "分片采集 4 品牌门店，按南山 8 街道与 1km 网格量化空间格局", f"瑞幸 {bc['Luckin']} vs 星巴克 {bc['Starbucks']} / Manner {bc['Manner']} / 库迪 {bc['Cotti']}（共 {db['total_stores']} 家）"),
        ("2. 合规多源数据融合", "高德分片防截断 + 七普住宅占比分配 + 30 家手工点评零爬虫采样", f"{d['cache']['cache_call_count']} 次高德缓存 + {db['total_population']:,} 人口落格 + 23 点评 / 7 高德兜底"),
        ("3. 大小位置双层建模", "1km 四维加权分级（25/30/25/20）+ 500m 缓冲区相关性与 OLS 回归", f"识别 {macro['blue_ocean_count']} 个 A 级蓝海网格；ols_30_log1p（R²=0.2167, JB p=0.4654）"),
        ("4. 工具栈闭环落地", "SQLite 数仓 ↔ Python 空间引擎 ↔ 5-Sheet 原生动态公式 Excel", f"{db['table_count']} 张表 / 5 套 SQL / {d['excel']['total_formulas']:,} 条公式零报错 / 交互地图"),
        ("5. 偏差复盘与拓店建议", "正残差 Top 3 门店拆解 + Top 5 蓝海点位推荐 + Proxy 边界声明", "科兴北门 +411.19 等归因反哺新特征；NS_G149/G163/G147 等落地策略"),
    ]
    tr_html = "".join(
        f"<tr><td><b>{esc(r[0])}</b></td><td>{esc(r[1])}</td><td>{esc(r[2])}</td></tr>" for r in jd_rows
    )
    body = f"""
<div class="grid-4">
  <div class="kpi-card"><div class="kpi-lbl">现磨咖啡竞对门店</div><div class="kpi-val">{db['total_stores']} <span style="font-size:13px;font-weight:600;">家</span></div><div class="kpi-sub">瑞幸 {bc['Luckin']} (46.7%) · 星巴克 {bc['Starbucks']} · Manner {bc['Manner']} · 库迪 {bc['Cotti']}</div></div>
  <div class="kpi-card"><div class="kpi-lbl">空间环境 POI 底座</div><div class="kpi-val">{db['total_pois']:,} <span style="font-size:13px;font-weight:600;">条</span></div><div class="kpi-sub">写字楼 {pc['office']:,} · 住宅 {pc['residential']:,} · 全量咖啡 {pc['cafe_all']:,} · 地铁 {pc['metro']}</div></div>
  <div class="kpi-card"><div class="kpi-lbl">1km 标准研究网格</div><div class="kpi-val">{macro['total_grids']} <span style="font-size:13px;font-weight:600;">格</span></div><div class="kpi-sub">覆盖 {db['total_land_km2']} km² 陆域与 {db['total_population']:,} 七普人口（S25/A48/B84/C83）</div></div>
  <div class="kpi-card gold"><div class="kpi-lbl">A 级蓝海空白网格</div><div class="kpi-val">{macro['blue_ocean_count']} <span style="font-size:13px;font-weight:600;">个</span></div><div class="kpi-sub">S/A 级中瑞幸=0 的高潜网格（S 级 0 空白），输出 Top 5 优先开店点位</div></div>
</div>
<div class="card" style="flex:1;">
  <div class="sec-title">项目交付与「选址开发（模型研究方向）」JD 五大核心职责精准映射</div>
  <table class="tbl" style="font-size:11.5px;">
    <thead><tr><th style="width:19%;">JD 核心职责</th><th style="width:41%;">本项目方法论与工程实现</th><th style="width:40%;">核心量化产出与业务价值</th></tr></thead>
    <tbody>{tr_html}</tbody>
  </table>
  <div class="card-tint" style="margin-top:auto;">
    <div style="font-size:11.5px;line-height:1.45;">
      <b>核心研究结论：</b>南山区现磨咖啡高度集聚于科技园—后海—蛇口带（S+A 级 73 格承载全区 <b>77.8%</b> 人口并聚集 <b>89.6%</b> 瑞幸门店）；
      S 级网格已实现 100% 渗透覆盖，未来加密与补盲窗口集中于 <b>{macro['blue_ocean_count']} 个 A 级蓝海网格</b>（重点在沙河 8 格、南山街道 4 格），同时需结合综合体动线与园区体量修正静态 POI 低估偏差。
    </div>
  </div>
</div>"""
    return slide_shell(2, "01 · 执行摘要", "执行摘要与 JD 五大核心职责映射", "核心指标总览与全链路业务对齐", body, "数据来源：luckin_nanshan.db、stage3_summary.json、Nanshan_Luckin_Site_Selection_Model.xlsx。")


def render_p03(d: Dict[str, Any]) -> str:
    body = f"""
<div class="split-38-62">
  <div style="display:flex;flex-direction:column;gap:9px;">
    <div class="card">
      <div class="sec-title">双层级空间建模闭环</div>
      <ul class="bullets">
        <li><b>大位置 Macro（1km × 1km 网格）：</b>解决「去哪一片区开店」。通过七普人口 Dasymetric 分配与写字楼/地铁/竞品 4 维加权评分，划分 S/A/B/C 级并筛出瑞幸 0 覆盖的 17 个 A 级蓝海网格。</li>
        <li><b>小位置 Micro（500m 欧氏缓冲区）：</b>解决「落位点周边微环境如何影响表现」。基于 EPSG:32649 精确距离计算 6 项微区位特征，以 30 家样本检验相关性与 log1p OLS 驱动，定位正残差超预期门店。</li>
      </ul>
    </div>
    <div class="card-tint">
      <div class="sec-title">统一坐标系与工程可复现规范</div>
      <ul class="bullets">
        <li><b>采集纠偏：</b>高德 GCJ-02 原始响应 → 统一纠偏为 WGS-84 (EPSG:4326) 入库。</li>
        <li><b>空间运算：</b>网格切分、陆域面积、500m 缓冲与最近地铁距离全部在 UTM 49N (EPSG:32649) 精确计算。</li>
        <li><b>工具流转：</b>SQLite 单一事实源驱动 Python 建模、300DPI 制图与 2,870 条原生公式 Excel 模拟器。</li>
      </ul>
    </div>
    <div class="card-gold">
      <div style="font-size:11px;line-height:1.4;"><b>方法论原则：</b>小样本坚持可解释简单 OLS（防黑箱过拟合），用显著正残差反向发现线下商业势能与数据盲区，驱动特征持续迭代。</div>
    </div>
  </div>
  <div class="fig-wrap">
    <img src="{d['figures']['fig00']}" alt="研究框架图"/>
    <div class="fig-cap">图 0：深圳南山区瑞幸咖啡选址开发双层级研究框架与全链路交付架构（outputs/figures/00_research_framework.png）</div>
  </div>
</div>"""
    return slide_shell(3, "02 · 研究框架", "研究框架与双层级选址方法论", "从城市网格扫描到 500m 微区位诊断", body, "图表来源：00_make_framework_diagram.py 生成之研究框架图。")


def render_p04(d: Dict[str, Any]) -> str:
    c, db, s = d["cache"], d["db"], d["samples"]
    body = f"""
<div class="grid-2" style="flex:1;">
  <div class="card">
    <div class="sec-title">1. 高德 Web Service v3 分片矩形采集</div>
    <ul class="bullets">
      <li><b>防高频区截断设计：</b>将南山陆域切分为 <b>{c["tile_count"]} 个 2km×2km</b> 矩形瓦片，逐片查询 4 品牌咖啡 + 4 类环境 POI（写字楼 <code>120201</code>、住宅 <code>120302</code>、地铁 <code>150500|150501</code>、全量咖啡 <code>050500</code>），共沉淀 <b>{c["cache_call_count"]} 次</b> JSON 缓存。</li>
      <li><b>严格去重与纠偏：</b>按 Amap <code>poi_id</code> 全局去重，剔除总部/仓库等非门店噪音，GCJ-02 转 WGS-84 并按南山边界裁切，入库 <b>{db["total_stores"]} 家</b>门店与 <b>{db["total_pois"]:,} 条</b>环境 POI。</li>
    </ul>
  </div>
  <div class="card">
    <div class="sec-title">2. 七普街道常住人口 Dasymetric 空间分配</div>
    <ul class="bullets">
      <li><b>权威总量：</b>依据《深圳市南山区第七次全国人口普查公报》，全区 8 大街道常住人口合计 <b>{db["total_population"]:,} 人</b>（南山街道 33.22 万居首，招商街道 13.20 万）。</li>
      <li><b>住宅 POI 加权落格：</b>打破行政均分假设，在街道内按各 1km 网格 <code>residential_poi_count</code> 占比分配常住人口（无住宅网格以 <code>land_area_km2</code> 兜底），精准刻画夜间与社区基本盘。</li>
    </ul>
  </div>
  <div class="card">
    <div class="sec-title">3. 30 家分层抽样瑞幸门店（严格零爬虫）</div>
    <ul class="bullets">
      <li><b>分层均衡抽样：</b>覆盖 8 大街道，按初评网格等级均衡抽取 S 级 <b>{s["grade_counts"]["S"]} 家</b>、A 级 <b>{s["grade_counts"]["A"]} 家</b>、B 级 <b>{s["grade_counts"]["B"]} 家</b>（共 {s["n_total"]} 家）。</li>
      <li><b>混合口径透明标注：</b>手工录入 <b>{s["n_dianping"]} 家大众点评</b> + <b>{s["n_amap_fallback"]} 家高德 App 兜底</b>（因新店/未收录，标注 <code>data_source='amap_fallback'</code>）；评论数跨度 <b>{s["review_min"]}–{s["review_max"]} 条</b>（中位数 {s["review_median"]}、均值 {s["review_mean"]}），评分 {s["rating_min"]}–{s["rating_max"]}。</li>
    </ul>
  </div>
  <div class="card-gold" style="justify-content:space-between;">
    <div>
      <div class="sec-title" style="color:#92400E;">4. 数据合规红线与风控机制</div>
      <ul class="bullets" style="margin-top:6px;">
        <li><b>零爬虫铁律：</b>全程严禁对大众点评或任何商户平台发起自动化抓取；所有点评热度字段均由研究者人工逐店核验录入 <code>dianping_samples.csv</code>。</li>
        <li><b>密钥与测试隔离：</b><code>.env</code> 严格 gitignore 隔离；生产目录零合成数据，10 项 <code>pytest</code> 自动化测试全部在临时沙箱验证通过。</li>
        <li><b>边界透传预警：</b>回归分析显式设置 <code>ols_23_dianping</code> 与 <code>is_amap_fallback</code> 哑变量敏感性对照，避免混合口径误导业务决策。</li>
      </ul>
    </div>
    <div style="font-size:10.5px;color:#78350F;font-weight:700;">✓ 合规检查：0 爬虫脚本 · 0 密钥泄漏 · 100% 原始 JSON 缓存可溯源</div>
  </div>
</div>"""
    return slide_shell(4, "03 · 数据底座", "合规多源数据底座与零爬虫工程规范", "高德分片 × 七普分配 × 30 家手工采样", body, "数据来源：data/raw/cache (640 JSON)、nanshan_subdistricts_census7.csv、dianping_samples.csv。")


def render_p05(d: Dict[str, Any]) -> str:
    rows_html = ""
    for r in d["db"]["subdistricts"]:
        lk_per10k = f"{r['luckin_per_10k_pop']:.2f}"
        rows_html += (
            f"<tr><td><b>{esc(r['subdistrict_cn'])}</b></td><td class='num'>{r['population']:,}</td>"
            f"<td class='num'>{r['total_brand_stores']}</td><td class='num'><b>{r['luckin_stores']}</b></td>"
            f"<td class='num'>{r['starbucks_stores']}</td><td class='num'>{r['manner_stores']}</td>"
            f"<td class='num'>{r['cotti_stores']}</td><td class='num'>{r['luckin_share_pct']:.1f}%</td>"
            f"<td class='num'>{lk_per10k}</td></tr>"
        )
    db = d["db"]
    bc = db["brand_counts"]
    rows_html += (
        f"<tr class='hl'><td>南山全区合计</td><td class='num'>{db['total_population']:,}</td>"
        f"<td class='num'>{db['total_stores']}</td><td class='num'>{bc['Luckin']}</td>"
        f"<td class='num'>{bc['Starbucks']}</td><td class='num'>{bc['Manner']}</td>"
        f"<td class='num'>{bc['Cotti']}</td><td class='num'>{100*bc['Luckin']/db['total_stores']:.1f}%</td>"
        f"<td class='num'>{10000*bc['Luckin']/db['total_population']:.2f}</td></tr>"
    )
    body = f"""
<div class="card">
  <div class="sec-title">南山 8 大街道 4 品牌现磨咖啡门店分布与人口渗透率（SQL Q1 实测输出）</div>
  <table class="tbl">
    <thead><tr><th>街道名称</th><th class="num">七普人口</th><th class="num">4品牌合计</th><th class="num">瑞幸</th><th class="num">星巴克</th><th class="num">Manner</th><th class="num">库迪</th><th class="num">瑞幸份额</th><th class="num">万人瑞幸数</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
<div class="grid-4">
  <div class="card-tint"><div style="font-size:12px;font-weight:700;color:#0022AB;">瑞幸 · {bc['Luckin']} 家 (46.7%)</div><div style="font-size:11px;line-height:1.4;">科技园带（南头 43、西丽 33、粤海 31）高密快取卡位，且在桃源大学城夺得 <b>66.7%</b> 绝对份额。</div></div>
  <div class="card"><div style="font-size:12px;font-weight:700;color:#047857;">星巴克 · {bc['Starbucks']} 家 (26.9%)</div><div style="font-size:11px;line-height:1.4;">重仓粤海（27 家）及南山/南头核心商圈，聚焦大店第三空间与高客单商务社交。</div></div>
  <div class="card"><div style="font-size:12px;font-weight:700;color:#92400E;">Manner · {bc['Manner']} 家 (15.5%)</div><div style="font-size:11px;line-height:1.4;">高度锚定南头（17）、粤海（15）及招商（10）优质写字楼与滨海商业体，渗透极精挑。</div></div>
  <div class="card"><div style="font-size:12px;font-weight:700;color:#B91C1C;">库迪 · {bc['Cotti']} 家 (10.9%)</div><div style="font-size:11px;line-height:1.4;">主打南头（11）、西丽（10）与南山（8）平价跟随策略，但在粤海/招商核心密度显著弱于瑞幸。</div></div>
</div>"""
    return slide_shell(5, "04 · 竞争格局", "南山 8 街道咖啡竞争格局与品牌错位定位", "413 家连锁门店分街道与分品牌交叉剖析", body, "数据来源：luckin_nanshan.db 执行 sql/02_exploratory_queries.sql (Q1) 查询结果。")


def render_p06(d: Dict[str, Any]) -> str:
    grade_rows = ""
    tier_desc = {"S": "Top 10% 核心高潜", "A": "70–90% 重点潜力", "B": "35–70% 一般培育", "C": "Bottom 35% 低密远郊"}
    for g in d["summary"]["macro"]["grade_summary"]:
        hl = " class='hl'" if g["grade"] in ("S", "A") else ""
        grade_rows += (
            f"<tr{hl}><td><b>{g['grade']} 级</b></td><td>{tier_desc[g['grade']]}</td>"
            f"<td class='num'>{g['grid_count']}</td><td class='num'>{g['total_est_pop']/10000:.1f}万</td>"
            f"<td class='num'>{g['total_luckin_stores']}</td><td class='num'>{g['total_competitor_stores']}</td>"
            f"<td class='num'>{g['avg_total_score']:.4f}</td><td class='num'><b>{g['luckin_gap_grids']}</b></td></tr>"
        )
    body = f"""
<div class="split-42-58">
  <div style="display:flex;flex-direction:column;gap:9px;">
    <div class="card">
      <div class="sec-title">1km 网格四维加权评分体系</div>
      <div style="font-size:11px;color:#475569;line-height:1.45;">
        先对 4 项因子作 Min-Max 归一化，再按以下默认权重合成总分，依据百分位切分为 S/A/B/C 四级（可在 Excel Sheet 1 实时调整权重并重算）：
      </div>
      <div class="grid-2" style="gap:6px;">
        <div class="card-tint" style="padding:6px 9px;"><b>写字楼 POI · 30%</b><br/><span style="font-size:10px;color:#475569;">即买刚需与工作日订单主力</span></div>
        <div class="card-tint" style="padding:6px 9px;"><b>常住人口密度 · 25%</b><br/><span style="font-size:10px;color:#475569;">七普住宅占比分配基本盘</span></div>
        <div class="card-tint" style="padding:6px 9px;"><b>地铁可达性 · 25%</b><br/><span style="font-size:10px;color:#475569;">1/(1+最近地铁m/500) 衰减</span></div>
        <div class="card-tint" style="padding:6px 9px;"><b>竞品门店密度 · 20%</b><br/><span style="font-size:10px;color:#475569;">市场教育度与成熟商圈信号</span></div>
      </div>
    </div>
    <div class="card" style="flex:1;">
      <div class="sec-title">240 个 1km 网格分级统计汇总</div>
      <table class="tbl" style="font-size:10.5px;">
        <thead><tr><th>分级</th><th>分层口径</th><th class="num">格数</th><th class="num">人口</th><th class="num">瑞幸</th><th class="num">竞品</th><th class="num">均分</th><th class="num">蓝海</th></tr></thead>
        <tbody>{grade_rows}</tbody>
      </table>
      <div style="font-size:10.5px;color:#475569;margin-top:auto;">
        注：总分区分度显著（S 级均分 0.5603 vs C 级 0.0427）；C 级含部分生态山地与海岛边缘网格。
      </div>
    </div>
  </div>
  <div class="fig-wrap">
    <img src="{d['figures']['fig01']}" alt="网格分级与竞争格局图"/>
    <div class="fig-cap">图 1：南山区 1km 网格分级与四品牌门店空间格局（outputs/figures/01_nanshan_grid_competition.png）</div>
  </div>
</div>"""
    return slide_shell(6, "05 · 大位置模型", "大位置 1km 网格分级模型与空间热力格局", "四维评分权重设计及 240 格 S/A/B/C 分层结果", body, "数据来源：stage3_summary.json、grids_1km & grid_scores 表（EPSG:32649）。")


def render_p07(d: Dict[str, Any]) -> str:
    gs = {g["grade"]: g for g in d["summary"]["macro"]["grade_summary"]}
    sa_pop = gs["S"]["total_est_pop"] + gs["A"]["total_est_pop"]
    sa_lk = gs["S"]["total_luckin_stores"] + gs["A"]["total_luckin_stores"]
    tot_pop = d["db"]["total_population"]
    tot_lk = d["db"]["brand_counts"]["Luckin"]
    sub_chips = " · ".join(f"{k} <b>{v}</b> 格" for k, v in d["blue_ocean"]["by_subdistrict"].items())
    top5_rows = ""
    for g in d["blue_ocean"]["top5"]:
        top5_rows += (
            f"<tr><td class='ctr'><b>#{g['rank']}</b></td><td><b>{g['grid_id']}</b></td>"
            f"<td>{g['subdistrict_cn']}</td><td class='num'>{g['total_score']:.4f}</td>"
            f"<td class='num'>{g['est_population']:,.0f}</td><td class='num'>{g['office_poi_count']}</td>"
            f"<td class='num'>{g['nearest_metro_m']:.0f}m</td><td class='num'>{g['competitor_count']}</td></tr>"
        )
    body = f"""
<div class="split-42-58">
  <div style="display:flex;flex-direction:column;gap:9px;">
    <div class="card-navy">
      <div style="font-size:12px;font-weight:700;color:#FDE68A;">模型有效性校验：实有门店高度聚集于 S / A 级网格</div>
      <div style="font-size:11.5px;line-height:1.45;">
        • <b>S 级 25 格</b>（占陆域 12.3%）承载 39.8% 人口并聚集 <b>96 家瑞幸（49.7%）</b>，每十万人密度达 <b>{gs['S']['luckin_per_100k_pop']} 家</b>，且 0 个空白网格。<br/>
        • <b>S+A 合计 73 格</b>（占格数 30.4%）覆盖全区 <b>{100*sa_pop/tot_pop:.1f}%</b> 人口、命中 <b>{sa_lk}/{tot_lk} 家瑞幸（{100*sa_lk/tot_lk:.1f}%）</b>，证明宏观测评体系具备强落位解释力。
      </div>
    </div>
    <div class="card">
      <div class="sec-title">蓝海缺口筛选（S/A 级且 瑞幸=0）</div>
      <div style="font-size:11px;line-height:1.42;">
        全区共筛出 <b>17 个 A 级蓝海网格</b>，街道分布：{sub_chips}。南山与沙河街道合计占 12 格（70.6%），为下一阶段拓店核心腹地。
      </div>
      <table class="tbl" style="font-size:10.5px;">
        <thead><tr><th class="ctr">排名</th><th>网格</th><th>街道</th><th class="num">得分</th><th class="num">人口</th><th class="num">办公</th><th class="num">地铁</th><th class="num">竞品</th></tr></thead>
        <tbody>{top5_rows}</tbody>
      </table>
    </div>
  </div>
  <div class="fig-wrap">
    <img src="{d['figures']['fig02']}" alt="蓝海候选网格图"/>
    <div class="fig-cap">图 2：17 个 A 级蓝海缺口网格分布与 Top 5 候选推荐点位（outputs/figures/02_blue_ocean_candidates.png）</div>
  </div>
</div>"""
    return slide_shell(7, "06 · 验证与蓝海", "实有门店分布验证与 A 级蓝海缺口筛选", "89.6% 瑞幸落位 S/A 级验证模型有效性并锁定 17 个空白格", body, "数据来源：sql/02_exploratory_queries.sql (Q2/Q3) 与 stage3_blue_ocean_candidates.csv。")
