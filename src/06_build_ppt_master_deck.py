"""Build the 17-page native editable Luckin Nanshan PPTX deck via ppt-master."""

from __future__ import annotations

import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR / "src") not in sys.path:
    sys.path.insert(0, str(ROOT_DIR / "src"))

from ppt_master_slides_p01_p06 import render_p01_p06
from ppt_master_slides_p07_p12 import render_p07_p12
from ppt_master_slides_p13_p17 import render_p13_p17
from ppt_master_svg_helpers import PPT_PY, SKILL_DIR
from report_data import load_report_data

PROJECT_DIR = ROOT_DIR / "outputs" / "ppt_master" / "luckin_nanshan_17p"
ASSETS_DIR = ROOT_DIR / "outputs" / "ppt_master" / "assets"
REPORT_DIR = ROOT_DIR / "outputs" / "report"

OMML_FORMULAS = [
    r"S_{\mathrm{total}} = 0.30\,\tilde{O} + 0.25\,\tilde{P} + 0.25\,\tilde{M} + 0.20\,\tilde{C}",
    r"\ln(1 + Y_i) = \beta_0 + \sum_{k=1}^{6} \beta_k X_{ik} + \varepsilon_i",
]


def verify_omml_expressions() -> None:
    """Validate every OMML LaTeX expression compiles cleanly with ppt-master."""
    code = (
        f"import sys; sys.path.insert(0, {str(SKILL_DIR / 'scripts')!r}); "
        "from svg_to_pptx.native_objects import formula_compiler as fc; "
        f"exprs = {OMML_FORMULAS!r}; "
        "out = [len(fc.compile_latex_to_omml(e)) for e in exprs]; "
        "print('OMML compiled lengths:', out)"
    )
    subprocess.run([str(PPT_PY), "-c", code], check=True)


