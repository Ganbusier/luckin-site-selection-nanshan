"""Shared SVG primitives, native Table/Chart/Formula builders, and preset shape helpers."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

PPT_PY = Path("/Users/ganbusier/.ppt-master/venv/bin/python")
SKILL_DIR = Path("/Users/ganbusier/.orca/bots/bot-2/skills/ppt-master")

# Luckin Consulting Brand Palette
NAVY = "#0022AB"
BLUE2 = "#1D39C4"
BLUE_MID = "#3B82F6"
BLUE_BG = "#EEF2FF"
DARK = "#0F172A"
GOLD = "#C89B3C"
GOLD_VIVID = "#D97706"
GOLD_BG = "#FEF3C7"
BG = "#F8FAFC"
WHITE = "#FFFFFF"
BORDER = "#E2E8F0"
BORDER_DARK = "#CBD5E1"
TEXT = "#1E293B"
MUTED = "#64748B"
ROW_BAND = "#F1F5F9"
GREEN = "#00704A"
ORANGE = "#EA580C"
RED = "#DC2626"

FONT_FAMILY = "Microsoft YaHei, PingFang SC, Arial, sans-serif"
TABLE_FONT = "Microsoft YaHei"


def esc(val: Any) -> str:
    return escape(str(val), {'"': "&quot;", "'": "&apos;"})


def json_meta(payload: Dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return f'<metadata type="application/json">{escape(raw)}</metadata>'


def svg_doc(body: str, page_role: str = "content", bg_fill: str = BG, defs: str = "") -> str:
    defs_block = f"<defs>{defs}</defs>\n" if defs else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720" '
        f'lang="zh-CN" font-family="{FONT_FAMILY}" data-pptx-page-role="{page_role}">\n'
        f"{defs_block}"
        f'<rect id="bg" x="0" y="0" width="1280" height="720" fill="{bg_fill}" data-pptx-role="background"/>\n'
        f"{body}\n</svg>\n"
    )


def multiline_text(
    x: float, y: float, lines: Sequence[str], font_size: float, fill: str = TEXT,
    weight: str = "normal", anchor: str = "start", dy_ratio: float = 1.42,
) -> str:
    if not lines:
        return ""
    dy = round(font_size * dy_ratio, 1)
    attrs = f'x="{x}" y="{y}" font-size="{font_size}" fill="{fill}"'
    if weight != "normal":
        attrs += f' font-weight="{weight}"'
    if anchor != "start":
        attrs += f' text-anchor="{anchor}"'
    if len(lines) == 1:
        return f"<text {attrs}>{esc(lines[0])}</text>"
    parts = [esc(lines[0])]
    for ln in lines[1:]:
        parts.append(f'<tspan x="{x}" dy="{dy}">{esc(ln)}</tspan>')
    return f'<text {attrs}>{"".join(parts)}</text>'


def page_chrome(page_num: int, kicker: str, title: str, subtitle: str = "", source: str = "") -> str:
    hdr_h = 84 if subtitle else 66
    div_y = 22 + hdr_h
    sub_el = f'<text x="48" y="92" font-size="13" fill="{MUTED}">{esc(subtitle)}</text>' if subtitle else ""
    header = (
        f'<g id="header" data-pptx-role="header" data-pptx-bounds="48 20 1184 {hdr_h + 4}">\n'
        f'  <rect x="48" y="24" width="4" height="16" rx="2" fill="{GOLD}"/>\n'
        f'  <text x="60" y="37" font-size="13" font-weight="bold" fill="{GOLD}">{esc(kicker)}</text>\n'
        f'  <text x="48" y="69" font-size="23" font-weight="bold" fill="{DARK}">{esc(title)}</text>\n'
        f'  {sub_el}\n'
        f'  <line x1="48" y1="{div_y}" x2="1232" y2="{div_y}" stroke="{BORDER}" stroke-width="1.2"/>\n'
        f"</g>"
    )
    src_txt = source or "深圳南山区瑞幸咖啡网络规划与选址研究 · 数据源自 luckin_nanshan.db 与 Stage 3 建模产出"
    footer = (
        f'<g id="footer" data-pptx-role="footer" data-pptx-bounds="48 678 1184 28">\n'
        f'  <line x1="48" y1="680" x2="1232" y2="680" stroke="{BORDER}" stroke-width="1"/>\n'
        f'  <text x="48" y="700" font-size="11" fill="{MUTED}">{esc(src_txt)}</text>\n'
        f'  <text x="1232" y="700" font-size="12" font-weight="bold" fill="{NAVY}" text-anchor="end">{page_num:02d} / 17</text>\n'
        f"</g>"
    )
    return header + "\n" + footer


def render_presets_batch(specs: List[Dict[str, Any]]) -> List[str]:
    """Invoke ppt-master's preset_shape_svg.py render-batch once for atomic native presets."""
    proc = subprocess.run(
        [str(PPT_PY), str(SKILL_DIR / "scripts" / "preset_shape_svg.py"), "render-batch", "--input", "-"],
        input=json.dumps(specs),
        text=True,
        capture_output=True,
        check=True,
    )
    out = proc.stdout.strip()
    # Split atomic top-level <g ...>...</g> fragments returned on stdout
    frags: List[str] = []
    cur: List[str] = []
    for line in out.splitlines():
        if line.startswith("<g ") and cur:
            frags.append("\n".join(cur))
            cur = [line]
        else:
            cur.append(line)
    if cur:
        frags.append("\n".join(cur))
    return frags


