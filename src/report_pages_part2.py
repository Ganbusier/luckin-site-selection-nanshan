"""Pages 08-14 builders for the 14-page Luckin Coffee Nanshan consulting PDF report."""

from __future__ import annotations

from typing import Any, Dict

from report_data import FEATURE_LABELS_CN
from report_styles import esc, slide_shell


def render_p08(d: Dict[str, Any]) -> str:
    corrs = d["summary"]["micro"]["correlations"]
    corr_rows = ""
    for col in d["summary"]["micro"]["feature_columns"]:
        c = corrs[col]
        corr_rows += (
            f"<tr><td><b>{esc(FEATURE_LABELS_CN[col])}</b></td>"
            f"<td class='num'>{c['pearson_raw_r']:+.4f}</td>"
            f"<td class='num'>{c['pearson_log1p_r']:+.4f}</td>"
            f"<td class='num'>{c['spearman_rho']:+.4f}</td>"
            f"<td class='num'>{c['spearman_p']:.3f}</td></tr>"
        )
    body = f"""
<div class="split-42-58">
  <div style="display:flex;flex-direction:column;gap:9px;">
    <div class="card">
      <div class="sec-title">小位置 500m 欧氏缓冲区特征（EPSG:32649）</div>
      <div style="font-size:11px;color:#475569;line-height:1.45;">
        以 30 家抽样门店 WGS-84 坐标投影至 UTM 49N，精确统计 500m 半径内 6 项微区位环境特征，并检验其与点评热度（偏度 {d['summary']['micro']['review_skewness']:.2f}）的单变量相关性：
      </div>
      <table class="tbl" style="font-size:10.5px;">
        <thead><tr><th>500m 特征</th><th class="num">Pearson r</th><th class="num">r(log1p)</th><th class="num">Spearman ρ</th><th class="num">ρ p值</th></tr></thead>
        <tbody>{corr_rows}</tbody>
      </table>
    </div>
    <div class="card-tint" style="flex:1;">
      <div class="sec-title">相关性核心发现与多重共线性诊断</div>
      <ul class="bullets">
        <li><b>交通与集聚信号方向一致：</b>距地铁越近（<code>nearest_metro_m</code> ρ=-0.2968）及周边同品牌越多（<code>luckin_500m</code> raw r=+0.2986），门店热度越高，印证高通勤与高活跃商圈正效应。</li>
        <li><b>单变量均未达 p&lt;0.05：</b>最小 p 值约 0.11，说明单一静态 POI 计数无法独立决定单店表现，且 500m 写字楼、地铁与同品牌门店存在明显空间共线性（如科技园片区三者同高）。</li>
      </ul>
    </div>
  </div>
  <div class="fig-wrap">
    <img src="{d['figures']['fig03']}" alt="微区位相关性与OLS拟合图"/>
    <div class="fig-cap">图 3：500m 微区位特征相关矩阵、主模型拟合与口径敏感性检验（outputs/figures/03_micro_correlation_ols.png）</div>
  </div>
</div>"""
    return slide_shell(8, "07 · 小位置特征", "小位置 500m 缓冲区特征工程与相关性分析", "6 项精确空间特征设计与单变量方向校验", body, "数据来源：stage3_summary.json、stage3_store_features.csv（30 家门店 500m 缓冲区）。")


