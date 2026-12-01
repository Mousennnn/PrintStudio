from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field, replace
from uuid import uuid4

PT_PER_MM = 72 / 25.4


def uid() -> str:
    return uuid4().hex


def mm_to_pt(value: float) -> float:
    return value * PT_PER_MM


def convert(value: float, source: str, target: str, dpi: float = 300) -> float:
    units = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72, "px": 25.4 / dpi}
    return value * units[source] / units[target]


PAPERS = {
    "A0": (841, 1189),
    "A1": (594, 841),
    "A2": (420, 594),
    "A3": (297, 420),
    "A4": (210, 297),
    "A5": (148, 210),
    "A6": (105, 148),
    "A7": (74, 105),
    "A8": (52, 74),
    "A9": (37, 52),
    "A10": (26, 37),
    "B0": (1000, 1414),
    "B1": (707, 1000),
    "B2": (500, 707),
    "B3": (353, 500),
    "B4": (250, 353),
    "B5": (176, 250),
    "B6": (125, 176),
    "B7": (88, 125),
    "B8": (62, 88),
    "B9": (44, 62),
    "B10": (31, 44),
    "C0": (917, 1297),
    "C1": (648, 917),
    "C2": (458, 648),
    "C3": (324, 458),
    "C4": (229, 324),
    "C5": (162, 229),
    "C6": (114, 162),
    "C7": (81, 114),
    "C8": (57, 81),
    "C9": (40, 57),
    "C10": (28, 40),
    "DL": (110, 220),
    "Letter": (215.9, 279.4),
    "Legal": (215.9, 355.6),
    "Tabloid": (279.4, 431.8),
    "Postcard": (100, 148),
    "Card": (54, 90),
    '3"': (50.8, 76.2),
    '5"': (88.9, 127),
    '6"': (101.6, 152.4),
    '7"': (127, 177.8),
    '8"': (152.4, 203.2),
    '10"': (203.2, 254),
    '12"': (254, 304.8),
}


@dataclass
class Asset:
    path: str
    kind: str
    width: float
    height: float
    page: int = 0
    label: str = ""
    id: str = field(default_factory=uid)
    rotation: int = 0
    pixels: tuple[int, int] | None = None
    captured: str = ""
    color: str = ""
    group: str = ""
    tags: list[str] = field(default_factory=list)
    favorite: bool = False
    sha256: str = ""
    original: str = ""


@dataclass
class Element:
    kind: str
    x: float
    y: float
    w: float
    h: float
    asset: str = ""
    text: str = ""
    rotation: float = 0
    opacity: float = 1
    fill: str = ""
    stroke: str = ""
    line: float = 0.25
    font_size: float = 12
    font: str = "sans"
    align: str = "left"
    fit: str = "contain"
    crop: tuple[float, float, float, float] | None = None
    effects: dict = field(default_factory=dict)
    id: str = field(default_factory=uid)
    locked: bool = False
    hidden: bool = False
    flip_x: bool = False
    flip_y: bool = False
    group: str = ""
    mask: str = ""
    path: list[tuple[float, float]] = field(default_factory=list)
    table: list = field(default_factory=list)
    table_style: dict = field(default_factory=dict)
    font_family: str = ""
    font_file: str = ""
    text_padding: float = 0
    line_height: float = 1.2
    dash: str = ""
    printable: bool = True
    pivot: tuple[float, float] = (0.5, 0.5)
    curve: list[tuple] = field(default_factory=list)
    clip_curve: list[tuple] = field(default_factory=list)
    fill_rule: str = "nonzero"
    reverse_mask: bool = False
    line_cap: int = 0
    line_join: int = 0


@dataclass
class Page:
    width: float = 210
    height: float = 297
    margins: tuple[float, float, float, float] = (10, 10, 10, 10)
    background: str = "#ffffff"
    elements: list[Element] = field(default_factory=list)
    name: str = ""
    side: str = ""
    guides: list[tuple[float, float, float, float]] = field(default_factory=list)
    dpi: int = 300
    bleed: float = 0
    boxes: dict[str, tuple[float, float, float, float]] = field(default_factory=dict)
    background_asset: str = ""
    gradient: str = ""
    stock: str = ""
    rulers: list[tuple[str, float]] = field(default_factory=list)
    signature: int = 0
    affine: tuple[float, ...] = ()
    used: list[tuple[float, float, float, float]] = field(default_factory=list)
    master: str = ""
    rulers_locked: bool = False
    rulers_visible: bool = True
    print_marks: dict = field(default_factory=dict)

    @property
    def area(self) -> tuple[float, float, float, float]:
        left, top, right, bottom = self.margins
        width, height = self.width - left - right, self.height - top - bottom
        if (
            not all(
                math.isfinite(value)
                for value in (*self.margins, self.width, self.height)
            )
            or min(width, height) <= 0
            or min(self.margins) < 0
        ):
            raise ValueError("Margins leave no printable area / 页边距超出纸张范围")
        return left, top, width, height


@dataclass
class Project:
    pages: list[Page] = field(default_factory=lambda: [Page()])
    assets: list[Asset] = field(default_factory=list)
    title: str = "Print Studio"
    settings: dict = field(default_factory=dict)
    masters: dict[str, list[Element]] = field(default_factory=dict)

    def effective_page(self, page):
        if not page.master:
            return page
        items = self.masters.get(page.master, [])
        return replace(page, elements=[*items, *page.elements], master="")

    @staticmethod
    def decode_element(entry):
        return Element(
            **{
                **entry,
                "crop": tuple(entry["crop"]) if entry.get("crop") else None,
                "path": [tuple(point) for point in entry.get("path", ())],
                "pivot": tuple(entry.get("pivot", (0.5, 0.5))),
                "curve": [tuple(segment) for segment in entry.get("curve", ())],
                "clip_curve": [
                    tuple(segment) for segment in entry.get("clip_curve", ())
                ],
            }
        )

    def data(self) -> dict:
        return {"version": 3, **asdict(self)}

    @classmethod
    def from_data(cls, data: dict) -> Project:
        if data.get("version") not in {1, 2, 3}:
            raise ValueError("Unsupported project version / 不支持的项目版本")
        pages = []
        for record in data["pages"]:
            values = dict(record)
            values["margins"] = tuple(values.get("margins", (10, 10, 10, 10)))
            values["guides"] = [tuple(guide) for guide in values.get("guides", ())]
            for key in ("rulers", "used"):
                values[key] = [tuple(item) for item in values.get(key, ())]
            values["affine"] = tuple(values.get("affine", ()))
            values["boxes"] = {
                name: tuple(box) for name, box in values.get("boxes", {}).items()
            }
            values["elements"] = [
                cls.decode_element(entry) for entry in record["elements"]
            ]
            page = Page(**values)
            _ = page.area
            pages.append(page)
        return cls(
            pages or [Page()],
            [
                Asset(
                    **{
                        **entry,
                        "pixels": tuple(entry["pixels"])
                        if entry.get("pixels")
                        else None,
                    }
                )
                for entry in data["assets"]
            ],
            data.get("title", "Print Studio"),
            data.get("settings", {}),
            {
                name: [cls.decode_element(item) for item in entries]
                for name, entries in data.get("masters", {}).items()
            },
        )
