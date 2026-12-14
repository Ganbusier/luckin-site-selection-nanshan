"""Unified assembler for the 14-page Luckin Coffee Nanshan consulting HTML/PDF report."""

from __future__ import annotations

from typing import Any, Dict, List

from report_pages_part1 import (
    render_p01,
    render_p02,
    render_p03,
    render_p04,
    render_p05,
    render_p06,
    render_p07,
)
from report_pages_part2 import (
    render_p08,
    render_p09,
    render_p10,
    render_p11,
    render_p12,
    render_p13,
    render_p14,
)
from report_styles import REPORT_CSS


def build_report_html(data: Dict[str, Any]) -> str:
    """Assemble the complete 14-page 16:9 HTML document."""
    renderers = [
        render_p01, render_p02, render_p03, render_p04, render_p05, render_p06, render_p07,
        render_p08, render_p09, render_p10, render_p11, render_p12, render_p13, render_p14,
    ]
    slides_html: List[str] = [fn(data) for fn in renderers]
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8"/>
  <title>深圳南山区瑞幸咖啡网络规划与选址研究报告</title>
  <style>{REPORT_CSS}</style>
</head>
<body>
{''.join(slides_html)}
</body>
</html>
"""
