"""Rebuild the original offline example assets and actual template previews."""

from pathlib import Path

import pymupdf as pdf
from PIL import Image, ImageDraw

from printstudio.layout import grid, place
from printstudio.model import PAPERS, Element, Page, Project
from printstudio.render import preview
from printstudio.sources import inspect
from printstudio.storage import save
from printstudio.tools import TEMPLATES, TOOLS

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
DATA = ROOT / "printstudio" / "data"


def run():
    EX.mkdir(exist_ok=True)
    (DATA / "templates").mkdir(parents=True, exist_ok=True)
    image_paths = []
    palettes = [
        ("#e7eff9", "#5173a1", "#223553", "#f0c67d"),
        ("#fbebd9", "#b27866", "#794852", "#f4bc7c"),
        ("#e3efe6", "#699182", "#274b4d", "#e4b865"),
        ("#eae8f4", "#8e7dad", "#4d476e", "#f3c9a5"),
        ("#f3eddf", "#ab8d67", "#635748", "#e3a95e"),
        ("#e3edf0", "#6c919d", "#314e60", "#dab572"),
    ]
    for index, (sky, hills, shade, sun) in enumerate(palettes, 1):
        image = Image.new("RGB", (1100, 720), sky)
        draw = ImageDraw.Draw(image)
        draw.ellipse((690 - index * 36, 90, 825 - index * 36, 225), fill=sun)
        draw.polygon(
            [
                (0, 510),
                (270, 290),
                (420, 386),
                (612, 230),
                (1100, 550),
                (1100, 720),
                (0, 720),
            ],
            fill=hills,
        )
        draw.polygon(
            [
                (0, 634),
                (241, 498),
                (412, 564),
                (704, 416),
                (1100, 650),
                (1100, 720),
                (0, 720),
            ],
            fill=shade,
        )
        path = EX / f"landscape-{index:02}.jpg"
        image.save(path, quality=91, dpi=(300, 300))
        image_paths.append(path)

    document = EX / "mixed-sizes.pdf"
    with pdf.open() as doc:
        for index in range(12):
            w, h = (360, 440) if index % 3 else (480, 320)
            page = doc.new_page(width=w, height=h)
            page.draw_rect(
                pdf.Rect(38, 45, w - 38, h - 45), color=(0.2, 0.32, 0.57), width=1
            )
            page.insert_text(
                (57, 100),
                f"FIELD NOTES  /  {index + 1:02d}",
                fontsize=19,
                fontname="hebo",
            )
            page.insert_text(
                (57, 130), "Vector source page. Text is searchable.", fontsize=12
            )
            for y in range(158, int(h) - 52, 25):
                page.draw_line((57, y), (w - 57, y), color=(0.7, 0.76, 0.84), width=0.4)
        doc.save(document)

    pictures = [inspect(path, EX)[0] for path in image_paths]
    sheets = inspect(document, EX)
    page = Page()
    page.elements += [
        Element("rect", 14, 13, 182, 47, fill="#eef3fb"),
        Element(
            "text", 23, 20, 164, 17, text="FIELD NOTES", font_size=31, fill="#1b3557"
        ),
        Element(
            "text",
            23,
            42,
            164,
            9,
            text="地景样张  /  PRINT STUDY 01",
            font_size=12,
            fill="#385476",
        ),
    ]
    for i, asset in enumerate(pictures):
        x, y = 14 + (i % 2) * 93, 68 + (i // 2) * 64
        page.elements.append(place(asset, x, y, 89, 51, fit="cover"))
        page.elements.append(
            Element(
                "text",
                x,
                y + 53,
                89,
                6,
                text=f"{i + 1:02d}    LANDSCAPE",
                font_size=9,
                fill="#476282",
            )
        )
    page.elements.append(
        Element(
            "text",
            14,
            267,
            180,
            12,
            text="PRINT STUDIO  /  页 {page} · A4",
            font_size=10,
            fill="#476282",
        )
    )
    pages = [page, *grid(sheets[:4], Page(297, 210), 2, 2, labels=True)]
    example = Project(pages, pictures + sheets, "Field Notes")
    save(example, EX / "Field Notes.printstudio", package=True, overwrite=True)
    save(example, DATA / "example.printstudio", package=True, overwrite=True)

    for i, (tool, _, _, paper, wide, args) in enumerate(TEMPLATES):
        w, h = sorted(PAPERS[paper], reverse=wide)
        model = Page(w, h)
        defaults = {param.key: param.default for param in TOOLS[tool].params}
        defaults.update(args)
        assets = {
            "booklet": sheets,
            "poster": [pictures[0]],
            "photo": [pictures[0]],
            "contact": pictures + pictures[:3],
            "nup": sheets,
            "folds": sheets[:6],
            "cover": pictures[:2],
            "figure": [pictures[0], sheets[1], pictures[2], sheets[3]],
            "album": pictures,
        }.get(tool, [])
        output = TOOLS[tool].generate(assets, model, defaults, example, 0)
        (DATA / "templates" / f"{i}.png").write_bytes(
            preview(Project(output[:1], pictures + sheets), 0, 40)
        )


if __name__ == "__main__":
    run()