def native_formula_block(
    gid: str, x: int, y: int, w: int, h: int, latex: str, preview_text: str,
    font_size: int = 22, color: str = NAVY, align: str = "center",
) -> str:
    """Emit a native OMML block formula group per native-formula.md §2.2."""
    meta = {
        "latex": latex, "display": "block", "font_size": font_size,
        "color": color, "align": align,
    }
    anchor = {"left": "start", "center": "middle", "right": "end"}[align]
    tx = x + 16 if align == "left" else (x + w / 2 if align == "center" else x + w - 16)
    ty = round(y + h * 0.62, 1)
    return (
        f'<g id="{gid}" data-pptx-replace-with="formula" data-pptx-x="{x}" data-pptx-y="{y}" '
        f'data-pptx-width="{w}" data-pptx-height="{h}" data-pptx-bounds="{x} {y} {w} {h}">\n'
        f"  {json_meta(meta)}\n"
        f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{BLUE_BG}" stroke="#BFDBFE" stroke-width="1"/>\n'
        f'  <text x="{tx}" y="{ty}" font-size="{font_size}" font-weight="bold" fill="{color}" text-anchor="{anchor}">{esc(preview_text)}</text>\n'
        f"</g>"
    )


def _cell_borders(bottom_color: str = BORDER, bottom_w: float = 0.8) -> Dict[str, Any]:
    none_b = {"style": "none"}
    return {
        "left": none_b, "right": none_b, "top": none_b,
        "bottom": {"style": "solid", "color": bottom_color, "width": bottom_w},
    }