def _load_top5_scores(d: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    db_path = ROOT_DIR / "data" / "processed" / "luckin_nanshan.db"
    ids = [g["grid_id"] for g in d["blue_ocean"]["top5"]]
    conn = sqlite3.connect(db_path)
    try:
        q = f"SELECT grid_id, score_office, score_pop, score_metro, score_comp FROM grid_scores WHERE grid_id IN ({','.join('?'*len(ids))})"
        rows = conn.execute(q, ids).fetchall()
    finally:
        conn.close()
    return {r[0]: {"score_office": r[1], "score_pop": r[2], "score_metro": r[3], "score_comp": r[4]} for r in rows}


def _write_specs(project_dir: Path) -> None:
    (project_dir / "design_spec.md").write_text(
        "# Design Spec — Luckin Coffee Nanshan 17-Page Deck\n\n"
        "- Format: `ppt169` (1280×720 viewBox, 13.333×7.5 in)\n"
        "- Palette: Luckin Navy `#0022AB`, Royal Blue `#1D39C4`, Coffee Gold `#C89B3C`, Neutral Canvas `#F8FAFC`\n"
        "- Architecture: Decoupled clean 300-DPI figure assets + native DrawingML presets, Tables, Charts, and OMML Formulas.\n",
        encoding="utf-8",
    )
    (project_dir / "spec_lock.md").write_text(
        "# Spec Lock — Luckin Coffee Nanshan 17-Page Deck\n\n"
        "## canvas\n"
        "- format: ppt169\n"
        "- viewBox: 0 0 1280 720\n"
        "- pages: 17\n\n"
        "## pptx_structure\n"
        "- mode: flat\n\n"
        "## typography\n"
        "- font_family: Microsoft YaHei, PingFang SC, Arial, sans-serif\n"
        "- title_family: Microsoft YaHei, PingFang SC, Arial, sans-serif\n"
        "- body_family: Microsoft YaHei, PingFang SC, Arial, sans-serif\n"
        "- title: 23\n"
        "- body: 12\n\n"
        "## colors\n"
        "- bg: #F8FAFC\n"
        "- secondary_bg: #EEF2FF\n"
        "- text: #1E293B\n"
        "- text_secondary: #64748B\n"
        "- primary: #0022AB\n"
        "- accent: #C89B3C\n"
        "- accent2: #1D39C4\n"
        "- accent3: #00704A\n"
        "- accent4: #DC2626\n",
        encoding="utf-8",
    )


def _build_speaker_notes(d: Dict[str, Any]) -> List[str]:
    db, macro, ex, sim = d["db"], d["summary"]["macro"], d["excel"], d["simulator_demo"]
    return [
        f"开场（0:00-0:20）：各位面试官好，这是我围绕咖啡连锁选址开发全流程完成的实战研究——《深圳南山区瑞幸咖啡网络规划与选址研究报告》。完全基于合规公开数据，打通1km大位置、500m小位置与2,870条公式Excel工具闭环。",
        f"执行摘要（0:20-0:40）：全区采得{db['total_stores']}家4品牌门店（瑞幸193家占46.7%）和{db['total_pois']:,}条环境POI，切分{macro['total_grids']}个1km网格，定位{macro['blue_ocean_count']}个A级零瑞幸蓝海，精准对标选址开发JD五大核心职责。",
        "研究框架：项目采用“大位置找缺口→小位置算销量→残差抓非标→工具闭环赋能”四步链路。空间基准严格统一：高德原始GCJ-02纠偏为WGS-84入库，全部网格、面积与500m缓冲区在UTM 49N（EPSG:32649）精确计算。",
        f"数据底座：为防止科技园等高密区接口截断，切分80个2km瓦片发起{d['cache']['cache_call_count']}次高德查询并全局去重；七普{db['total_population']:,}常住人口按住宅POI占比精准落格；严守零爬虫红线，30家样本全人工录入（23点评+7高德回退）。",
        "宏观格局：南山413家门店呈现鲜明错位——瑞幸在科技园带高密卡位并在桃源大学城拿下66.7%份额；星巴克重仓粤海大店第三空间；Manner紧盯南头/粤海甲级写字楼；库迪主攻南头/西丽平价跟随。",
        "大位置方法论：1km网格按写字楼30%、人口25%、地铁25%、竞品20%四维归一化合成总分，切分为S(25)/A(48)/B(84)/C(83)。竞品设正向20%以代表成熟市场教育度，S级均分0.5603达C级13.1倍。",
        "空间竞争热力：从空间叠加图可见，S+A级仅占全区30.4%网格却承载77.8%人口、89.6%（173/193家）瑞幸门店与92.7%（204/220家）连锁竞品，大南山与塘朗山等生态区被精准过滤为C级。",
        "模型验证与蓝海漏斗：S级25格已实现100%瑞幸覆盖（0空白），模型按240格→73高潜格→17个A级零瑞幸蓝海→Top 5靶点层层收敛。17个蓝海格中沙河占8格、南山街道占4格（合计70.6%）。",
        "大位置落地建议：Top 5网格需差异化匹配店型——NS_G149做社区+办公快取，NS_G163纯空白高密居住做低租外送店，NS_G147前海枢纽34写字楼+10地铁口做办公快取，NS_G101做华侨城精品档口，NS_G103做地铁204m社区补点。",
        "小位置特征工程：以30家抽样门店在EPSG:32649做精确500m缓冲统计6维特征。距地铁越近热度越高（Spearman ρ=-0.2968），同品牌数量呈正相关（r=+0.2986）反映高势能区选址内生性；写字楼、地铁与同品牌存在空间共线性。",
        "小位置主回归模型：样本评论偏度高达2.61，原始线性OLS残差严重非正态（JB p=0.0002）；经log1p变换后主模型ols_30_log1p的JB p升至0.4654、MAE降至61.58条，且expm1()保证预测恒正。n=30坚持白盒OLS防黑箱过拟合。",
        "跨平台敏感性检验：引入高德回退哑变量is_amap_fallback后，R²由0.2167跃升至0.3727（Adj-R²=0.1731），哑变量系数-1.1778（p=0.0288）显著量化高德基数约为点评的30.8%。外推模拟器保留无哑变量主模型以对齐主流点评口径。",
        "残差诊断专题图：通过实测值vs预测值分布锁定正残差Top 3标杆门店——科兴科学园北门店（+411.19，4.89×）、宝能太古城店（+248.48，5.92×）和科技园文化广场店（+195.88，3.48×）。",
        "偏差归因复盘：Top 3并非模型失灵，而是指出了500m静态POI抓不到的三大微观因子——超级园区工位体量与老店口碑、标杆综合体工作日+周末双峰客流、以及地铁主通道首排曝光。直接反哺开业月数、建筑面积等4项增量特征。",
        f"数字化工具闭环：SQLite 7表+5套SQL作为单一事实源，下游交付嵌入{ex['total_formulas']:,}条原生公式的5-Sheet Excel（改权重实时刷新240格分级）与Folium交互地图。Sheet 5模拟器演示NS_G147预测热度{sim['pred_reviews']:.2f}条，并内置外推告警。",
        "数据边界与风控：坦诚披露四项边界——评论Proxy不等同真实日均杯量且受店龄影响；n=30自由度有限；Tile 38写字楼（225/287）与Tile 31咖啡（50/53）存在高德返数上限；全程零爬虫、.env隔离、公开区界近似透明披露。",
        "滚动迭代路线图：入职90天分三步演进——M1对接内部POS真实日均杯量与开业月数替代Proxy；M2对高密瓦片加密500m并接入租金与15分钟外卖等时圈；M3跑通月度滚动更新SOP与90天后验残差复盘飞轮。感谢审阅！",
    ]


def _run(cmd: List[str], label: str) -> None:
    print(f"\n>>> [{label}] {' '.join(cmd)}")
    subprocess.run(cmd, check=True, cwd=str(ROOT_DIR))


def main() -> None:
    verify_omml_expressions()
    d = load_report_data(ROOT_DIR)
    d["top5_scores"] = _load_top5_scores(d)

    svg_dir = PROJECT_DIR / "svg_output"
    img_dir = PROJECT_DIR / "images"
    notes_dir = PROJECT_DIR / "notes"
    for p in (svg_dir, img_dir, notes_dir):
        p.mkdir(parents=True, exist_ok=True)

    for png in sorted(ASSETS_DIR.glob("*.png")):
        shutil.copy2(png, img_dir / png.name)

    _write_specs(PROJECT_DIR)
    notes = _build_speaker_notes(d)
    for idx, text in enumerate(notes, 1):
        (notes_dir / f"slide_{idx:02d}.md").write_text(f"# Slide {idx:02d} 演讲备注\n\n{text}\n", encoding="utf-8")

    slides: Dict[str, str] = {}
    slides.update(render_p01_p06(d))
    slides.update(render_p07_p12(d))
    slides.update(render_p13_p17(d))
    for fname, content in sorted(slides.items()):
        (svg_dir / fname).write_text(content, encoding="utf-8")
    print(f"Generated {len(slides)} SVGs and {len(notes)} notes in {PROJECT_DIR}")

    scripts = SKILL_DIR / "scripts"
    rel_proj = str(PROJECT_DIR.relative_to(ROOT_DIR))
    out_std = str((REPORT_DIR / "Luckin_Nanshan_Site_Selection_Presentation.pptx").relative_to(ROOT_DIR))
    out_nat = str((REPORT_DIR / "Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx").relative_to(ROOT_DIR))

    _run([str(PPT_PY), str(scripts / "stamp_native_fallbacks.py"), f"{rel_proj}/svg_output", "--write"], "1. stamp_native_fallbacks")
    _run([str(PPT_PY), str(scripts / "svg_quality_checker.py"), rel_proj, "--quick-generate", "--format", "ppt169", "--stage", "final", "--json"], "2. svg_quality_checker")
    _run([str(PPT_PY), str(scripts / "finalize_svg.py"), rel_proj], "3. finalize_svg")
    _run([str(PPT_PY), str(scripts / "svg_to_pptx.py"), rel_proj, "-o", out_std], "4. svg_to_pptx (standard)")
    _run([str(PPT_PY), str(scripts / "svg_to_pptx.py"), rel_proj, "--native-charts-and-tables", "-o", out_nat], "5. svg_to_pptx (native charts & tables)")
    _run([str(PPT_PY), str(scripts / "pptx_delivery_check.py"), out_std], "6a. pptx_delivery_check (standard)")
    _run([str(PPT_PY), str(scripts / "pptx_delivery_check.py"), out_nat], "6b. pptx_delivery_check (native)")


if __name__ == "__main__":
    main()