def render_p09(d: Dict[str, Any]) -> str:
    models = d["summary"]["micro"]["models"]
    order = [
        ("ols_30_log1p", "主模型 · n=30 log1p"),
        ("ols_30_raw", "对照 · n=30 原始值"),
        ("ols_23_dianping_raw", "纯点评 · n=23 原始值"),
        ("ols_23_dianping_log1p", "纯点评 · n=23 log1p"),
        ("ols_30_dummy_raw", "含回退哑变量 · 原始值"),
        ("ols_30_dummy_log1p", "含回退哑变量 · log1p"),
    ]
    m_rows = ""
    for key, label in order:
        m = models[key]
        hl = " class='hl'" if key == "ols_30_log1p" else ""
        note = "选定主模型" if key == "ols_30_log1p" else ("哑变量 p=0.0288" if key == "ols_30_dummy_log1p" else "-")
        m_rows += (
            f"<tr{hl}><td>{esc(label)}</td><td class='num'>{m['n_obs']}</td>"
            f"<td class='num'>{m['r_squared']:.4f}</td><td class='num'>{m['adj_r_squared']:.4f}</td>"
            f"<td class='num'>{m['resid_jarque_bera_p']:.4f}</td><td class='num'>{m['mae_reviews']:.2f}</td>"
            f"<td class='num'>{m['rmse_reviews']:.2f}</td><td>{note}</td></tr>"
        )
    c_rows = ""
    for k, v in models["ols_30_log1p"]["coefficients"].items():
        lbl = "截距 const" if k == "const" else FEATURE_LABELS_CN[k]
        c_rows += (
            f"<tr><td>{esc(lbl)}</td><td class='num'>{v['coef']:+.4f}</td>"
            f"<td class='num'>{v['std_err']:.4f}</td><td class='num'>{v['t_stat']:+.2f}</td>"
            f"<td class='num'>{v['p_value']:.4f}</td></tr>"
        )
    dum = models["ols_30_dummy_log1p"]["coefficients"]["is_amap_fallback"]
    body = f"""
<div class="card">
  <div class="sec-title">6 组 OLS 回归与样本口径敏感性检验（因变量：评论数 Proxy）</div>
  <table class="tbl" style="font-size:10.5px;">
    <thead><tr><th>模型配置</th><th class="num">样本数</th><th class="num">R²</th><th class="num">Adj-R²</th><th class="num">残差 JB p</th><th class="num">MAE (条)</th><th class="num">RMSE (条)</th><th>关键结论</th></tr></thead>
    <tbody>{m_rows}</tbody>
  </table>
</div>
<div class="grid-2" style="flex:1;">
  <div class="card">
    <div class="sec-title">主模型 <code>ols_30_log1p</code> 参数明细（F p=0.4139）</div>
    <table class="tbl" style="font-size:10.5px;">
      <thead><tr><th>变量</th><th class="num">系数 β</th><th class="num">标准误</th><th class="num">t 值</th><th class="num">p 值</th></tr></thead>
      <tbody>{c_rows}</tbody>
    </table>
  </div>
  <div class="card-tint" style="justify-content:space-between;">
    <div>
      <div class="sec-title">为什么 n=30 坚持简单 <code>ols_30_log1p</code> 而非复杂模型？</div>
      <ul class="bullets" style="margin-top:6px;">
        <li><b>统计稳健与防过拟合：</b>30 条样本仅支撑 6 个基础特征（样本/特征比 5:1）；若强行引入高阶交叉项或黑箱树模型极易过拟合噪音。</li>
        <li><b>对数变换修复偏态与负预测：</b>点评数偏度达 2.61，原始 OLS 残差严重非正态（JB p=0.0002）；<code>log1p</code> 使 JB p 升至 <b>0.4654</b>、MAE 降至 <b>61.58 条</b>，且 <code>expm1()</code> 保证预测恒正。</li>
        <li><b>敏感性控制 vs 业务外推分离：</b>加入 <code>is_amap_fallback</code> 后 R² 升至 <b>0.3727</b>（系数 <b>{dum['coef']:.4f}</b>, p=<b>{dum['p_value']:.4f}</b>），精准剥离高德兜底样本的系统性低估，但新址模拟器采用无哑变量主模型以面向大众点评同口径热度预测。</li>
      </ul>
    </div>
  </div>
</div>"""
    return slide_shell(9, "08 · 回归与检验", "门店销量 Proxy OLS 回归与敏感性检验", "主模型选型依据与混合样本口径稳健性验证", body, "数据来源：stage3_summary.json（statsmodels OLS 全量输出）。")