def native_table(
    gid: str, x: int, y: int, w: int, h: int,
    columns: Sequence[str], rows: Sequence[Sequence[str]],
    col_weights: Sequence[float], aligns: Optional[Sequence[str]] = None,
    font_size: float = 12, header_font_size: float = 12,
    header_fill: str = NAVY, header_text: str = WHITE,
    band_fill: str = ROW_BAND, highlight_rows: Optional[Dict[int, str]] = None,
    bold_cols: Sequence[int] = (0,),
) -> str:
    """Emit a synchronized SVG-first native table (ppt-master.semantic-table.v2)."""
    ncols = len(columns)
    nrows = len(rows)
    al = list(aligns) if aligns else ["l"] * ncols
    hl = highlight_rows or {}
    w_sum = sum(col_weights)
    col_px = [w * cw / w_sum for cw in col_weights]
    hdr_h = max(30.0, min(38.0, h / (nrows + 1.15)))
    row_h = (h - hdr_h) / max(nrows, 1)
    row_heights = [round(hdr_h, 2)] + [round(row_h, 2)] * nrows

    hdr_cells = [
        {"text": str(c), "align": al[j], "bold": True, "color": header_text,
         "fill": header_fill, "borders": _cell_borders(header_fill, 1.0)}
        for j, c in enumerate(columns)
    ]
    body_cells = []
    for i, r in enumerate(rows):
        rfill = hl.get(i, band_fill if i % 2 == 1 else WHITE)
        row_objs = []
        for j, val in enumerate(r):
            is_b = j in bold_cols or i in hl
            txt_c = NAVY if (j == 0 and i in hl) else TEXT
            row_objs.append({
                "text": str(val), "align": al[j], "bold": is_b, "color": txt_c,
                "fill": rfill, "borders": _cell_borders(BORDER, 0.8),
            })
        body_cells.append(row_objs)

    payload = {
        "schema": "ppt-master.semantic-table.v2",
        "name": gid, "x": x, "y": y, "width": w, "height": h,
        "columns": hdr_cells, "rows": body_cells,
        "column_widths": [round(cw, 2) for cw in col_weights],
        "row_heights": row_heights,
        "style": {
            "font_family": TABLE_FONT, "font_size": font_size,
            "header_font_size": header_font_size, "band_row": False,
            "header_fill": header_fill, "header_text": header_text,
            "body_fill": WHITE, "body_text": TEXT, "band_fill": band_fill,
            "valign": "middle", "padding": {"top": 4, "right": 8, "bottom": 4, "left": 8},
        },
    }

    # Build matching SVG preview
    svg_parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{hdr_h:.1f}" fill="{header_fill}"/>'
    ]
    cx = float(x)
    for j, c in enumerate(columns):
        cw = col_px[j]
        tx, ta = _cell_tx(cx, cw, al[j])
        svg_parts.append(
            f'<text x="{tx:.1f}" y="{y + hdr_h * 0.64:.1f}" font-size="{header_font_size}" '
            f'font-weight="bold" fill="{header_text}" text-anchor="{ta}">{esc(c)}</text>'
        )
        cx += cw

    for i, r in enumerate(rows):
        ry = y + hdr_h + i * row_h
        rfill = hl.get(i, band_fill if i % 2 == 1 else WHITE)
        svg_parts.append(f'<rect x="{x}" y="{ry:.1f}" width="{w}" height="{row_h:.1f}" fill="{rfill}"/>')
        svg_parts.append(
            f'<line x1="{x}" y1="{ry + row_h:.1f}" x2="{x + w}" y2="{ry + row_h:.1f}" '
            f'stroke="{BORDER}" stroke-width="0.8"/>'
        )
        cx = float(x)
        for j, val in enumerate(r):
            cw = col_px[j]
            tx, ta = _cell_tx(cx, cw, al[j])
            is_b = j in bold_cols or i in hl
            txt_c = NAVY if (j == 0 and i in hl) else TEXT
            fw = ' font-weight="bold"' if is_b else ""
            svg_parts.append(
                f'<text x="{tx:.1f}" y="{ry + row_h * 0.63:.1f}" font-size="{font_size}"{fw} '
                f'fill="{txt_c}" text-anchor="{ta}">{esc(val)}</text>'
            )
            cx += cw

    inner = "\n  ".join(svg_parts)
    return (
        f'<g id="{gid}" data-pptx-replace-with="table" data-pptx-x="{x}" data-pptx-y="{y}" '
        f'data-pptx-width="{w}" data-pptx-height="{h}" data-pptx-bounds="{x} {y} {w} {h}">\n'
        f"  {json_meta(payload)}\n  {inner}\n</g>"
    )


def _cell_tx(cx: float, cw: float, align: str) -> Tuple[float, str]:
    if align == "r":
        return cx + cw - 8, "end"
    if align == "ctr":
        return cx + cw / 2, "middle"
    return cx + 8, "start"


def _fmt_num(v: float, fmt: str) -> str:
    if fmt == "0.00":
        return f"{v:.2f}"
    if fmt == "0.0":
        return f"{v:.1f}"
    return f"{int(round(v))}"


