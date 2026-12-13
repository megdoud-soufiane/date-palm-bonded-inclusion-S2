"""Reproduce the quantitative results from the archived finite-element extracts."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))


def main():
    os.chdir(ROOT)
    for folder in ("figures", "sections"):
        (ROOT / folder).mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(TOOLS / "numerical_review.py")], check=True)
    from feature_tables import generate
    from build_quantitative_figures import heatmap
    from build_angular_surface import render
    generate()
    heatmap()  # Supplementary Figure S3
    render()   # Figure 4
    subprocess.run([sys.executable, str(TOOLS / "build_print_curves.py")], check=True)


if __name__ == "__main__":
    main()