def render_p10(d: Dict[str, Any]) -> str:
    top3 = d["summary"]["micro"]["top3_residual_stores"]
    notes = [
        ("超级园区高粘性通勤主入口", "500m 内虽有 8 家瑞幸、2 家竞品仍跑出 517 条评论（4.9× 预测）。单园区数万高密度 IT 客流及老店口碑累积未被静态写字楼个数捕获。"),
        ("标杆商业综合体双峰强转化", "评分 4.4 全样本最高，距地铁 166m 且同品牌仅 1 家。综合体自带工作日+周末双峰目的性客流，弥补周边办公 POI 仅 7 个的假象。"),
        ("核心枢纽高曝光与快取效率", "紧邻高新园地铁（68m, 13 口）与 67 栋写字楼，即便面临 6 家竞品分流仍达 275 条（3.5× 预测），彰显大商业动线首排可见度价值。"),
    ]
    cards_html = ""
    for st, (tag, desc) in zip(top3, notes):
        short_nm = st["store_name"].replace("瑞幸咖啡", "").strip("()")
        cards_html += (
            f"<div class='card' style='padding:8px 11px;gap:4px;'>"
            f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
            f"<b style='font-size:12px;color:#0022AB;'>{esc(short_nm)}</b>"
            f"<span class='badge b-gold'>残差 +{st['residual_reviews']:.2f}</span></div>"
            f"<div style='font-size:10.5px;color:#475569;'>{esc(st['subdistrict_cn'])} · {st['prelim_grade']}级 · {esc(st['store_scene_note'])} | 实测 <b>{st['dianping_review_count']}</b> vs 预测 <b>{st['predicted_reviews']:.2f}</b></div>"
            f"<div style='font-size:10.5px;line-height:1.38;'><b>{tag}：</b>{desc}</div></div>"
        )
    body = f"""
<div class="split-58-42">
  <div class="fig-wrap">
    <img src="{d['figures']['fig04']}" alt="正残差Top3诊断图"/>
    <div class="fig-cap">图 4：OLS 正残差 Top 3 超预期门店定位与微区位特征拆解（outputs/figures/04_residual_top3_diagnosis.png）</div>
  </div>
  <div style="display:flex;flex-direction:column;gap:8px;">
    {cards_html}
    <div class="card-navy" style="margin-top:auto;padding:9px 12px;">
      <div style="font-size:11.5px;font-weight:700;color:#FDE68A;">偏差反哺下一阶段特征工程建议</div>
      <div style="font-size:10.5px;line-height:1.4;">
        ① 补充<b>门店开业时长（月）</b>剥离评论长尾累积；② 将写字楼/园区<b>建筑面积与入驻人数</b>替代简单计数；③ 量化<b>地铁出入口首排动线可见度</b>与综合体等级。
      </div>
    </div>
  </div>
</div>"""
    return slide_shell(10, "09 · 偏差复盘", "偏差复盘：正残差 Top 3 门店深度归因", "识别模型未捕获的园区势能与综合体动线红利", body, "数据来源：stage3_residual_top3.csv 与 sql/02_exploratory_queries.sql (Q4)。")


