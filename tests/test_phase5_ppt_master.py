"""Phase 5 verification tests for the 17-page native editable PPTX deliverables."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from pptx import Presentation

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "outputs" / "ppt_master" / "assets"
SVG_FINAL_DIR = ROOT_DIR / "outputs" / "ppt_master" / "luckin_nanshan_17p" / "svg_final"
REPORT_DIR = ROOT_DIR / "outputs" / "report"

STD_PPTX = REPORT_DIR / "Luckin_Nanshan_Site_Selection_Presentation.pptx"
NATIVE_PPTX = REPORT_DIR / "Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx"

EXPECTED_ASSETS = [
    "map01_grid_competition_clean.png",
    "map02_blue_ocean_clean.png",
    "chart03_corr_heatmap_clean.png",
    "chart03_ols_fit_clean.png",
]


def test_clean_assets_and_final_svgs_exist() -> None:
    if not (ASSETS_DIR.is_dir() and SVG_FINAL_DIR.is_dir()):
        pytest.skip("Local-only ppt_master intermediate artifacts excluded from public repo")
    for name in EXPECTED_ASSETS:
        p = ASSETS_DIR / name
        assert p.is_file() and p.stat().st_size > 10_000, f"Missing/empty asset: {p}"
    svgs = sorted(SVG_FINAL_DIR.glob("slide_*.svg"))
    assert len(svgs) == 17, f"Expected 17 final SVGs, found {len(svgs)}"
    for i in range(1, 18):
        assert (SVG_FINAL_DIR / f"slide_{i:02d}.svg").is_file()


@pytest.mark.parametrize("pptx_path", [STD_PPTX, NATIVE_PPTX])
def test_pptx_structure_dimensions_notes_and_images(pptx_path: Path) -> None:
    if pptx_path == STD_PPTX and not pptx_path.is_file():
        pytest.skip("Local-only standard PPTX variant excluded from public repo")
    assert pptx_path.is_file() and pptx_path.stat().st_size > 100_000
    prs = Presentation(str(pptx_path))
    assert len(prs.slides) == 17
    width_in = prs.slide_width / 914400
    height_in = prs.slide_height / 914400
    assert abs(width_in - 13.3333) < 0.02, f"Unexpected slide width: {width_in}"
    assert abs(height_in - 7.5) < 0.02, f"Unexpected slide height: {height_in}"

    image_rels = 0
    for idx, slide in enumerate(prs.slides, 1):
        assert slide.has_notes_slide, f"Slide {idx} missing notes slide"
        note_txt = slide.notes_slide.notes_text_frame.text.strip()
        assert len(note_txt) >= 20, f"Slide {idx} speaker notes too short"
        for rel in slide.part.rels.values():
            if "image" in rel.reltype:
                image_rels += 1
    assert image_rels >= 5, f"Expected >=5 image relationships across slides, got {image_rels}"


def test_native_charts_tables_and_omml_xml() -> None:
    with zipfile.ZipFile(NATIVE_PPTX, "r") as zf:
        slide_xmls = [
            zf.read(name).decode("utf-8", errors="ignore")
            for name in zf.namelist()
            if name.startswith("ppt/slides/slide") and name.endswith(".xml")
        ]
        chart_xmls = [
            name for name in zf.namelist()
            if name.startswith("ppt/charts/chart") and name.endswith(".xml")
        ]
    combined = "\n".join(slide_xmls)
    assert len(slide_xmls) == 17
    assert "<a:tbl" in combined, "Expected native DrawingML <a:tbl> table in native PPTX"
    assert "<c:chart" in combined and len(chart_xmls) >= 3, "Expected >=3 native OOXML <c:chart> objects"
    assert ("<a14:m" in combined) or ("<m:oMathPara" in combined) or ("<m:oMath" in combined), (
        "Expected native Office Math OMML (<a14:m> / <m:oMathPara>) in native PPTX"
    )
