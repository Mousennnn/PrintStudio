"""Create the directory-style package on the current operating system."""

import argparse
import sys
from pathlib import Path

from PyInstaller.__main__ import run

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--work", type=Path, default=ROOT / "build" / "release")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    icon = (
        ROOT
        / "packaging"
        / ("printstudio.icns" if sys.platform == "darwin" else "printstudio.ico")
    )
    options = [
        "--noconfirm",
        "--clean",
        "--windowed",
        "--onedir",
        "--name",
        "PrintStudio",
        "--collect-data",
        "printstudio",
        "--collect-submodules",
        "reportlab.graphics.barcode",
        "--collect-data",
        "reportlab",
        "--distpath",
        str(args.output.resolve()),
        "--workpath",
        str(args.work.resolve()),
        "--specpath",
        str(args.work.resolve()),
        "--icon",
        str(icon),
    ]
    if sys.platform == "darwin":
        options += ["--osx-bundle-identifier", "org.printstudio.workstation"]
    run([*options, str(ROOT / "main.py")])


if __name__ == "__main__":
    main()
