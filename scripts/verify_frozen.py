"""Exercise the native executable against the portable sample, with offline Qt."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("executable", type=Path)
    cli.add_argument("--pdf-copy", type=Path)
    args = cli.parse_args()
    app = args.executable.resolve()
    source = ROOT / "examples/Field Notes.printstudio"
    with tempfile.TemporaryDirectory() as temporary:
        dest = Path(temporary)
        env = dict(
            os.environ,
            QT_QPA_PLATFORM="offscreen",
            XDG_CONFIG_HOME=str(dest / "config"),
            XDG_DATA_HOME=str(dest / "data"),
        )

        def run(*arguments):
            return subprocess.run(
                [app, *arguments],
                cwd=dest,
                env=env,
                check=True,
                capture_output=True,
                text=True,
            ).stdout

        print("Release", run("--version").strip())
        for extension in ("pdf", "png", "svg", "tiff", "zip"):
            run("export", source, f"field.{extension}", "--pages", "2", "--dpi", "96")
        run("export", source, "large.tiff", "--pages", "2", "--dpi", "1200")
        run("export", source, "multiple.tiff", "--dpi", "96")
        for exe, options in [("pdfinfo", []), ("pdftotext", ["-"])]:
            result = subprocess.run(
                [exe, dest / "field.pdf", *options],
                check=True,
                capture_output=True,
                text=True,
            )
            if result.stderr.strip():
                raise RuntimeError(result.stderr)
            print(result.stdout)
            if options:
                assert all(
                    f"mixed-sizes.pdf · {i}" in result.stdout for i in range(1, 5)
                )
        Image.MAX_IMAGE_PIXELS = 150_000_000  # Only our known, freshly rendered sample.
        for name in ("field.png", "field.tiff", "large.tiff", "multiple.tiff"):
            with Image.open(dest / name) as image:
                print(name, image.size, image.n_frames, image.info.get("dpi"))
                if name == "large.tiff":
                    assert image.size == (14032, 9922) and len(image.tag_v2[273]) > 1
                else:
                    image.load()
                if name == "multiple.tiff":
                    assert image.n_frames == 2
        svg = ET.parse(dest / "field.svg").getroot()
        assert (svg.get("width"), svg.get("height")) == ("297mm", "210mm")
        print("SVG 297 × 210 mm")
        with ZipFile(dest / "field.zip") as z:
            for entry in json.loads(z.read("manifest.json")):
                assert (
                    hashlib.sha256(z.read(entry["file"])).hexdigest() == entry["sha256"]
                )
            print("ZIP verified", z.namelist())
        if args.pdf_copy:
            shutil.copyfile(dest / "field.pdf", args.pdf_copy)
        try:
            result = subprocess.run(
                [app, "gui", source], cwd=dest, env=env, timeout=5, check=False
            )
        except subprocess.TimeoutExpired:
            print("Qt Offscreen GUI remained running for 5 s")
        else:
            raise RuntimeError(f"GUI exited unexpectedly: {result.returncode}")


if __name__ == "__main__":
    main()