def native_bar_chart(
    gid: str, x: int, y: int, w: int, h: int,
    categories: Sequence[str], series: Sequence[Dict[str, Any]],
    title: str = "", chart_type: str = "bar", grouping: str = "stacked",
    vmin: float = 0.0, vmax: float = 100.0, major_unit: float = 20.0,
    num_fmt: str = "0", cat_label_w: int = 86, show_labels: bool = True,
) -> str:
    """Emit a synchronized SVG-first native bar or column chart (classic OOXML chart)."""
    is_bar = chart_type == "bar"
    colors = [s["color"] for s in series]
    pad_t = 52 if title else 34
    pad_l = cat_label_w + 10 if is_bar else 46
    pad_r = 34 if is_bar else 18
    pad_b = 30 if is_bar else 44
    px, py, pw, ph = x + pad_l, y + pad_t, w - pad_l - pad_r, h - pad_t - pad_b

    ticks: List[float] = []
    cur = vmin
    while cur <= vmax + 1e-9:
        ticks.append(round(cur, 4))
        cur += major_unit

    payload: Dict[str, Any] = {
        "name": gid, "type": chart_type, "grouping": grouping,
        "x": x, "y": y, "width": w, "height": h,
        "plot_area": {"x": px, "y": py, "width": pw, "height": ph},
        "categories": list(categories),
        "series": [{"name": s["name"], "values": [round(float(v), 4) for v in s["values"]]} for s in series],
        "show_legend": len(series) > 1,
        "legend_position": "top",
        "axes": {
            "category": {"visible": True, "label_position": "next_to", "font_size": 11, "color": TEXT},
            "value": {
                "visible": True, "minimum": vmin, "maximum": vmax, "major_unit": major_unit,
                "major_gridlines": True, "number_format": num_fmt, "font_size": 10, "color": MUTED,
            },
        },
        "style": {
            "colors": colors, "font_family": TABLE_FONT, "text_color": TEXT,
            "axis_color": BORDER_DARK, "grid_color": BORDER,
            "chart_area_fill": WHITE, "plot_area_fill": WHITE,
            "title_font_size": 13, "axis_font_size": 10.5, "legend_font_size": 10.5,
        },
    }
    if title:
        payload["title"] = {"text": title, "font_size": 13, "color": DARK}
    if show_labels:
        pos = "center" if grouping == "stacked" else "outside_end"
        payload["data_labels"] = {
            "show_value": True, "position": pos, "number_format": num_fmt,
            "font_size": 10, "color": WHITE if grouping == "stacked" else TEXT,
        }

    # Build matching SVG fallback
    parts = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{WHITE}" stroke="{BORDER}" stroke-width="1"/>']
    if title:
        parts.append(f'<text x="{x + 14}" y="{y + 22}" font-size="13" font-weight="bold" fill="{DARK}">{esc(title)}</text>')
    if len(series) > 1:
        lx = x + w - 14
        ly = y + (40 if title else 20)
        for s in reversed(series):
            lbl = s["name"]
            lw = len(lbl) * 10 + 24
            lx -= lw
            parts.append(f'<rect x="{lx:.1f}" y="{ly - 9:.1f}" width="10" height="10" rx="2" fill="{s["color"]}"/>')
            parts.append(f'<text x="{lx + 14:.1f}" y="{ly:.1f}" font-size="10.5" fill="{TEXT}">{esc(lbl)}</text>')

    area = [f'<g id="{gid}-chartArea">']
    span = vmax - vmin
    if is_bar:
        for t in ticks:
            gx = px + (t - vmin) / span * pw
            area.append(f'<line id="{gid}-grid-{len(area)}" x1="{gx:.1f}" y1="{py}" x2="{gx:.1f}" y2="{py + ph}" stroke="{BORDER}" stroke-width="0.8"/>')
            area.append(f'<text x="{gx:.1f}" y="{py + ph + 16}" font-size="10" fill="{MUTED}" text-anchor="middle">{_fmt_num(t, num_fmt)}</text>')
        zero_x = px + (0 - vmin) / span * pw
        area.append(f'<line id="{gid}-axis-y" x1="{zero_x:.1f}" y1="{py}" x2="{zero_x:.1f}" y2="{py + ph}" stroke="{BORDER_DARK}" stroke-width="1.2"/>')
        area.append(f"<!-- chart-plot-area: object={gid} | {px},{py},{px + pw},{py + ph} -->")
        slot = ph / max(len(categories), 1)
        for ci, cat in enumerate(categories):
            cy = py + ci * slot
            area.append(f'<text x="{px - 8}" y="{cy + slot * 0.58:.1f}" font-size="11" fill="{TEXT}" text-anchor="end">{esc(cat)}</text>')
            if grouping == "stacked":
                acc = 0.0
                bh = slot * 0.62
                by = cy + (slot - bh) / 2
                for s in series:
                    val = float(s["values"][ci])
                    bw = val / span * pw
                    bx = px + (acc - vmin) / span * pw
                    if bw > 0.5:
                        area.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{s["color"]}"/>')
                        if show_labels and bw >= 22:
                            area.append(f'<text x="{bx + bw / 2:.1f}" y="{by + bh * 0.68:.1f}" font-size="10" fill="{WHITE}" text-anchor="middle">{_fmt_num(val, num_fmt)}</text>')
                    acc += val
            else:
                bh = (slot * 0.72) / len(series)
                for si, s in enumerate(series):
                    val = float(s["values"][ci])
                    by = cy + slot * 0.14 + si * bh
                    x0 = px + (min(0.0, val) - vmin) / span * pw
                    bw = abs(val) / span * pw
                    area.append(f'<rect x="{x0:.1f}" y="{by:.1f}" width="{max(bw, 1.0):.1f}" height="{bh - 1.5:.1f}" fill="{s["color"]}"/>')
                    if show_labels:
                        tx = x0 + bw + 4 if val >= 0 else x0 - 4
                        ta = "start" if val >= 0 else "end"
                        area.append(f'<text x="{tx:.1f}" y="{by + bh * 0.68:.1f}" font-size="10" fill="{TEXT}" text-anchor="{ta}">{_fmt_num(val, num_fmt)}</text>')
    else:
        for t in ticks:
            gy = py + ph - (t - vmin) / span * ph
            area.append(f'<line id="{gid}-grid-{len(area)}" x1="{px}" y1="{gy:.1f}" x2="{px + pw}" y2="{gy:.1f}" stroke="{BORDER}" stroke-width="0.8"/>')
            area.append(f'<text x="{px - 6}" y="{gy + 3.5:.1f}" font-size="10" fill="{MUTED}" text-anchor="end">{_fmt_num(t, num_fmt)}</text>')
        area.append(f'<line id="{gid}-axis-x" x1="{px}" y1="{py + ph}" x2="{px + pw}" y2="{py + ph}" stroke="{BORDER_DARK}" stroke-width="1.2"/>')
        area.append(f"<!-- chart-plot-area: object={gid} | {px},{py},{px + pw},{py + ph} -->")
        slot = pw / max(len(categories), 1)
        for ci, cat in enumerate(categories):
            cx = px + ci * slot
            area.append(f'<text x="{cx + slot / 2:.1f}" y="{py + ph + 18}" font-size="11" fill="{TEXT}" text-anchor="middle">{esc(cat)}</text>')
            bw = (slot * 0.62) / len(series)
            for si, s in enumerate(series):
                val = float(s["values"][ci])
                bx = cx + slot * 0.19 + si * bw
                bh = (val - vmin) / span * ph
                by = py + ph - bh
                area.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw - 3:.1f}" height="{bh:.1f}" fill="{s["color"]}"/>')
                if show_labels:
                    area.append(f'<text x="{bx + (bw - 3) / 2:.1f}" y="{by - 5:.1f}" font-size="10" font-weight="bold" fill="{TEXT}" text-anchor="middle">{_fmt_num(val, num_fmt)}</text>')
    area.append("</g>")
    parts.extend(area)
    return (
        f'<g id="{gid}" data-pptx-replace-with="chart" data-pptx-x="{x}" data-pptx-y="{y}" '
        f'data-pptx-width="{w}" data-pptx-height="{h}" data-pptx-bounds="{x} {y} {w} {h}">\n'
        f"  {json_meta(payload)}\n  " + "\n  ".join(parts) + "\n</g>"
    )