def render_p11(d: Dict[str, Any]) -> str:
    strats = {
        "NS_G149": ("社区+办公复合快取店", "南山街道南油/大新交界高密居住（64 住宅/4.91 万人），仅 1 竞品；选临主干道社区商业首层，兼顾早高峰通勤与午后外送。"),
        "NS_G163": ("纯空白高密居住外送店", "全区第 2 高人口空白格（5.91 万人/77 住宅/0 竞品）；地铁 646m 偏远，宜低租金小面积「快取+外送」切入，抢占独享心智。"),
        "NS_G147": ("前海地铁枢纽办公快取店", "前海辐射高办公（34 写字楼）+10 地铁口（199.5m），0 竞品且模拟器预估热度 129.40；优先锁定地铁接驳口或写字楼大堂。"),
        "NS_G101": ("华侨城高写字楼精品档口", "沙河街道 31 栋写字楼密集区，现有 11 咖啡 POI（2 家连锁竞品）验证需求；选写字楼首层或园区内街差异化快取切入。"),
        "NS_G103": ("南头地铁 204m 社区补点", "5 地铁口（203.5m）成熟居住片区，已有 2 竞品但瑞幸缺位；严控铺位租金与曝光面，避开竞品同侧直面肉搏。"),
    }
    rows_html = ""
    strat_cards = ""
    for g in d["blue_ocean"]["top5"]:
        gid = g["grid_id"]
        fmt, txt = strats[gid]
        rows_html += (
            f"<tr><td class='ctr'><b>#{g['rank']}</b></td><td><b>{gid}</b></td><td>{g['subdistrict_cn']}</td>"
            f"<td class='num'><b>{g['total_score']:.4f}</b></td><td class='num'>{g['est_population']:,.0f}</td>"
            f"<td class='num'>{g['office_poi_count']}</td><td class='num'>{g['residential_poi_count']}</td>"
            f"<td class='num'>{g['metro_count']}</td><td class='num'>{g['nearest_metro_m']:.1f}m</td>"
            f"<td class='num'>{g['competitor_count']}</td><td class='num'>{g['all_cafe_pois']}</td>"
            f"<td><span class='badge b-blue'>{fmt}</span></td></tr>"
        )
        strat_cards += f"<div class='card' style='padding:8px 11px;'><div style='font-size:11.5px;font-weight:700;color:#0022AB;'>#{g['rank']} {gid} · {g['subdistrict_cn']}（{fmt}）</div><div style='font-size:10.5px;line-height:1.4;color:#334155;'>{txt}</div></div>"
    body = f"""
<div class="card">
  <div class="sec-title">Top 5 A 级蓝海推荐开店网格全指标对比（S/A 级中 瑞幸=0 按总分降序）</div>
  <table class="tbl" style="font-size:10.5px;">
    <thead><tr><th class="ctr">排序</th><th>网格ID</th><th>街道</th><th class="num">总分</th><th class="num">估计人口</th><th class="num">写字楼</th><th class="num">住宅</th><th class="num">地铁口</th><th class="num">最近地铁</th><th class="num">连锁竞品</th><th class="num">全量咖啡</th><th>推荐店型</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</div>
<div class="grid-3" style="gap:9px;flex:1;">{strat_cards}
  <div class="card-gold" style="padding:8px 11px;justify-content:center;">
    <div style="font-size:11.5px;font-weight:700;color:#92400E;">选址落地踏勘核验清单</div>
    <div style="font-size:10.5px;line-height:1.42;color:#78350F;">
      ① 核验 500m 实测步行可达性（剔除主干道/园区围墙阻隔）；② 评估写字楼实际入驻率与租金坪效；③ 结合 Sheet 5 输入实测 500m POI 复算预估热度并检查外推边界。
    </div>
  </div>
</div>"""
    return slide_shell(11, "10 · 选址建议", "Top 5 蓝海推荐开店位置与落地策略", "基于潜力得分、竞品空位与场景匹配的精准拓店方案", body, "数据来源：stage3_summary.json、stage3_blue_ocean_candidates.csv (Top 5)。")


