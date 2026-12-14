"""Stage 3A-2: Build dynamic 5-sheet Luckin Coffee Nanshan site-selection Excel workbook."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

SHEET_PARAMS = "1_权重与模型参数"
SHEET_GRIDS = "2_1km网格动态评级"
SHEET_SUBDISTRICTS = "3_街道汇总与渗透率"
SHEET_REGRESSION = "4_30家样本回归与偏差复盘"
SHEET_SIMULATOR = "5_新址销量预估模拟器"
ALL_SHEETS = (
    SHEET_PARAMS,
    SHEET_GRIDS,
    SHEET_SUBDISTRICTS,
    SHEET_REGRESSION,
    SHEET_SIMULATOR,
)

FEATURE_META = [
    ("office_500m", "500m 写字楼数", "高密度办公区常伴随同品牌加密与分流"),
    ("residential_500m", "500m 住宅小区数", "纯住宅密集区工作日白领即买需求偏低"),
    ("metro_500m", "500m 地铁口数", "正向拉动通勤客流与品牌曝光"),
    ("nearest_metro_m", "最近地铁站距离 (m)", "距地铁越远评论热度略降"),
    ("competitor_500m", "500m 竞品门店数", "竞品密集存在一定客流分流压力"),
    ("luckin_500m", "500m 同品牌瑞幸数", "高热度核心商圈的正向集聚信号"),
]

# Styles (Luckin Blue Corporate Palette)
_FONT_NAME = "Microsoft YaHei"
THIN_SIDE = Side(style="thin", color="CBD5E1")
BLUE_SIDE = Side(style="thin", color="3B82F6")
DOUBLE_SIDE = Side(style="double", color="1E3A8A")
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_INPUT = Border(left=BLUE_SIDE, right=BLUE_SIDE, top=BLUE_SIDE, bottom=BLUE_SIDE)
BORDER_TOTAL = Border(left=THIN_SIDE, right=THIN_SIDE, top=Side(style="thin", color="1E3A8A"), bottom=DOUBLE_SIDE)

FILL_BANNER = PatternFill("solid", fgColor="0022AA")
FILL_SUBTITLE = PatternFill("solid", fgColor="EFF6FF")
FILL_SECTION = PatternFill("solid", fgColor="1E40AF")
FILL_HEADER = PatternFill("solid", fgColor="1E3A8A")
FILL_INPUT = PatternFill("solid", fgColor="DBEAFE")
FILL_ZEBRA = PatternFill("solid", fgColor="F8FAFC")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_TOTAL = PatternFill("solid", fgColor="EFF6FF")
FILL_AMBER = PatternFill("solid", fgColor="FEF3C7")
FILL_GREEN = PatternFill("solid", fgColor="DCFCE7")
FILL_SOFT_BLUE = PatternFill("solid", fgColor="E0F2FE")

FONT_BANNER = Font(name=_FONT_NAME, size=14, bold=True, color="FFFFFF")
FONT_SUBTITLE = Font(name=_FONT_NAME, size=9.5, italic=True, color="1E3A8A")
FONT_SECTION = Font(name=_FONT_NAME, size=10.5, bold=True, color="FFFFFF")
FONT_HEADER = Font(name=_FONT_NAME, size=10, bold=True, color="FFFFFF")
FONT_DATA = Font(name=_FONT_NAME, size=9.5, color="0F172A")
FONT_BOLD = Font(name=_FONT_NAME, size=9.5, bold=True, color="0F172A")
FONT_INPUT = Font(name=_FONT_NAME, size=10, bold=True, color="0022AA")
FONT_AMBER = Font(name=_FONT_NAME, size=9.5, bold=True, color="92400E")
FONT_GREEN = Font(name=_FONT_NAME, size=9.5, bold=True, color="166534")

ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")


def _q(sheet: str) -> str:
    return f"'{sheet}'"


def _banner(ws, max_col: int, title: str, subtitle: str) -> None:
    end_col = get_column_letter(max_col)
    ws.merge_cells(f"A1:{end_col}1")
    ws["A1"] = title
    ws["A1"].font = FONT_BANNER
    ws["A1"].fill = FILL_BANNER
    ws["A1"].alignment = ALIGN_LEFT
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{end_col}2")
    ws["A2"] = subtitle
    ws["A2"].font = FONT_SUBTITLE
    ws["A2"].fill = FILL_SUBTITLE
    ws["A2"].alignment = ALIGN_LEFT
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 8


def _section_bar(ws, row: int, max_col: int, text: str) -> None:
    end_col = get_column_letter(max_col)
    ws.merge_cells(f"A{row}:{end_col}{row}")
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = FONT_SECTION
    cell.fill = FILL_SECTION
    cell.alignment = ALIGN_LEFT
    ws.row_dimensions[row].height = 22


def _write_headers(ws, row: int, headers: List[str]) -> None:
    ws.row_dimensions[row].height = 28
    for c_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=c_idx, value=text)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = ALIGN_CENTER
        cell.border = BORDER_CELL


def _style_cell(cell, font=FONT_DATA, fill=None, align=ALIGN_RIGHT, fmt: Optional[str] = None, border=BORDER_CELL):
    cell.font = font
    if fill is not None:
        cell.fill = fill
    cell.alignment = align
    if fmt:
        cell.number_format = fmt
    cell.border = border
    return cell


def _auto_fit_columns(ws, min_w: float = 9.0, max_w: float = 34.0, skip_rows: Tuple[int, ...] = (1, 2)) -> None:
    for col_cells in ws.columns:
        col_idx = col_cells[0].column
        col_letter = get_column_letter(col_idx)
        best = min_w
        for cell in col_cells:
            if cell.row in skip_rows or cell.value is None:
                continue
            val = str(cell.value)
            if val.startswith("="):
                continue
            # Estimate width for CJK double-width characters
            w = sum(2.05 if ord(ch) > 127 else 1.05 for ch in val.splitlines()[0]) + 3.2
            if w > best:
                best = w
        ws.column_dimensions[col_letter].width = min(max(best, min_w), max_w)


def _build_sheet1_params(ws, summary: Dict[str, Any], n_grids: int) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A4"
    _banner(
        ws, 9,
        "瑞幸咖啡深圳南山区选址评估模型 — 权重配置与 OLS 回归参数中心",
        "说明：浅蓝色单元格为可调参数（修改权重或评级分位阈值将自动联动刷新 Sheet 2 网格评级、Sheet 3 街道汇总及 Sheet 5 预估模拟器）。",
    )

    g_end = 4 + n_grids
    s2 = _q(SHEET_GRIDS)

    # Section 1: Macro Grid Weights
    _section_bar(ws, 4, 6, "一、1km 宏观网格评分权重配置（浅蓝色为可调输入单元格）")
    _write_headers(ws, 5, ["维度代码", "评分维度", "权重 (可调)", "归一化口径", "业务含义", "默认值"])
    weights = [
        ("w_pop", "人口密度得分 (score_pop)", 0.25, "七普街道人口按住宅POI分配密度 Min-Max", "反映常住客群与社区基本盘", "25%"),
        ("w_office", "写字楼聚集度 (score_office)", 0.30, "1km 网格内写字楼 POI 数 Min-Max", "反映白领刚需与工作日高频复购", "30% (核心)"),
        ("w_metro", "地铁可达性 (score_metro)", 0.25, "1/(1+最近地铁距离m/500) Min-Max", "反映通勤截流与即买即走便利性", "25%"),
        ("w_comp", "竞品成熟度 (score_comp)", 0.20, "1km 网格内非瑞幸品牌咖啡店数 Min-Max", "反映商圈咖啡消费教育与成熟度", "20%"),
    ]
    for i, (code, label, w_val, formula_desc, meaning, default_txt) in enumerate(weights, start=6):
        fill = FILL_ZEBRA if i % 2 else FILL_WHITE
        _style_cell(ws.cell(i, 1, code), FONT_BOLD, fill, ALIGN_CENTER)
        _style_cell(ws.cell(i, 2, label), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 3, w_val), FONT_INPUT, FILL_INPUT, ALIGN_RIGHT, "0.00%", BORDER_INPUT)
        _style_cell(ws.cell(i, 4, formula_desc), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 5, meaning), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 6, default_txt), FONT_DATA, fill, ALIGN_CENTER)
    _style_cell(ws.cell(10, 1, "合计校验"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(10, 2, "权重总和（须严格等于 100%）"), FONT_BOLD, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    _style_cell(ws.cell(10, 3, "=SUM(C6:C9)"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.00%", BORDER_TOTAL)
    _style_cell(
        ws.cell(10, 4, '=IF(ABS(C10-1)<0.0001,"OK (合计=100%)","WARNING: 权重之和需为100%")'),
        FONT_GREEN, FILL_GREEN, ALIGN_CENTER, border=BORDER_TOTAL,
    )
    _style_cell(ws.cell(10, 5, "实时联动 Sheet 2 total_score"), FONT_DATA, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    _style_cell(ws.cell(10, 6, "100%"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)

    # Section 2: S/A/B/C Percentile Thresholds
    _section_bar(ws, 12, 6, "二、S / A / B / C 动态评级分位阈值（浅蓝色为可调输入单元格）")
    _write_headers(ws, 13, ["评级", "最低分位阈值 (可调)", "对应综合分下限 (公式)", "覆盖网格数 (公式)", "蓝海空白数 (公式)", "评级业务定位"])
    grades = [
        ("S", 0.90, f"=PERCENTILE({s2}!$Q$5:$Q${g_end},B14)", "Top 10% 核心高潜商圈网格"),
        ("A", 0.70, f"=PERCENTILE({s2}!$Q$5:$Q${g_end},B15)", "Top 10%-30% 重点拓展网格（蓝海主战场）"),
        ("B", 0.35, f"=PERCENTILE({s2}!$Q$5:$Q${g_end},B16)", "Top 30%-65% 机会/培育型网格"),
        ("C", 0.00, f"=MIN({s2}!$Q$5:$Q${g_end})", "后 35% 低潜/生态保护/暂缓拓展网格"),
    ]
    for i, (gr, thr, score_f, note) in enumerate(grades, start=14):
        fill = FILL_ZEBRA if i % 2 else FILL_WHITE
        _style_cell(ws.cell(i, 1, gr), FONT_BOLD, FILL_SOFT_BLUE if gr in ("S", "A") else fill, ALIGN_CENTER)
        _style_cell(ws.cell(i, 2, thr), FONT_INPUT, FILL_INPUT, ALIGN_RIGHT, "0.0%", BORDER_INPUT)
        _style_cell(ws.cell(i, 3, score_f), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 4, f'=COUNTIF({s2}!$S$5:$S${g_end},A{i})'), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(i, 5, f'=COUNTIFS({s2}!$S$5:$S${g_end},A{i},{s2}!$T$5:$T${g_end},1)'), FONT_GREEN, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(i, 6, note), FONT_DATA, fill, ALIGN_LEFT)
    _style_cell(ws.cell(18, 1, "合计"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(18, 2, 1.0), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0%", BORDER_TOTAL)
    _style_cell(ws.cell(18, 3, f"=AVERAGE({s2}!$Q$5:$Q${g_end})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0000", BORDER_TOTAL)
    _style_cell(ws.cell(18, 4, "=SUM(D14:D17)"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "#,##0", BORDER_TOTAL)
    _style_cell(ws.cell(18, 5, "=SUM(E14:E17)"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "#,##0", BORDER_TOTAL)
    _style_cell(ws.cell(18, 6, "S/A 级且瑞幸门店=0 判定为蓝海空白网格"), FONT_DATA, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)

    # Section 3: Primary OLS Parameters (ols_30_log1p)
    micro = summary["micro"]
    primary_key = micro.get("primary_model_key", "ols_30_log1p")
    primary_model = micro["models"][primary_key]
    coefs = primary_model["coefficients"]

    _section_bar(ws, 20, 9, f"三、微观 500m 选址 OLS 回归主模型参数（{primary_key}：因变量 = {primary_model['target']}）")
    _write_headers(ws, 21, ["参数键", "变量中文名", "回归系数 (Beta)", "标准误 (SE)", "t 统计量", "p 值", "95% CI 下限", "95% CI 上限", "业务解读"])
    param_rows = [("const", "截距项 (Intercept)", "基准对数评论水平")] + FEATURE_META
    for i, (key, cn_name, interp) in enumerate(param_rows, start=22):
        c_info = coefs[key]
        beta = float(c_info.get("coef_exact", c_info["coef"]))
        fill = FILL_ZEBRA if i % 2 else FILL_WHITE
        _style_cell(ws.cell(i, 1, key), FONT_BOLD, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 2, cn_name), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 3, beta), FONT_INPUT, FILL_SOFT_BLUE, ALIGN_RIGHT, "0.000000")
        _style_cell(ws.cell(i, 4, float(c_info["std_err"])), FONT_DATA, fill, ALIGN_RIGHT, "0.000000")
        _style_cell(ws.cell(i, 5, float(c_info["t_stat"])), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 6, float(c_info["p_value"])), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 7, float(c_info["ci_low"])), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 8, float(c_info["ci_high"])), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 9, interp), FONT_DATA, fill, ALIGN_LEFT)

    # Section 4: Model Sensitivity Comparison
    _section_bar(ws, 30, 9, "四、OLS 多模型敏感性对照表（30家主模型 vs 23家纯大众点评 vs 含高德补录虚拟变量）")
    _write_headers(ws, 31, ["模型标识", "模型说明", "样本量 n", "因变量", "R²", "Adj R²", "F 检验 p 值", "MAE (评论数)", "RMSE (评论数)"])
    model_specs = [
        ("ols_30_log1p", "【主模型】30家全样本 log1p OLS"),
        ("ols_23_dianping_log1p", "【敏感性1】23家纯大众点评 log1p OLS"),
        ("ols_30_dummy_log1p", "【敏感性2】30家含 is_amap_fallback 虚拟变量 log1p OLS"),
        ("ols_30_raw", "【对照】30家全样本原始评论数 OLS"),
        ("ols_23_dianping_raw", "【对照】23家纯大众点评原始评论数 OLS"),
        ("ols_30_dummy_raw", "【对照】30家含虚拟变量原始评论数 OLS"),
    ]
    for i, (m_key, m_desc) in enumerate(model_specs, start=32):
        m = micro["models"][m_key]
        is_main = m_key == primary_key
        fill = FILL_AMBER if is_main else (FILL_ZEBRA if i % 2 else FILL_WHITE)
        fnt = FONT_AMBER if is_main else FONT_DATA
        _style_cell(ws.cell(i, 1, m_key), FONT_BOLD if is_main else FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 2, m_desc), fnt, fill, ALIGN_LEFT)
        _style_cell(ws.cell(i, 3, int(m["n_obs"])), fnt, fill, ALIGN_CENTER, "#,##0")
        _style_cell(ws.cell(i, 4, m["target"]), fnt, fill, ALIGN_CENTER)
        _style_cell(ws.cell(i, 5, float(m["r_squared"])), fnt, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 6, float(m["adj_r_squared"])), fnt, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 7, float(m["f_pvalue"])), fnt, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(i, 8, float(m["mae_reviews"])), fnt, fill, ALIGN_RIGHT, "0.00")
        _style_cell(ws.cell(i, 9, float(m["rmse_reviews"])), fnt, fill, ALIGN_RIGHT, "0.00")

    dummy_c = micro["models"]["ols_30_dummy_log1p"]["coefficients"].get("is_amap_fallback", {})
    note_txt = (
        f"主模型选择依据：{micro.get('primary_model_selection_reason', '')} "
        f"含虚拟变量模型中 is_amap_fallback 系数={dummy_c.get('coef', 0):.4f} (p={dummy_c.get('p_value', 1):.4f})，"
        "表明高德补录门店评论口径系统性偏低，但 6 项空间特征方向保持稳健。"
    )
    ws.merge_cells("A38:I38")
    _style_cell(ws.cell(38, 1, note_txt), FONT_SUBTITLE, FILL_SUBTITLE, ALIGN_LEFT)
    ws.row_dimensions[38].height = 30
    _auto_fit_columns(ws, min_w=10.0, max_w=38.0, skip_rows=(1, 2, 4, 12, 20, 30, 38))


def _build_sheet2_grids(ws, grids_df: pd.DataFrame) -> int:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "C5"
    _banner(
        ws, 21,
        f"南山区 {len(grids_df)} 个 1km×1km 网格基础特征与动态选址评级",
        "全表子分、综合评分、分位排名、S/A/B/C 动态评级及蓝海空白标记均为 Excel 公式，修改 Sheet 1 权重或阈值后自动联动重算。",
    )
    headers = [
        "网格编号", "所属街道", "陆地面积\n(km²)", "估算常住人口", "人口密度\n(人/km²)",
        "写字楼POI", "住宅POI", "地铁口数", "最近地铁\n(m)", "竞品数", "瑞幸数",
        "地铁可达指数\n(公式)", "人口子分\nscore_pop", "写字楼子分\nscore_office",
        "地铁子分\nscore_metro", "竞品子分\nscore_comp", "综合得分\ntotal_score",
        "得分分位\npct_rank", "动态评级\ngrade", "蓝海空白\nluckin_gap", "综合排名",
    ]
    _write_headers(ws, 4, headers)

    s1 = _q(SHEET_PARAMS)
    n = len(grids_df)
    end_r = 4 + n
    for idx, (_, row) in enumerate(grids_df.iterrows()):
        r = 5 + idx
        fill = FILL_ZEBRA if idx % 2 else FILL_WHITE
        nearest_m = 3000.0 if pd.isna(row["nearest_metro_m"]) else float(row["nearest_metro_m"])
        _style_cell(ws.cell(r, 1, str(row["grid_id"])), FONT_BOLD, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, str(row["subdistrict_cn"])), FONT_DATA, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 3, float(row["land_area_km2"])), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 4, float(row["est_population"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0.0")
        _style_cell(ws.cell(r, 5, float(row["pop_density"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0.0")
        _style_cell(ws.cell(r, 6, int(row["office_poi_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 7, int(row["residential_poi_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 8, int(row["metro_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 9, nearest_m), FONT_DATA, fill, ALIGN_RIGHT, "#,##0.0")
        _style_cell(ws.cell(r, 10, int(row["competitor_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 11, int(row["luckin_count"])), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 12, f'=1/(1+IF(I{r}="",3000,I{r})/500)'), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 13, f"=IF(MAX($E$5:$E${end_r})=MIN($E$5:$E${end_r}),0,(E{r}-MIN($E$5:$E${end_r}))/(MAX($E$5:$E${end_r})-MIN($E$5:$E${end_r})))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 14, f"=IF(MAX($F$5:$F${end_r})=MIN($F$5:$F${end_r}),0,(F{r}-MIN($F$5:$F${end_r}))/(MAX($F$5:$F${end_r})-MIN($F$5:$F${end_r})))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 15, f"=IF(MAX($L$5:$L${end_r})=MIN($L$5:$L${end_r}),0,(L{r}-MIN($L$5:$L${end_r}))/(MAX($L$5:$L${end_r})-MIN($L$5:$L${end_r})))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 16, f"=IF(MAX($J$5:$J${end_r})=MIN($J$5:$J${end_r}),0,(J{r}-MIN($J$5:$J${end_r}))/(MAX($J$5:$J${end_r})-MIN($J$5:$J${end_r})))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 17, f"=ROUND(M{r}*{s1}!$C$6+N{r}*{s1}!$C$7+O{r}*{s1}!$C$8+P{r}*{s1}!$C$9,4)"), FONT_BOLD, FILL_SOFT_BLUE, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 18, f'=(COUNTIF($Q$5:$Q${end_r},"<"&Q{r})+1)/COUNT($Q$5:$Q${end_r})'), FONT_DATA, fill, ALIGN_RIGHT, "0.0%")
        _style_cell(ws.cell(r, 19, f'=IF(R{r}>={s1}!$B$14,"S",IF(R{r}>={s1}!$B$15,"A",IF(R{r}>={s1}!$B$16,"B","C")))'), FONT_BOLD, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 20, f'=IF(AND(OR(S{r}="S",S{r}="A"),K{r}=0),1,0)'), FONT_BOLD, fill, ALIGN_CENTER, "0")
        _style_cell(ws.cell(r, 21, f"=RANK(Q{r},$Q$5:$Q${end_r},0)"), FONT_DATA, fill, ALIGN_CENTER, "#,##0")

    # Summary Row (outside formula data range $5:$end_r)
    tot_r = end_r + 1
    _style_cell(ws.cell(tot_r, 1, "合计 / 均值"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 2, f'=COUNTA(A5:A{end_r})&"个网格"'), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    for col_i, fn, fmt in [
        (3, "SUM", "0.00"), (4, "SUM", "#,##0.0"), (5, "AVERAGE", "#,##0.0"),
        (6, "SUM", "#,##0"), (7, "SUM", "#,##0"), (8, "SUM", "#,##0"),
        (9, "AVERAGE", "#,##0.0"), (10, "SUM", "#,##0"), (11, "SUM", "#,##0"),
        (12, "AVERAGE", "0.0000"), (13, "AVERAGE", "0.0000"), (14, "AVERAGE", "0.0000"),
        (15, "AVERAGE", "0.0000"), (16, "AVERAGE", "0.0000"), (17, "AVERAGE", "0.0000"),
        (18, "AVERAGE", "0.0%"), (20, "SUM", "#,##0"),
    ]:
        col_l = get_column_letter(col_i)
        _style_cell(ws.cell(tot_r, col_i, f"={fn}({col_l}5:{col_l}{end_r})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, fmt, BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 19, f'=COUNTIF(S5:S{end_r},"S")&"S/"&COUNTIF(S5:S{end_r},"A")&"A"'), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 21, "-"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)

    ws.auto_filter.ref = f"A4:U{end_r}"
    ws.conditional_formatting.add(f"S5:S{end_r}", CellIsRule(operator="equal", formula=['"S"'], fill=FILL_INPUT, font=FONT_INPUT))
    ws.conditional_formatting.add(f"S5:S{end_r}", CellIsRule(operator="equal", formula=['"A"'], fill=FILL_SOFT_BLUE, font=FONT_BOLD))
    ws.conditional_formatting.add(f"T5:T{end_r}", CellIsRule(operator="equal", formula=["1"], fill=FILL_GREEN, font=FONT_GREEN))
    _auto_fit_columns(ws, min_w=9.5, max_w=18.0, skip_rows=(1, 2))
    return n


def _build_sheet3_subdistricts(ws, sub_df: pd.DataFrame, n_grids: int) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "B5"
    _banner(
        ws, 15,
        "南山区八大街道选址评级汇总与瑞幸咖啡渗透率分析",
        "所有网格数、S/A/B/C 分布、蓝海数、门店数、覆盖率、渗透率与均分均由 COUNTIFS/SUMIFS/AVERAGEIFS 动态关联 Sheet 2。",
    )
    headers = [
        "所属街道", "核心片区", "七普人口\n(网格汇总)", "总网格数",
        "S级网格", "A级网格", "B级网格", "C级网格", "蓝海空白\n网格数",
        "瑞幸门店数", "竞品咖啡数", "S/A网格\n覆盖率", "瑞幸品牌\n份额",
        "万人瑞幸\n门店数", "网格综合均分",
    ]
    _write_headers(ws, 4, headers)

    s2 = _q(SHEET_GRIDS)
    g_end = 4 + n_grids
    b_rng = f"{s2}!$B$5:$B${g_end}"
    d_rng = f"{s2}!$D$5:$D${g_end}"
    j_rng = f"{s2}!$J$5:$J${g_end}"
    k_rng = f"{s2}!$K$5:$K${g_end}"
    q_rng = f"{s2}!$Q$5:$Q${g_end}"
    s_rng = f"{s2}!$S$5:$S${g_end}"
    t_rng = f"{s2}!$T$5:$T${g_end}"

    n_sub = len(sub_df)
    sub_end = 4 + n_sub
    for idx, (_, row) in enumerate(sub_df.iterrows()):
        r = 5 + idx
        fill = FILL_ZEBRA if idx % 2 else FILL_WHITE
        _style_cell(ws.cell(r, 1, str(row["subdistrict_cn"])), FONT_BOLD, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, str(row.get("key_zones", ""))), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 3, f"=SUMIFS({d_rng},{b_rng},A{r})"), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 4, f"=COUNTIF({b_rng},A{r})"), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 5, f'=COUNTIFS({b_rng},A{r},{s_rng},"S")'), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 6, f'=COUNTIFS({b_rng},A{r},{s_rng},"A")'), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 7, f'=COUNTIFS({b_rng},A{r},{s_rng},"B")'), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 8, f'=COUNTIFS({b_rng},A{r},{s_rng},"C")'), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 9, f"=COUNTIFS({b_rng},A{r},{t_rng},1)"), FONT_GREEN, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 10, f"=SUMIFS({k_rng},{b_rng},A{r})"), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 11, f"=SUMIFS({j_rng},{b_rng},A{r})"), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 12, f"=IF((E{r}+F{r})=0,0,(E{r}+F{r}-I{r})/(E{r}+F{r}))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0%")
        _style_cell(ws.cell(r, 13, f"=IF((J{r}+K{r})=0,0,J{r}/(J{r}+K{r}))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0%")
        _style_cell(ws.cell(r, 14, f"=IF(C{r}=0,0,J{r}/(C{r}/10000))"), FONT_BOLD, fill, ALIGN_RIGHT, "0.00")
        _style_cell(ws.cell(r, 15, f"=IF(D{r}=0,0,AVERAGEIFS({q_rng},{b_rng},A{r}))"), FONT_BOLD, FILL_SOFT_BLUE, ALIGN_RIGHT, "0.0000")

    tot_r = sub_end + 1
    _style_cell(ws.cell(tot_r, 1, "南山区合计/均值"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 2, "全区 8 大街道动态汇总"), FONT_BOLD, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    for c_i in range(3, 12):
        col_l = get_column_letter(c_i)
        _style_cell(ws.cell(tot_r, c_i, f"=SUM({col_l}5:{col_l}{sub_end})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "#,##0", BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 12, f"=IF((E{tot_r}+F{tot_r})=0,0,(E{tot_r}+F{tot_r}-I{tot_r})/(E{tot_r}+F{tot_r}))"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0%", BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 13, f"=IF((J{tot_r}+K{tot_r})=0,0,J{tot_r}/(J{tot_r}+K{tot_r}))"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0%", BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 14, f"=IF(C{tot_r}=0,0,J{tot_r}/(C{tot_r}/10000))"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.00", BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 15, f"=AVERAGE({q_rng})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0000", BORDER_TOTAL)

    # Secondary Table: S/A/B/C Grade Summary (dynamic formulas)
    sec_r = tot_r + 2
    _section_bar(ws, sec_r, 9, "附表：S / A / B / C 四级网格动态统计（随 Sheet 1 权重与分位阈值联动）")
    _write_headers(ws, sec_r + 1, ["评级", "网格数", "网格占比", "常住人口汇总", "瑞幸门店数", "竞品门店数", "蓝海空白数", "万人瑞幸密度", "综合均分"])
    for idx, gr in enumerate(("S", "A", "B", "C")):
        r = sec_r + 2 + idx
        fill = FILL_ZEBRA if idx % 2 else FILL_WHITE
        _style_cell(ws.cell(r, 1, gr), FONT_BOLD, FILL_SOFT_BLUE if gr in ("S", "A") else fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, f"=COUNTIF({s_rng},A{r})"), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 3, f"=IF(SUM($B${sec_r+2}:$B${sec_r+5})=0,0,B{r}/SUM($B${sec_r+2}:$B${sec_r+5}))"), FONT_DATA, fill, ALIGN_RIGHT, "0.0%")
        _style_cell(ws.cell(r, 4, f"=SUMIFS({d_rng},{s_rng},A{r})"), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 5, f"=SUMIFS({k_rng},{s_rng},A{r})"), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 6, f"=SUMIFS({j_rng},{s_rng},A{r})"), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 7, f"=COUNTIFS({s_rng},A{r},{t_rng},1)"), FONT_GREEN, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 8, f"=IF(D{r}=0,0,E{r}/(D{r}/10000))"), FONT_DATA, fill, ALIGN_RIGHT, "0.00")
        _style_cell(ws.cell(r, 9, f"=IF(B{r}=0,0,AVERAGEIFS({q_rng},{s_rng},A{r}))"), FONT_BOLD, fill, ALIGN_RIGHT, "0.0000")
    gt_r = sec_r + 6
    _style_cell(ws.cell(gt_r, 1, "合计/均值"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    for c_i, fmt in [(2, "#,##0"), (3, "0.0%"), (4, "#,##0"), (5, "#,##0"), (6, "#,##0"), (7, "#,##0")]:
        col_l = get_column_letter(c_i)
        _style_cell(ws.cell(gt_r, c_i, f"=SUM({col_l}{sec_r+2}:{col_l}{sec_r+5})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, fmt, BORDER_TOTAL)
    _style_cell(ws.cell(gt_r, 8, f"=IF(D{gt_r}=0,0,E{gt_r}/(D{gt_r}/10000))"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.00", BORDER_TOTAL)
    _style_cell(ws.cell(gt_r, 9, f"=AVERAGE({q_rng})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0000", BORDER_TOTAL)
    _auto_fit_columns(ws, min_w=10.0, max_w=28.0, skip_rows=(1, 2, sec_r))


def _build_sheet4_regression(ws, store_df: pd.DataFrame, summary: Dict[str, Any]) -> int:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "D5"
    df = store_df.sort_values(["abs_residual", "store_id"], ascending=[False, True]).reset_index(drop=True)
    n = len(df)
    end_r = 4 + n
    s1 = _q(SHEET_PARAMS)

    primary_key = summary["micro"].get("primary_model_key", "ols_30_log1p")
    is_log = bool(summary["micro"]["models"][primary_key].get("log_target", True))
    _banner(
        ws, 20,
        f"{n} 家瑞幸样本门店 500m 微观特征 OLS 回归拟合与残差偏差复盘",
        f"预测值由 Excel 公式动态引用 Sheet 1 主模型 ({primary_key}) 系数计算；琥珀色高亮行为绝对残差 Top 3 门店。",
    )
    headers = [
        "门店ID", "门店名称", "所属街道", "初评等级", "数据来源", "微区位场景",
        "500m\n写字楼", "500m\n住宅", "500m\n地铁口", "最近地铁\n(m)", "500m\n竞品", "500m\n瑞幸",
        "实测评论数", "实测评分", "实测\nlog1p", "预测\nlog1p", "预测评论数\n(公式)",
        "残差\n(实测-预测)", "绝对残差", "绝对残差\n排名",
    ]
    _write_headers(ws, 4, headers)

    for idx, (_, row) in enumerate(df.iterrows()):
        r = 5 + idx
        is_top3 = idx < 3
        fill = FILL_AMBER if is_top3 else (FILL_ZEBRA if idx % 2 else FILL_WHITE)
        f_txt = FONT_AMBER if is_top3 else FONT_DATA
        _style_cell(ws.cell(r, 1, str(row["store_id"])), FONT_BOLD if is_top3 else FONT_DATA, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, str(row["store_name"])), FONT_AMBER if is_top3 else FONT_BOLD, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 3, str(row["subdistrict_cn"])), f_txt, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 4, str(row.get("prelim_grade", ""))), f_txt, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 5, str(row.get("data_source", "dianping"))), f_txt, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 6, str(row.get("store_scene_note", ""))), f_txt, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 7, int(row["office_500m"])), f_txt, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 8, int(row["residential_500m"])), f_txt, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 9, int(row["metro_500m"])), f_txt, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 10, float(row["nearest_metro_m"])), f_txt, fill, ALIGN_RIGHT, "#,##0.00")
        _style_cell(ws.cell(r, 11, int(row["competitor_500m"])), f_txt, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 12, int(row["luckin_500m"])), f_txt, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 13, int(row["dianping_review_count"])), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 14, float(row["dianping_rating"])), f_txt, fill, ALIGN_RIGHT, "0.0")
        _style_cell(ws.cell(r, 15, f"=LN(1+M{r})"), f_txt, fill, ALIGN_RIGHT, "0.0000")
        pred_log_f = (
            f"={s1}!$C$22+G{r}*{s1}!$C$23+H{r}*{s1}!$C$24+I{r}*{s1}!$C$25"
            f"+J{r}*{s1}!$C$26+K{r}*{s1}!$C$27+L{r}*{s1}!$C$28"
        )
        _style_cell(ws.cell(r, 16, pred_log_f), f_txt, fill, ALIGN_RIGHT, "0.0000")
        pred_rev_f = f"=ROUND(MAX(0,EXP(P{r})-1),2)" if is_log else f"=ROUND(P{r},2)"
        _style_cell(ws.cell(r, 17, pred_rev_f), FONT_BOLD, fill, ALIGN_RIGHT, "#,##0.00")
        _style_cell(ws.cell(r, 18, f"=M{r}-Q{r}"), FONT_AMBER if is_top3 else FONT_BOLD, fill, ALIGN_RIGHT, "+#,##0.00;-#,##0.00;0.00")
        _style_cell(ws.cell(r, 19, f"=ABS(R{r})"), f_txt, fill, ALIGN_RIGHT, "#,##0.00")
        _style_cell(ws.cell(r, 20, f"=RANK(S{r},$S$5:$S${end_r},0)"), FONT_BOLD, fill, ALIGN_CENTER, "#,##0")

    tot_r = end_r + 1
    _style_cell(ws.cell(tot_r, 1, "样本均值"), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 2, f'=COUNTA(A5:A{end_r})&"家门店（点评"&COUNTIF(E5:E{end_r},"dianping")&"/高德"&COUNTIF(E5:E{end_r},"amap_fallback")&"）"'), FONT_BOLD, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    for c_i in range(3, 7):
        _style_cell(ws.cell(tot_r, c_i, "-"), FONT_DATA, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    for c_i, fmt in [
        (7, "0.0"), (8, "0.0"), (9, "0.0"), (10, "0.00"), (11, "0.0"), (12, "0.0"),
        (13, "0.0"), (14, "0.00"), (15, "0.0000"), (16, "0.0000"), (17, "0.00"), (18, "0.00"), (19, "0.00"),
    ]:
        col_l = get_column_letter(c_i)
        _style_cell(ws.cell(tot_r, c_i, f"=AVERAGE({col_l}5:{col_l}{end_r})"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, fmt, BORDER_TOTAL)
    _style_cell(ws.cell(tot_r, 20, f'="MAE="&TEXT(S{tot_r},"0.00")'), FONT_BOLD, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)

    ws.conditional_formatting.add(f"A5:T{end_r}", FormulaRule(formula=["$T5<=3"], fill=FILL_AMBER, font=FONT_AMBER))

    # Sensitivity comparison block (dynamic link to Sheet 1)
    sen_r = tot_r + 2
    _section_bar(ws, sen_r, 9, "一、30家主模型 vs 23家纯大众点评 vs 含来源虚拟变量 (is_amap_fallback) 敏感性对照")
    _write_headers(ws, sen_r + 1, ["模型标识", "模型说明", "样本量", "因变量", "R²", "Adj R²", "F_p 值", "MAE", "RMSE"])
    for offset, s1_row in enumerate((32, 33, 34)):
        r = sen_r + 2 + offset
        fill = FILL_AMBER if offset == 0 else (FILL_ZEBRA if offset % 2 else FILL_WHITE)
        for c_i, fmt in [(1, None), (2, None), (3, "#,##0"), (4, None), (5, "0.0000"), (6, "0.0000"), (7, "0.0000"), (8, "0.00"), (9, "0.00")]:
            col_l = get_column_letter(c_i)
            al = ALIGN_LEFT if c_i in (1, 2) else (ALIGN_CENTER if c_i in (3, 4) else ALIGN_RIGHT)
            _style_cell(ws.cell(r, c_i, f"={s1}!{col_l}{s1_row}"), FONT_BOLD if offset == 0 else FONT_DATA, fill, al, fmt)

    # Top 3 Residual Attribution Summary Box
    box_r = sen_r + 6
    _section_bar(ws, box_r, 12, "二、残差 Top 3 门店偏差归因复盘摘要（结合微区位点位载体解读）")
    _write_headers(ws, box_r + 1, ["排名", "门店名称", "街道", "场景", "实测评论", "预测评论", "残差", "归因与选址启示 (H:L 合并)"])
    ws.merge_cells(f"H{box_r+1}:L{box_r+1}")
    attributions = {
        "B0FFKAGW5C": "科兴科学园为超级单点科技办公集群（大厂高频加班刚需），单点密度远超常规写字楼 POI 计数线性刻画。",
        "B0I2SSOZL3": "宝能太古城为蛇口核心大型商业综合体+地铁直连，强周末/休闲客流放大热度，突破低写字楼计数限制。",
        "B0FFK04ZDP": "科技园文化广场叠加 67 写字楼 + 13 地铁口 + 68m 贴近地铁，核心枢纽外卖与自提爆单呈非线性跃升。",
    }
    top3 = summary["micro"].get("top3_residual_stores", [])[:3]
    for i, rec in enumerate(top3):
        r = box_r + 2 + i
        sid = str(rec["store_id"])
        note = attributions.get(sid, f"微区位场景（{rec.get('store_scene_note', '核心点位')}）存在超出 500m POI 线性模型的非线性客流溢价，建议结合实地动线复核。")
        ws.merge_cells(f"H{r}:L{r}")
        _style_cell(ws.cell(r, 1, f"Top {i+1}"), FONT_AMBER, FILL_AMBER, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, str(rec["store_name"])), FONT_BOLD, FILL_WHITE, ALIGN_LEFT)
        _style_cell(ws.cell(r, 3, str(rec["subdistrict_cn"])), FONT_DATA, FILL_WHITE, ALIGN_CENTER)
        _style_cell(ws.cell(r, 4, str(rec.get("store_scene_note", ""))), FONT_DATA, FILL_WHITE, ALIGN_CENTER)
        _style_cell(ws.cell(r, 5, int(rec["dianping_review_count"])), FONT_BOLD, FILL_WHITE, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 6, float(rec["predicted_reviews"])), FONT_DATA, FILL_WHITE, ALIGN_RIGHT, "0.00")
        _style_cell(ws.cell(r, 7, float(rec["residual_reviews"])), FONT_AMBER, FILL_AMBER, ALIGN_RIGHT, "+#,##0.00;-#,##0.00;0.00")
        _style_cell(ws.cell(r, 8, note), FONT_DATA, FILL_WHITE, ALIGN_LEFT)
        for col_m in range(9, 13):
            ws.cell(r, col_m).border = BORDER_CELL
        ws.row_dimensions[r].height = 28

    _auto_fit_columns(ws, min_w=9.5, max_w=28.0, skip_rows=(1, 2, sen_r, box_r))
    ws.column_dimensions["B"].width = 30.0
    return n


def _pick_default_blue_ocean(blue_ocean_df: pd.DataFrame, store_df: pd.DataFrame) -> Dict[str, Any]:
    """Pick highest-ranked blue-ocean grid whose proxy features lie inside 30-store Min..Max bounds."""
    bounds = {c: (float(store_df[c].min()), float(store_df[c].max())) for c, _, _ in FEATURE_META}
    col_map = {
        "office_500m": "office_poi_count",
        "residential_500m": "residential_poi_count",
        "metro_500m": "metro_count",
        "nearest_metro_m": "nearest_metro_m",
        "competitor_500m": "competitor_count",
        "luckin_500m": "luckin_count",
    }
    if not blue_ocean_df.empty:
        for _, row in blue_ocean_df.iterrows():
            vals = {k: float(row[v]) if not pd.isna(row[v]) else 3000.0 for k, v in col_map.items()}
            if all(bounds[k][0] <= vals[k] <= bounds[k][1] for k in bounds):
                return {"grid_id": str(row["grid_id"]), "subdistrict_cn": str(row["subdistrict_cn"]), **vals}
        first = blue_ocean_df.iloc[0]
        vals = {k: float(first[v]) if not pd.isna(first[v]) else 3000.0 for k, v in col_map.items()}
        return {"grid_id": str(first["grid_id"]), "subdistrict_cn": str(first["subdistrict_cn"]), **vals}
    return {
        "grid_id": "SAMPLE_MEDIAN", "subdistrict_cn": "样本中位参考",
        **{k: round(float(store_df[k].median()), 1) for k, _, _ in FEATURE_META},
    }


def _build_sheet5_simulator(ws, store_df: pd.DataFrame, blue_ocean_df: pd.DataFrame, n_stores: int) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A4"
    s1, s4 = _q(SHEET_PARAMS), _q(SHEET_REGRESSION)
    s_end = 4 + n_stores
    default_site = _pick_default_blue_ocean(blue_ocean_df, store_df)

    _banner(
        ws, 9,
        "瑞幸咖啡候选新址 500m 销量热度预估模拟器（交互式决策工具）",
        f"浅蓝色单元格为候选新址输入区（默认预填蓝海网格 {default_site['grid_id']} / {default_site['subdistrict_cn']} 参数），自动联动 Sheet 1 OLS 系数输出热度预估与边界告警。",
    )
    _section_bar(ws, 4, 9, f"一、候选新址 500m 环境参数输入区（默认参考：{default_site['grid_id']} {default_site['subdistrict_cn']}）")
    _write_headers(ws, 5, ["参数字段", "变量说明", "新址输入值\n(可调)", "OLS 系数\n(引用Sheet1)", "分项贡献\n(log1p)", "30家样本\nMin", "30家样本\nMedian", "30家样本\nMax", "外推边界检查\n(公式)"])

    s4_cols = ["G", "H", "I", "J", "K", "L"]
    for idx, ((key, cn_name, _), s4_col) in enumerate(zip(FEATURE_META, s4_cols)):
        r = 6 + idx
        s1_r = 23 + idx
        fill = FILL_ZEBRA if idx % 2 else FILL_WHITE
        val = round(float(default_site[key]), 1) if key == "nearest_metro_m" else int(round(float(default_site[key])))
        fmt_in = "#,##0.0" if key == "nearest_metro_m" else "#,##0"
        _style_cell(ws.cell(r, 1, key), FONT_BOLD, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 2, cn_name), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 3, val), FONT_INPUT, FILL_INPUT, ALIGN_RIGHT, fmt_in, BORDER_INPUT)
        _style_cell(ws.cell(r, 4, f"={s1}!C{s1_r}"), FONT_DATA, fill, ALIGN_RIGHT, "0.000000")
        _style_cell(ws.cell(r, 5, f"=C{r}*D{r}"), FONT_BOLD, fill, ALIGN_RIGHT, "0.0000")
        _style_cell(ws.cell(r, 6, f"=MIN({s4}!{s4_col}$5:{s4_col}${s_end})"), FONT_DATA, fill, ALIGN_RIGHT, fmt_in)
        _style_cell(ws.cell(r, 7, f"=MEDIAN({s4}!{s4_col}$5:{s4_col}${s_end})"), FONT_DATA, fill, ALIGN_RIGHT, "0.0")
        _style_cell(ws.cell(r, 8, f"=MAX({s4}!{s4_col}$5:{s4_col}${s_end})"), FONT_DATA, fill, ALIGN_RIGHT, fmt_in)
        _style_cell(ws.cell(r, 9, f'=IF(AND(C{r}>=F{r},C{r}<=H{r}),"OK (样本内)","注意: 超出样本边界")'), FONT_GREEN, fill, ALIGN_CENTER)

    # Intercept row
    _style_cell(ws.cell(12, 1, "const"), FONT_BOLD, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    _style_cell(ws.cell(12, 2, "模型截距项 (基准水平)"), FONT_DATA, FILL_TOTAL, ALIGN_LEFT, border=BORDER_TOTAL)
    _style_cell(ws.cell(12, 3, 1), FONT_DATA, FILL_TOTAL, ALIGN_RIGHT, "0", BORDER_TOTAL)
    _style_cell(ws.cell(12, 4, f"={s1}!C22"), FONT_DATA, FILL_TOTAL, ALIGN_RIGHT, "0.000000", BORDER_TOTAL)
    _style_cell(ws.cell(12, 5, "=C12*D12"), FONT_BOLD, FILL_TOTAL, ALIGN_RIGHT, "0.0000", BORDER_TOTAL)
    for c_i in (6, 7, 8):
        _style_cell(ws.cell(12, c_i, "-"), FONT_DATA, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)
    _style_cell(ws.cell(12, 9, "固定基准项"), FONT_DATA, FILL_TOTAL, ALIGN_CENTER, border=BORDER_TOTAL)

    # Section 2: Simulation Output
    _section_bar(ws, 14, 9, "二、新址销量热度预估输出与拓展建议（全公式自动计算）")
    _write_headers(ws, 15, ["输出指标", "计算说明", "模拟结果 (公式)", "决策解读与参考标准 (D:I 合并)"])
    ws.merge_cells("D15:I15")
    outputs = [
        ("预测 log1p(评论数)", "截距 + 6 项特征贡献加总", "=SUM(E6:E12)", "0.0000", "OLS 主模型线性预测输出（对数空间）"),
        ("预测评论热度 (条)", "=MAX(0, EXP(pred_log) - 1)", "=MAX(0,EXP(C16)-1)", "#,##0.00", "作为候选点位相对销量热度代理指标（非绝对月单量）"),
        ("相对30家样本分位", "预测热度在30家实测中的分位", f'=COUNTIF({s4}!$M$5:$M${s_end},"<="&C17)/COUNT({s4}!$M$5:$M${s_end})', "0.0%", "分位越高代表相对现有门店表现越优（0%–100%）"),
        ("相对样本中位数倍率", "预测热度 / 30家样本实测中位数", f"=IF(MEDIAN({s4}!$M$5:$M${s_end})=0,0,C17/MEDIAN({s4}!$M$5:$M${s_end}))", '0.00"x"', ">1.00x 表示高于南山抽样瑞幸门店中位热度"),
        ("外推风险提示", "校验6项输入是否落入样本区间", '=IF(COUNTIF(I6:I11,"注意*")=0,"低风险 (全指标在样本区间内)","中/高风险 ("&COUNTIF(I6:I11,"注意*")&"项超界，谨防外推失真)")', None, "超界输入易引发线性外推误差，须结合实地踏勘校验"),
        ("综合拓展建议等级", "基于样本分位给出分级建议", '=IF(C18>=0.75,"S-优先推荐落地 (Top25%高热度)",IF(C18>=0.5,"A-建议重点踏勘 (中高热度)",IF(C18>=0.25,"B-谨慎评估/需强点位加持","C-暂缓拓展 (后25%低热度)")))', None, ">=75% 优先推荐；50%-75% 重点踏勘；25%-50% 谨慎；<25% 暂缓"),
    ]
    for idx, (label, desc, formula, fmt, note) in enumerate(outputs):
        r = 16 + idx
        ws.merge_cells(f"D{r}:I{r}")
        hi = idx in (1, 5)
        fill = FILL_SOFT_BLUE if hi else (FILL_ZEBRA if idx % 2 else FILL_WHITE)
        _style_cell(ws.cell(r, 1, label), FONT_BOLD, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 2, desc), FONT_DATA, fill, ALIGN_LEFT)
        _style_cell(ws.cell(r, 3, formula), FONT_INPUT if hi else FONT_BOLD, fill, ALIGN_RIGHT if fmt else ALIGN_CENTER, fmt)
        _style_cell(ws.cell(r, 4, note), FONT_DATA, fill, ALIGN_LEFT)
        for col_m in range(5, 10):
            ws.cell(r, col_m).border = BORDER_CELL

    # Section 3: Top 5 Blue-Ocean Batch Simulation Reference
    _section_bar(ws, 23, 9, "三、Top 5 蓝海空白网格批量模拟参考（1km 网格特征作为 500m 代理输入对照）")
    _write_headers(ws, 24, ["网格ID", "所属街道", "写字楼", "住宅", "地铁口", "最近地铁(m)", "竞品数", "预测评论热度(公式)", "边界校验(公式)"])
    top5_bo = blue_ocean_df.head(5).reset_index(drop=True)
    for idx, (_, row) in enumerate(top5_bo.iterrows()):
        r = 25 + idx
        fill = FILL_ZEBRA if idx % 2 else FILL_WHITE
        n_m = 3000.0 if pd.isna(row["nearest_metro_m"]) else float(row["nearest_metro_m"])
        _style_cell(ws.cell(r, 1, str(row["grid_id"])), FONT_BOLD, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 2, str(row["subdistrict_cn"])), FONT_DATA, fill, ALIGN_CENTER)
        _style_cell(ws.cell(r, 3, int(row["office_poi_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 4, int(row["residential_poi_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 5, int(row["metro_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        _style_cell(ws.cell(r, 6, n_m), FONT_DATA, fill, ALIGN_RIGHT, "#,##0.0")
        _style_cell(ws.cell(r, 7, int(row["competitor_count"])), FONT_DATA, fill, ALIGN_RIGHT, "#,##0")
        pred_f = (
            f"=MAX(0,EXP({s1}!$C$22+C{r}*{s1}!$C$23+D{r}*{s1}!$C$24"
            f"+E{r}*{s1}!$C$25+F{r}*{s1}!$C$26+G{r}*{s1}!$C$27+0*{s1}!$C$28)-1)"
        )
        _style_cell(ws.cell(r, 8, pred_f), FONT_BOLD, FILL_SOFT_BLUE, ALIGN_RIGHT, "#,##0.00")
        chk_f = f'=IF(AND(C{r}>=$F$6,C{r}<=$H$6,D{r}>=$F$7,D{r}<=$H$7,E{r}>=$F$8,E{r}<=$H$8,F{r}>=$F$9,F{r}<=$H$9,G{r}>=$F$10,G{r}<=$H$10),"样本内","含超界特征")'
        _style_cell(ws.cell(r, 9, chk_f), FONT_DATA, fill, ALIGN_CENTER)

    _auto_fit_columns(ws, min_w=10.5, max_w=34.0, skip_rows=(1, 2, 4, 14, 23))
    ws.column_dimensions["C"].width = 24.0
    ws.column_dimensions["I"].width = 22.0


def build_excel_workbook(
    summary: Dict[str, Any],
    store_df: pd.DataFrame,
    blue_ocean_df: pd.DataFrame,
    db_path: Path,
    out_xlsx: Path,
) -> Path:
    """Build the 5-sheet dynamic Excel site-selection workbook and save to `out_xlsx`."""
    conn = sqlite3.connect(db_path)
    try:
        grids_df = pd.read_sql_query(
            """SELECT g.grid_id, g.subdistrict_cn, g.land_area_km2, g.est_population, g.pop_density,
                      g.office_poi_count, g.residential_poi_count, g.metro_count, g.nearest_metro_m,
                      g.competitor_count, g.luckin_count, gs.total_score
               FROM grids_1km g JOIN grid_scores gs ON g.grid_id = gs.grid_id
               ORDER BY gs.total_score DESC, g.grid_id ASC""",
            conn,
        )
        sub_df = pd.read_sql_query(
            """SELECT s.subdistrict_cn, s.key_zones, s.population,
                      COALESCE(SUM(g.luckin_count), 0) AS luckin_n
               FROM subdistricts s
               LEFT JOIN grids_1km g ON s.subdistrict_cn = g.subdistrict_cn
               GROUP BY s.subdistrict_cn
               ORDER BY luckin_n DESC, s.population DESC""",
            conn,
        )
    finally:
        conn.close()

    wb = Workbook()
    ws1 = wb.active
    ws1.title = SHEET_PARAMS
    ws2 = wb.create_sheet(SHEET_GRIDS)
    ws3 = wb.create_sheet(SHEET_SUBDISTRICTS)
    ws4 = wb.create_sheet(SHEET_REGRESSION)
    ws5 = wb.create_sheet(SHEET_SIMULATOR)

    n_grids = _build_sheet2_grids(ws2, grids_df)
    _build_sheet1_params(ws1, summary, n_grids)
    _build_sheet3_subdistricts(ws3, sub_df, n_grids)
    n_stores = _build_sheet4_regression(ws4, store_df, summary)
    _build_sheet5_simulator(ws5, store_df, blue_ocean_df, n_stores)

    out_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_xlsx)
    return out_xlsx


_EXCEL_ERROR_TOKENS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
_SHEET_REF_RE = re.compile(r"'([^']+)'!")


def validate_workbook_formulas(xlsx_path: Path, db_path: Path) -> Dict[str, Any]:
    """Audit every formula across all 5 sheets and verify exact numerical match vs SQLite."""
    wb = load_workbook(xlsx_path, data_only=False)
    assert tuple(wb.sheetnames) == ALL_SHEETS, f"Unexpected sheets: {wb.sheetnames}"
    sheet_set = set(wb.sheetnames)

    formula_counts: Dict[str, int] = {}
    syntax_errors: List[str] = []
    for name in wb.sheetnames:
        ws = wb[name]
        f_cnt = 0
        for row in ws.iter_rows():
            for cell in row:
                val = cell.value
                if not isinstance(val, str):
                    continue
                for err in _EXCEL_ERROR_TOKENS:
                    if err in val:
                        syntax_errors.append(f"{name}!{cell.coordinate}: error token {err}")
                if val.startswith("="):
                    f_cnt += 1
                    if val.count("(") != val.count(")"):
                        syntax_errors.append(f"{name}!{cell.coordinate}: unbalanced parens")
                    if val.count('"') % 2 != 0:
                        syntax_errors.append(f"{name}!{cell.coordinate}: unbalanced quotes")
                    for ref_sheet in _SHEET_REF_RE.findall(val):
                        if ref_sheet not in sheet_set:
                            syntax_errors.append(f"{name}!{cell.coordinate}: bad sheet ref {ref_sheet}")
        formula_counts[name] = f_cnt

    # Independent numerical verification using Sheet 1 parameters + Sheet 2/4/5 raw values
    ws1, ws2, ws4, ws5 = wb[SHEET_PARAMS], wb[SHEET_GRIDS], wb[SHEET_REGRESSION], wb[SHEET_SIMULATOR]
    weights = [float(ws1[f"C{r}"].value) for r in (6, 7, 8, 9)]
    weight_sum = sum(weights)
    thr_s, thr_a, thr_b = float(ws1["B14"].value), float(ws1["B15"].value), float(ws1["B16"].value)
    betas = [float(ws1[f"C{r}"].value) for r in range(22, 29)]

    # Read Sheet 2 raw data rows
    s2_rows = []
    r = 5
    while ws2.cell(r, 1).value not in (None, "合计 / 均值"):
        s2_rows.append({
            "grid_id": str(ws2.cell(r, 1).value),
            "pop_density": float(ws2.cell(r, 5).value),
            "office": float(ws2.cell(r, 6).value),
            "nearest_metro_m": float(ws2.cell(r, 9).value),
            "comp": float(ws2.cell(r, 10).value),
            "luckin": int(ws2.cell(r, 11).value),
        })
        r += 1
    df2 = pd.DataFrame(s2_rows)
    mm = lambda s: (s - s.min()) / (s.max() - s.min()) if (s.max() - s.min()) > 1e-12 else pd.Series(0.0, index=s.index)
    metro_prox = 1.0 / (1.0 + df2["nearest_metro_m"] / 500.0)
    calc_tot = (weights[0] * mm(df2["pop_density"]) + weights[1] * mm(df2["office"])
                + weights[2] * mm(metro_prox) + weights[3] * mm(df2["comp"])).round(4)
    n2 = len(calc_tot)
    calc_pct = np.array([((calc_tot < v).sum() + 1) / n2 for v in calc_tot])
    calc_grade = np.where(calc_pct >= thr_s, "S", np.where(calc_pct >= thr_a, "A", np.where(calc_pct >= thr_b, "B", "C")))
    calc_gap = ((np.isin(calc_grade, ["S", "A"])) & (df2["luckin"] == 0)).astype(int)

    # Read Sheet 4 raw data rows
    s4_rows = []
    r = 5
    while ws4.cell(r, 1).value not in (None, "样本均值"):
        s4_rows.append({
            "store_id": str(ws4.cell(r, 1).value),
            "x": [float(ws4.cell(r, c).value) for c in range(7, 13)],
            "actual": float(ws4.cell(r, 13).value),
        })
        r += 1
    is_log_s4 = "EXP(" in str(ws4["Q5"].value or "")
    s4_pred_map = {}
    s4_resid_map = {}
    for item in s4_rows:
        plog = betas[0] + sum(b * x for b, x in zip(betas[1:], item["x"]))
        pred = round(max(0.0, float(np.exp(plog)) - 1.0), 2) if is_log_s4 else round(float(plog), 2)
        s4_pred_map[item["store_id"]] = pred
        s4_resid_map[item["store_id"]] = round(item["actual"] - pred, 2)

    # Sheet 5 simulator default evaluation
    sim_x = [float(ws5[f"C{rr}"].value) for rr in range(6, 12)]
    sim_log = betas[0] + sum(b * x for b, x in zip(betas[1:], sim_x))
    sim_pred = max(0.0, float(np.exp(sim_log)) - 1.0) if is_log_s4 else max(0.0, float(sim_log))

    conn = sqlite3.connect(db_path)
    try:
        db_gs = pd.read_sql_query("SELECT grid_id, total_score, grade, luckin_gap_flag FROM grid_scores", conn)
        db_bf = pd.read_sql_query("SELECT store_id, predicted_reviews, residual_reviews FROM store_buffer_features", conn)
    finally:
        conn.close()

    m2 = pd.DataFrame({
        "grid_id": df2["grid_id"], "calc_tot": calc_tot, "calc_grade": calc_grade, "calc_gap": calc_gap,
    }).merge(db_gs, on="grid_id", how="inner")
    max_grid_err = float((m2["calc_tot"] - m2["total_score"]).abs().max())
    grade_mismatches = int((m2["calc_grade"] != m2["grade"]).sum())
    gap_mismatches = int((m2["calc_gap"] != m2["luckin_gap_flag"]).sum())

    db_bf["calc_pred"] = db_bf["store_id"].map(s4_pred_map)
    db_bf["calc_resid"] = db_bf["store_id"].map(s4_resid_map)
    max_pred_err = float((db_bf["calc_pred"] - db_bf["predicted_reviews"]).abs().max())
    max_resid_err = float((db_bf["calc_resid"] - db_bf["residual_reviews"]).abs().max())

    return {
        "sheets": list(wb.sheetnames),
        "formula_counts": formula_counts,
        "total_formulas": sum(formula_counts.values()),
        "syntax_errors": syntax_errors,
        "weight_sum": round(weight_sum, 6),
        "n_grids_checked": len(m2),
        "sheet2_max_total_score_err": max_grid_err,
        "sheet2_grade_mismatches": grade_mismatches,
        "sheet2_gap_mismatches": gap_mismatches,
        "n_stores_checked": len(db_bf),
        "sheet4_max_pred_err": max_pred_err,
        "sheet4_max_resid_err": max_resid_err,
        "sheet5_default_pred_log1p": round(sim_log, 4),
        "sheet5_default_pred_reviews": round(sim_pred, 2),
    }
