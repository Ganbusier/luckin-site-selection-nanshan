"""Shared CSS theme and 16:9 slide shell helpers for the 14-page consulting report."""

from __future__ import annotations

import html
from typing import Any

REPORT_CSS = """
@page { size: 1280px 720px; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1280px; background: #E2E8F0; color: #1E293B;
  font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "STHeiti", sans-serif;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
.slide {
  width: 1280px; height: 720px; position: relative; overflow: hidden;
  background: #F8FAFC; color: #1E293B;
  display: flex; flex-direction: column;
  page-break-after: always; break-after: page;
}
.slide:last-child { page-break-after: auto; break-after: auto; }
.slide-header {
  height: 62px; padding: 10px 32px 8px; background: #FFFFFF;
  border-bottom: 2.5px solid #0022AB;
  display: flex; justify-content: space-between; align-items: center; flex-shrink: 0;
}
.hdr-left { display: flex; flex-direction: column; gap: 2px; max-width: 960px; }
.hdr-kicker {
  font-size: 10.5px; font-weight: 700; color: #1D39C4; letter-spacing: 0.6px;
  display: flex; align-items: center; gap: 8px;
}
.hdr-kicker::before {
  content: ""; display: inline-block; width: 14px; height: 3px; background: #C89B3C;
}
.hdr-title { font-size: 19px; font-weight: 700; color: #0F172A; line-height: 1.2; }
.hdr-right { text-align: right; display: flex; flex-direction: column; align-items: flex-end; gap: 3px; }
.hdr-sub { font-size: 11px; color: #475569; max-width: 245px; line-height: 1.25; }
.hdr-pill {
  background: #EEF2FF; color: #0022AB; border: 1px solid #C7D2FE;
  font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 999px;
}
.slide-body {
  flex: 1; padding: 12px 32px 10px; display: flex; flex-direction: column;
  gap: 10px; min-height: 0; overflow: hidden;
}
.slide-footer {
  height: 28px; padding: 0 32px; background: #FFFFFF; border-top: 1px solid #E2E8F0;
  display: flex; justify-content: space-between; align-items: center;
  font-size: 10px; color: #64748B; flex-shrink: 0;
}
.ftr-page { font-weight: 700; color: #0022AB; font-size: 11px; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; min-height: 0; }
.grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; min-height: 0; }
.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; min-height: 0; }
.split-38-62 { display: grid; grid-template-columns: 38fr 62fr; gap: 12px; flex: 1; min-height: 0; }
.split-42-58 { display: grid; grid-template-columns: 42fr 58fr; gap: 12px; flex: 1; min-height: 0; }
.split-58-42 { display: grid; grid-template-columns: 58fr 42fr; gap: 12px; flex: 1; min-height: 0; }
.card {
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px;
  padding: 10px 13px; display: flex; flex-direction: column; gap: 6px; min-height: 0;
}
.card-tint {
  background: #EEF2FF; border: 1px solid #C7D2FE; border-radius: 8px;
  padding: 10px 13px; display: flex; flex-direction: column; gap: 5px; min-height: 0;
}
.card-gold {
  background: #FFFBEB; border: 1px solid #FDE68A; border-left: 4px solid #C89B3C;
  border-radius: 8px; padding: 9px 12px; display: flex; flex-direction: column; gap: 4px;
}
.card-navy {
  background: linear-gradient(135deg, #0022AB 0%, #1D39C4 100%);
  color: #FFFFFF; border-radius: 8px; padding: 11px 14px;
  display: flex; flex-direction: column; gap: 5px;
}
.sec-title {
  font-size: 13px; font-weight: 700; color: #0022AB;
  border-left: 3.5px solid #C89B3C; padding-left: 8px; line-height: 1.25;
}
.kpi-card {
  background: #FFFFFF; border: 1px solid #E2E8F0; border-top: 3.5px solid #0022AB;
  border-radius: 8px; padding: 10px 14px; display: flex; flex-direction: column; gap: 3px;
}
.kpi-card.gold { border-top-color: #C89B3C; }
.kpi-lbl { font-size: 11px; font-weight: 600; color: #64748B; }
.kpi-val { font-size: 26px; font-weight: 800; color: #0022AB; line-height: 1.15; }
.kpi-card.gold .kpi-val { color: #B45309; }
.kpi-sub { font-size: 10.5px; color: #475569; line-height: 1.3; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 11px; }
table.tbl th {
  background: #0022AB; color: #FFFFFF; font-weight: 600;
  padding: 5px 7px; text-align: left; border: 1px solid #1D39C4; white-space: nowrap;
}
table.tbl td {
  padding: 4.5px 7px; border: 1px solid #E2E8F0; color: #1E293B; vertical-align: middle;
}
table.tbl tr:nth-child(even) td { background: #F8FAFC; }
table.tbl tr.hl td { background: #EEF2FF; font-weight: 700; color: #0022AB; }
table.tbl .num { text-align: right; font-variant-numeric: tabular-nums; }
table.tbl .ctr { text-align: center; }
.badge {
  display: inline-block; padding: 1.5px 7px; border-radius: 999px;
  font-size: 10px; font-weight: 700; white-space: nowrap;
}
.b-blue { background: #EEF2FF; color: #0022AB; border: 1px solid #C7D2FE; }
.b-gold { background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }
.b-green { background: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; }
.b-red { background: #FEE2E2; color: #991B1B; border: 1px solid #FECACA; }
.b-slate { background: #F1F5F9; color: #475569; border: 1px solid #CBD5E1; }
.fig-wrap {
  background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 8px;
  padding: 6px; display: flex; flex-direction: column; align-items: center;
  justify-content: center; overflow: hidden; min-height: 0; flex: 1;
}
.fig-wrap img { max-width: 100%; max-height: 100%; object-fit: contain; display: block; }
.fig-cap { font-size: 10px; color: #64748B; margin-top: 3px; text-align: center; }
.bullets { list-style: none; display: flex; flex-direction: column; gap: 5px; font-size: 11.5px; line-height: 1.42; }
.bullets li { padding-left: 12px; position: relative; }
.bullets li::before {
  content: "•"; position: absolute; left: 0; color: #C89B3C; font-weight: 800;
}
.cover-slide {
  background: linear-gradient(135deg, #001466 0%, #0022AB 58%, #1D39C4 100%);
  color: #FFFFFF; padding: 40px 48px 30px; justify-content: space-between;
}
.cover-accent-bar { width: 84px; height: 5px; background: #C89B3C; border-radius: 3px; }
code {
  font-family: "SF Mono", "Menlo", monospace; font-size: 0.92em;
  background: rgba(0, 34, 171, 0.07); color: #0022AB;
  padding: 0.5px 4px; border-radius: 3px;
}
.card-navy code { background: rgba(255, 255, 255, 0.16); color: #FDE68A; }
"""


def esc(val: Any) -> str:
    """HTML-escape any value cleanly."""
    return html.escape(str(val))


def slide_shell(
    page_num: int,
    section_tag: str,
    title: str,
    subtitle: str,
    body_html: str,
    footer_source: str,
    total_pages: int = 14,
) -> str:
    """Wrap page content in the standard 1280x720 consulting slide frame."""
    return f"""
<section class="slide" data-page="{page_num:02d}">
  <header class="slide-header">
    <div class="hdr-left">
      <div class="hdr-kicker">{esc(section_tag)}</div>
      <h1 class="hdr-title">{esc(title)}</h1>
    </div>
    <div class="hdr-right">
      <span class="hdr-pill">Luckin Coffee · Nanshan Case</span>
      <div class="hdr-sub">{esc(subtitle)}</div>
    </div>
  </header>
  <main class="slide-body">{body_html}</main>
  <footer class="slide-footer">
    <span>{esc(footer_source)}</span>
    <span class="ftr-page">{page_num:02d} / {total_pages:02d}</span>
  </footer>
</section>
"""
