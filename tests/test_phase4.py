"""Phase 4 verification test suite: PDF report, tmp_path rebuild, READMEs, interview kit & security."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import fitz
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent


def _extract_markdown_relative_targets(md_text: str) -> list[str]:
    targets = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)\)", md_text)
    return [
        t for t in targets
        if not t.startswith(("http://", "https://", "mailto:", "#"))
    ]


def test_production_pdf_and_html_report_integrity():
    pdf_path = ROOT_DIR / "outputs" / "report" / "Luckin_Nanshan_Site_Selection_Report.pdf"
    html_path = ROOT_DIR / "outputs" / "report" / "Luckin_Nanshan_Site_Selection_Report.html"
    if not (pdf_path.exists() and html_path.exists()):
        pytest.skip("Local-only PDF/HTML artifacts excluded from public repo")
    assert pdf_path.stat().st_size > 500_000
    assert html_path.stat().st_size > 500_000

    doc = fitz.open(pdf_path)
    try:
        assert 12 <= len(doc) <= 15
        assert len(doc) == 14
        full_text = "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()

    assert "\ufffd" not in full_text, "Replacement character found in PDF text"
    for token in (
        "413",
        "6,256",
        "NS_G149",
        "0.2167",
        "0.3727",
        "Proxy",
        "局限",
        "2,870",
        "411.19",
    ):
        assert token in full_text, f"Missing expected token in PDF text: {token}"


def test_report_rebuild_to_tmp_path_without_mutating_production(tmp_path: Path):
    db_path = ROOT_DIR / "data" / "processed" / "luckin_nanshan.db"
    if not db_path.exists():
        pytest.skip("Local SQLite warehouse (data/processed/luckin_nanshan.db) not built yet")

    prod_pdf = ROOT_DIR / "outputs" / "report" / "Luckin_Nanshan_Site_Selection_Report.pdf"
    has_prod_pdf = prod_pdf.exists()
    prod_mtime_before = prod_pdf.stat().st_mtime_ns if has_prod_pdf else None
    prod_size_before = prod_pdf.stat().st_size if has_prod_pdf else None

    tmp_pdf = tmp_path / "test_report.pdf"
    tmp_html = tmp_path / "test_report.html"
    res = subprocess.run(
        [
            sys.executable,
            str(ROOT_DIR / "src" / "05_build_report.py"),
            "--output",
            str(tmp_pdf),
            "--html-output",
            str(tmp_html),
        ],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "DOM overflow audit passed for 14 slides" in res.stdout
    assert tmp_pdf.exists() and tmp_html.exists()

    doc = fitz.open(tmp_pdf)
    try:
        assert len(doc) == 14
    finally:
        doc.close()

    if has_prod_pdf:
        assert prod_pdf.stat().st_mtime_ns == prod_mtime_before
        assert prod_pdf.stat().st_size == prod_size_before
    else:
        assert not prod_pdf.exists()


def test_bilingual_readmes_links_and_content():
    readme_cn = ROOT_DIR / "README.md"
    readme_en = ROOT_DIR / "README.en.md"
    assert readme_cn.exists()
    assert readme_en.exists()

    cn_text = readme_cn.read_text(encoding="utf-8")
    en_text = readme_en.read_text(encoding="utf-8")

    # Bidirectional links
    assert "(README.en.md)" in cn_text
    assert "(README.md)" in en_text

    expected_assets = {
        "outputs/figures/00_research_framework.png",
        "outputs/figures/01_nanshan_grid_competition.png",
        "outputs/figures/02_blue_ocean_candidates.png",
        "outputs/figures/03_micro_correlation_ols.png",
        "outputs/figures/04_residual_top3_diagnosis.png",
        "outputs/report/Luckin_Nanshan_Site_Selection_Presentation_native_charts_tables.pptx",
        "outputs/excel/Nanshan_Luckin_Site_Selection_Model.xlsx",
        "outputs/maps/nanshan_luckin_site_selection_map.html",
        "sql/01_schema.sql",
        "sql/02_exploratory_queries.sql",
    }

    forbidden_refs = (
        "outputs/interview/",
        "outputs/ppt_master/",
        "Luckin_Nanshan_Site_Selection_Report.pdf",
        "Luckin_Nanshan_Site_Selection_Report.html",
        "Luckin_Nanshan_Site_Selection_Presentation.pptx",
    )

    broken_bold_re = re.compile(
        r"[\u4e00-\u9fffA-Za-z0-9]\*\*[「『（《【“‘]|[」』）》】”’]\*\*[\u4e00-\u9fffA-Za-z0-9]"
    )

    for label, text in (("README.md", cn_text), ("README.en.md", en_text)):
        for forbidden in forbidden_refs:
            assert forbidden not in text, f"Forbidden local-only reference {forbidden} found in {label}"
        assert "✅" not in text, f"Decorative checkmark emoji found in {label}"
        assert not broken_bold_re.search(text), f"Broken CJK/full-width bold markup found in {label}"
        targets = _extract_markdown_relative_targets(text)
        assert targets, f"No relative links found in {label}"
        for rel in targets:
            resolved = (ROOT_DIR / rel).resolve()
            assert resolved.exists(), f"Broken relative link in {label}: {rel}"
        for asset in expected_assets:
            assert asset in targets, f"Expected deliverable link {asset} missing in {label}"
        for metric in ("413", "193", "6,256", "1,795,826", "NS_G149", "0.217", "0.373", "225", "287"):
            assert metric in text, f"Verified metric {metric} missing in {label}"


def test_interview_deliverables_grounded_and_complete():
    pitch_path = ROOT_DIR / "outputs" / "interview" / "3min_interview_pitch.md"
    qa_path = ROOT_DIR / "outputs" / "interview" / "qa_prep_cards.md"
    if not (pitch_path.exists() and qa_path.exists()):
        pytest.skip("Local-only interview notes excluded from public repo")

    pitch = pitch_path.read_text(encoding="utf-8")
    qa = qa_path.read_text(encoding="utf-8")

    assert len(pitch) >= 900
    assert len(qa) >= 3000

    for cue in ("0:00", "0:30", "1:20", "2:15", "3:00"):
        assert cue in pitch, f"Missing pacing cue {cue} in 3min_interview_pitch.md"

    for q_idx in range(1, 10):
        assert f"## Q{q_idx}" in qa, f"Missing Q{q_idx} card in qa_prep_cards.md"

    for doc_name, txt in (("3min_interview_pitch.md", pitch), ("qa_prep_cards.md", qa)):
        for token in ("413", "193", "NS_G149", "0.2167", "0.3727", "411.19", "248.48", "195.88"):
            assert token in txt, f"Verified metric {token} missing in {doc_name}"


def test_dotenv_gitignored_and_no_secret_leaks():
    res = subprocess.run(
        ["git", "check-ignore", ".env"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0

    tracked = subprocess.run(
        ["git", "ls-files"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    assert ".env" not in tracked

    secret_assignment = re.compile(r"AMAP_API_KEY\s*=\s*[0-9a-fA-F]{16,}")
    amap_url_key = re.compile(r"restapi\.amap\.com[^\n]*key=[0-9a-fA-F]{16,}")
    scan_paths = [
        p for p in ROOT_DIR.rglob("*")
        if p.is_file()
        and p.name != ".env"
        and ".venv" not in p.parts
        and ".git" not in p.parts
        and p.suffix in {".py", ".md", ".sql", ".json", ".csv", ".example"}
    ]
    for path in scan_paths:
        content = path.read_text(encoding="utf-8", errors="ignore")
        assert not secret_assignment.search(content), f"Possible AMAP key leak in {path}"
        assert not amap_url_key.search(content), f"Possible AMAP URL key leak in {path}"
