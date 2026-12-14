"""Stage 4A-1: Build 14-page 16:9 consulting PDF report via Playwright + DOM overflow audit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "src"))

from report_data import load_report_data
from report_pages import build_report_html

DEFAULT_PDF_OUT = ROOT_DIR / "outputs" / "report" / "Luckin_Nanshan_Site_Selection_Report.pdf"
DEFAULT_HTML_OUT = ROOT_DIR / "outputs" / "report" / "Luckin_Nanshan_Site_Selection_Report.html"


def audit_and_export_pdf(html_path: Path, pdf_path: Path) -> List[Dict[str, int]]:
    """Open HTML in headless Chromium, audit every .slide for DOM overflow, and export PDF."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
        page.evaluate("() => document.fonts.ready")

        audit_rows: List[Dict[str, int]] = page.evaluate(
            """() => {
                const slides = Array.from(document.querySelectorAll('.slide'));
                return slides.map((el, idx) => {
                    const body = el.querySelector('.slide-body');
                    let innerOverflow = 0;
                    if (body) {
                        innerOverflow += Math.max(0, body.scrollHeight - body.clientHeight - 1);
                        innerOverflow += Math.max(0, body.scrollWidth - body.clientWidth - 1);
                    }
                    el.querySelectorAll('.card, .card-tint, .card-gold, .card-navy').forEach(c => {
                        innerOverflow += Math.max(0, c.scrollHeight - c.clientHeight - 2);
                        innerOverflow += Math.max(0, c.scrollWidth - c.clientWidth - 2);
                    });
                    return {
                        page: idx + 1,
                        clientWidth: el.clientWidth,
                        scrollWidth: el.scrollWidth,
                        clientHeight: el.clientHeight,
                        scrollHeight: el.scrollHeight,
                        overflowX: el.scrollWidth - el.clientWidth,
                        overflowY: el.scrollHeight - el.clientHeight,
                        innerOverflow,
                    };
                });
            }"""
        )

        overflows = [
            r for r in audit_rows
            if r["overflowX"] > 0 or r["overflowY"] > 0 or r["innerOverflow"] > 0
        ]
        if overflows:
            browser.close()
            raise RuntimeError(f"DOM overflow detected on slide(s): {overflows}")

        page.pdf(
            path=str(pdf_path),
            width="1280px",
            height="720px",
            print_background=True,
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
            prefer_css_page_size=True,
        )
        browser.close()
    return audit_rows


def build_report(pdf_out: Path = DEFAULT_PDF_OUT, html_out: Path = DEFAULT_HTML_OUT) -> None:
    """Load grounded data, write HTML, run Playwright DOM overflow audit, and generate PDF."""
    data = load_report_data(ROOT_DIR)
    html_text = build_report_html(data)
    html_out.parent.mkdir(parents=True, exist_ok=True)
    html_out.write_text(html_text, encoding="utf-8")

    audit_rows = audit_and_export_pdf(html_out, pdf_out)
    print(f"HTML saved: {html_out}")
    print(f"PDF saved:  {pdf_out}")
    print(f"DOM overflow audit passed for {len(audit_rows)} slides:")
    for r in audit_rows:
        print(
            f"  P{r['page']:02d}: {r['scrollWidth']}x{r['scrollHeight']} "
            f"(client {r['clientWidth']}x{r['clientHeight']}, overflowX={r['overflowX']}, "
            f"overflowY={r['overflowY']}, innerOverflow={r['innerOverflow']})"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build 14-page 16:9 consulting PDF report.")
    parser.add_argument("--output", type=Path, default=DEFAULT_PDF_OUT, help="Output PDF path.")
    parser.add_argument("--html-output", type=Path, default=DEFAULT_HTML_OUT, help="Output HTML path.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build_report(pdf_out=args.output, html_out=args.html_output)