def render_p12(d: Dict[str, Any]) -> str:
    ex, sim, db = d["excel"], d["simulator_demo"], d["db"]
    sheet_rows = "".join(
        f"<tr><td>{esc(s['name'])}</td><td class='num'><b>{s['formulas']:,}</b></td></tr>" for s in ex["sheets"]
    )
    body = f"""
<div class="grid-3" style="flex:1;">
  <div class="card">
    <div class="sec-title">1. SQLite 数仓与 5 套业务 SQL</div>
    <div style="font-size:11px;line-height:1.45;color:#334155;">
      <code>luckin_nanshan.db</code> 规范存储 <b>{db['table_count']} 张表</b>（<code>subdistricts</code>, <code>grids_1km</code>, <code>pois_raw</code>, <code>coffee_stores</code>, <code>grid_scores</code>, <code>dianping_samples</code>, <code>store_buffer_features</code>），支撑可复用业务 SQL 即席查询：
    </div>
    <ul class="bullets">
      <li><b>Q1 街道格局：</b>8 街道 4 品牌份额与密度。</li>
      <li><b>Q2 分级校验：</b>S/A/B/C 人口与覆盖率。</li>
      <li><b>Q3 蓝海筛选：</b>S/A 且 瑞幸=0 排序清单。</li>
      <li><b>Q4 偏差诊断：</b>OLS 正负残差 Top 门店。</li>
      <li><b>Q5 候选环境：</b>蓝海网格 4 类 POI 明细。</li>
    </ul>
    <div class="card-tint" style="margin-top:auto;font-size:10.5px;">
      <b>交互式地图：</b>已输出 <code>{esc(d['map_filename'])}</code>，支持街道边界、网格分层、门店点位与 Top 5 蓝海联动钻取。
    </div>
  </div>
  <div class="card">
    <div class="sec-title">2. {ex['sheet_count']}-Sheet 动态公式 Excel</div>
    <div style="font-size:11px;color:#334155;line-height:1.42;">
      工作簿共嵌入 <b>{ex['total_formulas']:,} 条原生 Excel 公式</b>（<code>SUMPRODUCT</code> / <code>PERCENTRANK.INC</code> / <code>SUMIFS</code> / <code>INDEX-MATCH</code>），零报错且脱离 Python 即可实时重算：
    </div>
    <table class="tbl" style="font-size:10.5px;">
      <thead><tr><th>Sheet 名称</th><th class="num">公式数</th></tr></thead>
      <tbody>{sheet_rows}<tr class='hl'><td>全工作簿合计</td><td class='num'>{ex['total_formulas']:,}</td></tr></tbody>
    </table>
    <div style="font-size:10.5px;color:#475569;margin-top:auto;">区域开发团队可直接在 Sheet 1 修改权重或阈值，全区 240 格 S/A/B/C 自动联动刷新。</div>
  </div>
  <div class="card-navy" style="justify-content:space-between;">
    <div>
      <div style="font-size:13px;font-weight:700;color:#FDE68A;">3. Sheet 5 新址预估模拟器实战</div>
      <div style="font-size:11px;color:#DBEAFE;margin-top:4px;line-height:1.45;">
        默认预填蓝海 #3 <b>{sim['grid_id']}（{sim['subdistrict_cn']}）</b> 周边实测参数，公式联动 Sheet 1 <code>ols_30_log1p</code> 系数：
      </div>
      <div style="background:rgba(255,255,255,0.12);border-radius:6px;padding:8px 10px;margin-top:8px;font-size:11px;line-height:1.55;">
        写字楼 = <b>{sim['office_poi_count']}</b> · 住宅 = <b>{sim['residential_poi_count']}</b> · 地铁口 = <b>{sim['metro_count']}</b><br/>
        最近地铁 = <b>{sim['nearest_metro_m']}m</b> · 竞品 = <b>{sim['competitor_count']}</b> · 同品牌 = <b>0</b>
      </div>
    </div>
    <div style="background:#FFFFFF;color:#0F172A;border-radius:8px;padding:10px 12px;">
      <div style="font-size:10.5px;color:#64748B;">模拟器实时公式输出（<code>expm1({sim['log_pred']})</code>）</div>
      <div style="font-size:26px;font-weight:800;color:#0022AB;">{sim['pred_reviews']:.2f} <span style="font-size:13px;">条预测评论热度</span></div>
      <div style="font-size:10.5px;color:#475569;">远超 30 家样本中位数（{d['samples']['review_median']:.0f} 条），同时内置样本 Min–Max 外推边界告警条。</div>
    </div>
  </div>
</div>"""
    return slide_shell(12, "11 · 工具闭环", "工具栈闭环与区域拓展团队赋能", "SQLite 数仓 × 2,870 条公式 Excel × 新址模拟器", body, "数据来源：sql/02_exploratory_queries.sql、Nanshan_Luckin_Site_Selection_Model.xlsx。")


def render_p13(d: Dict[str, Any]) -> str:
    c = d["cache"]
    hi_str = "、".join(f"{x['file'].replace('.json','')}({x['count']})" for x in c["high_count_files"][:4])
    t31_cafe = c["tile_031"].get("env_cafe_all", 0)
    t38_off = c["tile_038"].get("env_office", 0)
    risks = [
        ("1. 评论数 Proxy ≠ 真实日均杯量", "大众点评与高德评论数为累计曝光和打卡热度代理指标，受促销活动、消费人群点评习惯影响，无法直接等同于门店营收或日均杯量，需作为相对排序参考。"),
        ("2. 店龄长尾与右偏分布偏差", f"30 家样本评论数分布呈显著右偏（偏度 {d['summary']['micro']['review_skewness']:.2f}，范围 {d['samples']['review_min']}–{d['samples']['review_max']} 条）。老店长期累积放大正残差，新店天然处于评论冷启动低位。"),
        ("3. 混合数据源口径差异（is_amap_fallback）", f"30 家样本中 {d['samples']['n_amap_fallback']} 家因点评未收录采用高德兜底；敏感性模型显示其对数热度显著偏低（coef={d['summary']['micro']['models']['ols_30_dummy_log1p']['coefficients']['is_amap_fallback']['coef']:.4f}, p=0.0288），解读时须剥离口径影响。"),
        ("4. 高德 API 高密核心分片返回上限", f"80 格 2km×2km 分片中，核心商务区出现高位返回（如 {hi_str}，且 tile_038 写字楼 {t38_off}、tile_031 全量咖啡 {t31_cafe} 恰为 25 倍数），高密度区块存在 API 单域返回上限截断风险。"),
        ("5. 行政边界近似与商业约束缺失", "公开 DataV 区界与基于街道办锚点/文本提示辅助的 Voronoi 街道划分存在边界微差；当前模型尚未接入物业租金、工程水电条件及 15 分钟外卖骑行等时圈。"),
    ]
    cards = "".join(
        f"<div class='card-gold'><div style='font-size:12px;font-weight:700;color:#92400E;'>{esc(t)}</div><div style='font-size:11px;line-height:1.45;color:#1E293B;'>{esc(b)}</div></div>"
        for t, b in risks
    )
    body = f"<div style='display:flex;flex-direction:column;gap:9px;flex:1;'>{cards}</div>"
    return slide_shell(13, "12 · 边界与风控", "数据边界、Proxy 局限与模型风控声明", "秉持审慎科学原则，显式披露当前阶段方法局限与使用边界", body, "核查依据：data/raw/cache/ 原始 JSON 统计、stage3_summary.json 敏感性检验。")


