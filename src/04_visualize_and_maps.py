"""Phase 3B Pipeline: Generate 4 high-res static consulting charts (300 DPI) + Folium interactive map."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict

SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from charts_micro import plot_03_micro_correlation_ols, plot_04_residual_top3_diagnosis
from charts_spatial import plot_01_grid_competition, plot_02_blue_ocean_candidates
from map_builder import build_interactive_map
from viz_common import compute_image_content_ratio, load_all_viz_data

FIGURE_FILENAMES = (
    "01_nanshan_grid_competition.png",
    "02_blue_ocean_candidates.png",
    "03_micro_correlation_ols.png",
    "04_residual_top3_diagnosis.png",
)
MAP_FILENAME = "nanshan_luckin_site_selection_map.html"


def run_pipeline(
    root_dir: Path = ROOT_DIR,
    figures_dir: Path | None = None,
    maps_dir: Path | None = None,
) -> Dict[str, Path]:
    """Generate all Phase 3B static thematic figures and the interactive Folium map."""
    fig_dir = figures_dir or (root_dir / "outputs" / "figures")
    map_dir = maps_dir or (root_dir / "outputs" / "maps")

    data = load_all_viz_data(root_dir=root_dir)

    outputs: Dict[str, Path] = {
        "fig_01": plot_01_grid_competition(data, fig_dir / FIGURE_FILENAMES[0]),
        "fig_02": plot_02_blue_ocean_candidates(data, fig_dir / FIGURE_FILENAMES[1]),
        "fig_03": plot_03_micro_correlation_ols(data, fig_dir / FIGURE_FILENAMES[2]),
        "fig_04": plot_04_residual_top3_diagnosis(data, fig_dir / FIGURE_FILENAMES[3]),
        "map_html": build_interactive_map(data, map_dir / MAP_FILENAME),
    }
    return outputs


def audit_outputs(fig_dir: Path, map_path: Path) -> None:
    """Print full-directory PNG content-ratio diagnostics and HTML structure checks."""
    print("=== PNG Content-Ratio Audit (outputs/figures/*.png) ===")
    for p in sorted(fig_dir.glob("*.png")):
        (w, h), ratio = compute_image_content_ratio(p)
        size_kb = p.stat().st_size / 1024.0
        print(f"  {p.name:36s} | {w}x{h} | {size_kb:7.1f} KB | non-white={ratio*100:5.2f}%")

    print("\n=== Folium Interactive Map Audit ===")
    html_text = map_path.read_text(encoding="utf-8")
    size_kb = map_path.stat().st_size / 1024.0
    checks = {
        "has_leaflet": "leaflet" in html_text.lower(),
        "has_layer_control": "L.control.layers" in html_text,
        "has_top5_NS_G149": "NS_G149" in html_text,
        "has_luckin_sample": "科兴科学园北门店" in html_text,
        "has_starbucks": "星巴克" in html_text,
        "has_manner": "Manner" in html_text,
        "has_cotti": "库迪" in html_text,
    }
    print(f"  {map_path.name} | {size_kb:.1f} KB | checks={checks}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Phase 3B static charts and Folium map.")
    parser.add_argument("--root", type=Path, default=ROOT_DIR, help="Project root directory.")
    args = parser.parse_args()

    outputs = run_pipeline(root_dir=args.root)
    print("Generated Phase 3B deliverables:")
    for k, v in outputs.items():
        print(f"  [{k}] -> {v}")
    print()
    audit_outputs(args.root / "outputs" / "figures", outputs["map_html"])


if __name__ == "__main__":
    main()