def render_p14(d: Dict[str, Any]) -> str:
    body = """
<div class="grid-3" style="flex:1;">
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;"><span class="badge b-blue">M1 · 第 1 个月</span><b style="font-size:11px;color:#64748B;">真实业务数据回灌</b></div>
    <div class="sec-title">用真实经营指标替换代理变量</div>
    <ul class="bullets">
      <li><b>因变量升级：</b>对接企业内部门店日均杯量、客单价、新老客占比与外卖订单比例，彻底消除评论数 Proxy 与 <code>amap_fallback</code> 口径偏差。</li>
      <li><b>控制门店生命周期：</b>引入开业月数与爬坡曲线，剥离老店累积效应，让微区位特征更纯净地解释门店稳态产出。</li>
    </ul>
  </div>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;"><span class="badge b-gold">M2 · 第 2 个月</span><b style="font-size:11px;color:#64748B;">空间精细化与模型重训</b></div>
    <div class="sec-title">加密分片与接入租金/外卖约束</div>
    <ul class="bullets">
      <li><b>1km/500m 二次加密采集：</b>对 Tile 38/50/51 等超密商务区自动拆分为 500m 子瓦片，消除高德分页上限截断。</li>
      <li><b>高阶特征与财务约束：</b>纳入写字楼甲级体量、15 分钟骑行等时圈、商铺租金/坪效及铺位可见度评分，定期月度重训权重与多模型交叉验证。</li>
    </ul>
  </div>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;"><span class="badge b-green">M3 · 第 3 个月起</span><b style="font-size:11px;color:#64748B;">区域选址 SOP 常态化</b></div>
    <div class="sec-title">建立月度滚动拓店决策闭环</div>
    <ul class="bullets">
      <li><b>标准化拓店流：</b>每月自动更新高德新开业竞品 → Excel 重算南山 240 格 S/A 蓝海 → 拓展团队持模拟器踏勘 → 投委会 ROI 测算。</li>
      <li><b>3 个月后验复盘：</b>新店开业满 90 天自动对比预测与实测杯量残差，形成「模型扫描—现场修正—算法反哺」飞轮。</li>
    </ul>
  </div>
</div>
<div class="card-navy" style="flex-direction:row;justify-content:space-between;align-items:center;padding:12px 18px;">
  <div style="max-width:860px;">
    <div style="font-size:13px;font-weight:700;color:#FDE68A;">总结：从「单次分析报告」到「可复用、可调参、可迭代的商业选址系统」</div>
    <div style="font-size:11px;color:#E2E8F0;margin-top:3px;">本项目以 100% 零爬虫合规数据交付完整 SQLite 数仓、2,870 条原生公式 Excel 模拟器与 14 页全链路研究报告，可直接服务一线城市核心商圈加密与蓝海补盲决策。</div>
  </div>
  <div style="text-align:right;font-size:11.5px;color:#FFFFFF;"><b>甘灏华 Forrest</b><br/><span style="color:#CBD5E1;">2026年12月 · 感谢审阅</span></div>
</div>"""
    return slide_shell(14, "13 · 迭代路线图", "方法论月度滚动迭代路线图与业务落地闭环", "从公开代理 MVP 演进至企业级智能化选址引擎", body, "汇报完毕 · 全流程代码与产物均已通过自动化校验与数据溯源检查。")
