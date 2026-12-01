from dataclasses import dataclass, replace

from .advanced_layout import advanced_grid, justified
from .layout import booklet, collage, fresh, grid, pack, photo, place, poster, stitch
from .model import Element, Page
from .tool_catalog import register_tools


@dataclass(frozen=True)
class Param:
    key: str
    zh: str
    en: str
    default: object
    choices: tuple = ()
    low: float = 0
    high: float = 10000
    decimals: int = 2


@dataclass(frozen=True)
class Tool:
    zh: str
    en: str
    description_zh: str
    description_en: str
    params: tuple[Param, ...]
    generate: object
    requires_sources: bool = True


def integer(key, zh, en, default, high, minimum=0):
    return Param(key, zh, en, default, low=minimum, high=high)


def measures(key, zh, en, default, maximum=1000, minimum=0):
    return Param(key, zh, en, float(default), low=minimum, high=maximum)


ORDER = Param(
    "order", "排列顺序", "Order", "row", ("row", "column", "rtl", "snake", "reverse")
)
FIT = Param("fit", "填充方式", "Image fit", "contain", ("contain", "cover", "stretch"))
GRID = (
    integer("rows", "行数", "Rows", 2, 100, 1),
    integer("cols", "列数", "Columns", 2, 100, 1),
    measures("gap_x", "横向间距", "Horizontal gap", 4),
    measures("gap_y", "纵向间距", "Vertical gap", 4),
    ORDER,
    FIT,
    Param("rotate", "自动旋转", "Auto rotate", False),
    Param("labels", "显示文件名", "File names", False),
    Param("border", "单元格边框", "Cell borders", False),
)


def standard(assets, sheet, config, project, current):
    return advanced_grid(assets, sheet, **config)


def collage_layout(assets, sheet, config, project, current):
    style = config.get("style", "grid")
    if style == "justified":
        return justified(
            assets,
            sheet,
            gap=config["gap_x"],
            fit=config["fit"],
            labels=config["labels"],
            target=config["target"],
            group=config["group"],
        )
    if style in {"ellipse", "heart", "hexagon", "star", "triangle"}:
        pages = grid(
            assets,
            sheet,
            **{
                key: value
                for key, value in config.items()
                if key not in {"style", "target", "group"}
            },
        )
        for page in pages:
            for element in page.elements:
                if element.kind == "asset":
                    element.mask = style
        return pages
    if style == "grid":
        return grid(
            assets,
            sheet,
            **{
                key: value
                for key, value in config.items()
                if key not in {"style", "target", "group"}
            },
        )
    return collage(
        assets, sheet, style, config["fit"], config["gap_x"], config["labels"]
    )


def stitched(assets, sheet, config, project, current):
    return stitch(assets, **config)


def imposed(assets, sheet, config, project, current):
    return booklet(assets, sheet, **config)


def tiled(assets, sheet, config, project, current):
    actual = [asset for asset in assets if asset is not None]
    if len(actual) != 1:
        raise ValueError("Select exactly one source page / 海报工具需要正好一个素材页")
    threshold = config.get("blank_threshold", 0)
    result = poster(
        actual[0], sheet, **{k: v for k, v in config.items() if k != "blank_threshold"}
    )
    if not threshold:
        return result
    from dataclasses import replace
    from io import BytesIO

    from PIL import Image

    from .model import Project
    from .render import preview

    retained = []
    for tile in result:
        candidate = replace(
            tile,
            background="#ffffff",
            gradient="",
            background_asset="",
            guides=[],
            elements=tile.elements[:1],
        )
        image = Image.open(
            BytesIO(preview(Project([candidate], actual), 0, 36))
        ).convert("L")
        if (
            sum(image.histogram()[:245]) / (image.width * image.height) * 100
            > threshold
        ):
            retained.append(tile)
    return retained


def photos(assets, sheet, config, project, current):
    options = dict(config)
    face = options.pop("face", False)
    guides = options.pop("face_guides", False)
    electronic = options.pop("electronic", False)
    if electronic:
        options.update(
            rotate=False, used=0, border=False, copies=len([a for a in assets if a])
        )
        sheet = Page(
            options["width"],
            options["height"],
            (0, 0, 0, 0),
            sheet.background,
            dpi=sheet.dpi,
        )
    result = photo(assets, sheet, **options)
    detections = {}
    if face:
        from .imageops import face_crop

        for asset in assets:
            if asset and asset.id not in detections and asset.kind == "image":
                detections[asset.id] = face_crop(
                    asset, options["width"] / options["height"]
                )
        if not any(detections.values()):
            raise ValueError(
                "No reliable single face; use manual crop / 未检测到可靠的单人脸，请手动裁切"
            )
    for page in result:
        for element in page.elements:
            if element.kind != "asset":
                continue
            if face:
                element.crop = detections.get(element.asset)
            if guides:
                if element.rotation in {90, 270}:
                    start = element.x + (element.w - element.h) / 2
                    page.rulers.extend(
                        ("x", start + element.h * ratio) for ratio in (0.12, 0.4, 0.78)
                    )
                else:
                    page.rulers.extend(
                        ("y", element.y + element.h * ratio)
                        for ratio in (0.12, 0.4, 0.78)
                    )
        page.rulers = list(dict.fromkeys(page.rulers))
    return result


def original(assets, sheet, config, project, current):
    pages = []
    for asset in assets:
        if asset is None:
            pages.append(fresh(sheet))
        else:
            w, h = (
                (asset.height, asset.width)
                if asset.rotation % 180
                else (asset.width, asset.height)
            )
            model = Page(w, h, (0, 0, 0, 0), sheet.background, name=asset.label)
            model.elements.append(place(asset, 0, 0, w, h))
            pages.append(model)
    return pages


def packed(assets, sheet, config, project, current):
    items = [
        Element(
            "asset",
            0,
            0,
            asset.width * config["scale"] / 100,
            asset.height * config["scale"] / 100,
            asset=asset.id,
        )
        for asset in assets
        if asset is not None
    ]
    used = list(sheet.used)
    for line in config["used"].split(";"):
        if line.strip():
            values = tuple(float(part) for part in line.split(","))
            if len(values) != 4 or min(values[2:]) <= 0:
                raise ValueError(
                    "Enter x,y,width,height per region / 每块占用区输入 x,y,宽,高"
                )
            used.append(values)
    return pack(items, sheet, config["gap"], config["rotate"], config["strategy"], used)


def label(assets, sheet, config, project, current):
    width, height, gap = config["width"], config["height"], config["gap"]
    x, y, w, h = sheet.area
    cols, rows = int((w + gap) // (width + gap)), int((h + gap) // (height + gap))
    if not cols * rows or config["used"] >= rows:
        raise ValueError("No free label slots / 没有可用标签位置")
    pages = []
    for number in range(config["copies"]):
        row_number, cell = divmod(number + config["used"] * cols, cols * rows)
        if row_number == len(pages):
            pages.append(fresh(sheet, str(row_number + 1)))
        row, col = divmod(cell, cols)
        left, top = x + col * (width + gap), y + row * (height + gap)
        page = pages[-1]
        page.elements.append(
            Element("rect", left, top, width, height, stroke="#94a3b8", line=0.15)
        )
        page.elements.append(
            Element(
                "text",
                left + 2,
                top + 2,
                width - 4,
                height - 4,
                text=config["text"].replace(
                    "{n}", str(config["start"] + number).zfill(config["digits"])
                ),
                font_size=11,
                align="center",
            )
        )
    return pages


def stationery(assets, sheet, config, project, current):
    page = fresh(sheet)
    x, y, width, height = page.area
    step = config["step"]
    style = config["style"]
    ink = "#94a3b8"
    if style == "disc":
        outer, inner = config["outer"], config["inner"]
        if inner >= outer or outer > min(width, height):
            raise ValueError("Disc dimensions do not fit / 光盘内外径或纸张尺寸无效")
        for diameter in (inner, outer):
            page.elements.append(
                Element(
                    "ellipse",
                    x + (width - diameter) / 2,
                    y + (height - diameter) / 2,
                    diameter,
                    diameter,
                    stroke=ink,
                )
            )
    elif style == "case":
        front, back, spine, box_h = (
            config[key] for key in ("front", "back", "spine", "height")
        )
        if front + back + spine > width or box_h > height:
            raise ValueError("Case dimensions do not fit / 盒封面尺寸超出纸张")
        page.elements.append(
            Element("rect", x, y, front + back + spine, box_h, stroke=ink)
        )
        page.guides.extend(
            [
                (x + back, y, x + back, y + box_h),
                (x + back + spine, y, x + back + spine, y + box_h),
            ]
        )
    elif style == "calibration":
        if min(width, height) < 100:
            raise ValueError(
                "Calibration requires a 100 mm square / 校准需要至少 100 × 100 mm"
            )
        page.elements.append(
            Element("rect", x, y, 100, 100, stroke="#111827", line=0.15)
        )
        for index in range(0, 101, 5):
            tick = 4 if index % 10 == 0 else 2
            page.guides.extend(
                [
                    (x + index, y, x + index, y + tick),
                    (x, y + index, x + tick, y + index),
                ]
            )
        page.elements.append(
            Element("text", x + 8, y + 8, 84, 12, text="100 × 100 mm", font_size=15)
        )
    elif style == "dots":
        if int(width / step) * int(height / step) > 16000:
            raise ValueError("Dot grid exceeds 16000 points / 点阵超过 16000 点")
        for row in range(int(height / step) + 1):
            for col in range(int(width / step) + 1):
                page.elements.append(
                    Element(
                        "ellipse", x + col * step, y + row * step, 0.35, 0.35, fill=ink
                    )
                )
    elif style == "checker":
        for row in range(int(height / step)):
            for col in range(int(width / step)):
                if (row + col) % 2 == 0:
                    page.elements.append(
                        Element(
                            "rect",
                            x + col * step,
                            y + row * step,
                            step,
                            step,
                            fill="#000000",
                        )
                    )
    else:
        for row in range(int(height / step) + 1):
            page.guides.append((x, y + row * step, x + width, y + row * step))
        if style == "grid":
            for col in range(int(width / step) + 1):
                page.guides.append((x + col * step, y, x + col * step, y + height))
    return [page]


def effects(assets, sheet, config, project, current):
    pages = original(assets, sheet, {}, project, current)
    adjustments = {
        key: value
        for key, value in config.items()
        if value
        != {
            "threshold": -1,
            "temperature": 0,
            "exposure": 0,
            "perspective": "",
            "stack": "",
        }.get(key, 1 if isinstance(value, float) else False)
    }
    if raw := adjustments.get("perspective"):
        coordinates = [float(item) for item in raw.split(",")]
        if len(coordinates) != 8 or not all(0 <= item <= 1 for item in coordinates):
            raise ValueError(
                "Use eight normalized corner values / 请输入四角的八个 0–1 坐标"
            )
        adjustments["perspective"] = coordinates
    if raw := adjustments.get("stack"):
        import json

        adjustments["stack"] = json.loads(raw)
        if not isinstance(adjustments["stack"], list):
            raise ValueError(
                "Filter stack must be a JSON list / 参数栈必须为 JSON 列表"
            )
    for page in pages:
        for element in page.elements:
            element.effects = adjustments.copy()
    return pages


TOOLS = {}


def register(key, tool):
    if key in TOOLS:
        raise ValueError(f"Duplicate tool: {key}")
    TOOLS[key] = tool


register(
    "nup",
    Tool(
        "多页合版",
        "N-up",
        "连续排列不同文档的页面，可在序列中保留空格。",
        "Arrange pages from multiple files, with optional blank slots.",
        (
            *GRID[:4],
            Param("order", "排列顺序", "Order", "row", (*ORDER.choices, "bottom")),
            *GRID[5:],
            measures("cell_w", "固定格宽 / mm", "Fixed cell width / mm", 0),
            measures("cell_h", "固定格高 / mm", "Fixed cell height / mm", 0),
            Param("row_sizes", "行高序列 / mm", "Row heights / mm", ""),
            Param("column_sizes", "列宽序列 / mm", "Column widths / mm", ""),
            Param("cell_sequence", "自定义格号顺序", "Custom cell sequence", ""),
            integer("start", "首张起始位置", "First-sheet start position", 1, 10000, 1),
            Param("blocked", "每张禁用格号", "Blocked cells on each sheet", ""),
            Param(
                "last", "末页处理", "Last sheet", "leave", ("leave", "repeat", "center")
            ),
            measures("content_w", "固定成品宽 / mm", "Fixed print width / mm", 0),
            measures("content_h", "固定成品高 / mm", "Fixed print height / mm", 0),
            Param("numbered", "单元格编号", "Number cells", False),
            Param("marks", "裁切标记", "Cut marks", False),
        ),
        standard,
    ),
)
contact = tuple(
    replace(p, default={"rows": 3, "cols": 3, "labels": True}.get(p.key, p.default))
    for p in GRID
)
register(
    "contact",
    Tool(
        "拼图与联系表",
        "Collage & contact sheet",
        "为照片生成网格、横向长图或带文件名的索引。",
        "Build grids, wide strips, or photo indexes with filenames.",
        (
            Param(
                "style",
                "拼图样式",
                "Layout style",
                "grid",
                (
                    "grid",
                    "feature",
                    "masonry",
                    "staggered",
                    "instant",
                    "justified",
                    "ellipse",
                    "heart",
                    "hexagon",
                    "star",
                    "triangle",
                ),
            ),
            *contact,
            measures(
                "target", "自适应行高 / mm", "Justified row height / mm", 48, 500, 10
            ),
            Param(
                "group",
                "自适应布局分组",
                "Justified grouping",
                "none",
                ("none", "date", "folder"),
            ),
        ),
        collage_layout,
    ),
)
register(
    "booklet",
    Tool(
        "小册子",
        "Booklet",
        "生成逐张正反面和分帖。横向左/右装订通常使用短边翻转。",
        "Build signature fronts and backs. Landscape side-binding typically uses short-edge duplex.",
        (
            integer(
                "signature", "每帖页数（0 为整册）", "Signature pages (0 = all)", 0, 128
            ),
            Param("binding", "装订位置", "Binding", "left", ("left", "right", "top")),
            Param("flip", "双面翻转", "Duplex axis", "auto", ("auto", "short", "long")),
            measures("thickness", "纸厚 / mm", "Caliper / mm", 0, 2),
            measures("gutter", "装订留白 / mm", "Gutter / mm", 2),
            Param("marks", "打印折线", "Print fold lines", True),
        ),
        imposed,
    ),
)
register(
    "poster",
    Tool(
        "海报分割",
        "Poster tiling",
        "按成品尺寸和重叠量分片。生成后可按编号单独导出。",
        "Tile one oversized source and re-export individual numbered tiles.",
        (
            measures("final_w", "成品宽 / mm", "Final width / mm", 420, 8000, 1),
            measures("final_h", "成品高 / mm", "Final height / mm", 594, 8000, 1),
            measures("overlap", "重叠 / mm", "Overlap / mm", 5),
            integer("columns", "横向张数（0 自动）", "Columns (0 = auto)", 0, 100),
            integer("rows", "纵向张数（0 自动）", "Rows (0 = auto)", 0, 100),
            Param("marks", "拼接标记", "Assembly marks", True),
            ORDER,
            measures(
                "overlap_x",
                "横向重叠（-1 共用）/ mm",
                "Horizontal overlap (-1 = shared) / mm",
                -1,
                1000,
                -1,
            ),
            measures(
                "overlap_y",
                "纵向重叠（-1 共用）/ mm",
                "Vertical overlap (-1 = shared) / mm",
                -1,
                1000,
                -1,
            ),
            measures(
                "blank_threshold",
                "跳过空白 · 最低墨迹比例 / %",
                "Skip blanks below ink coverage / %",
                0,
                50,
            ),
        ),
        tiled,
    ),
)
register(
    "photo",
    Tool(
        "证件照与照片",
        "ID photo",
        "按毫米尺寸裁切并重复排版，可从部分使用过的纸张继续打印。",
        "Crop and repeat exact-size photos, including partly used sheets.",
        (
            measures("width", "照片宽 / mm", "Photo width / mm", 25, 1000, 1),
            measures("height", "照片高 / mm", "Photo height / mm", 35, 1000, 1),
            measures("gap", "间距 / mm", "Gap / mm", 2),
            integer("copies", "总张数（0 填满）", "Copies (0 = fill)", 0, 10000),
            integer("used", "首张纸已用行数", "Used rows on first sheet", 0, 100),
            Param("rotate", "旋转优化", "Rotate to fit", True),
            Param("border", "裁切框", "Cut borders", True),
            Param(
                "face",
                "自动构图（本地人脸检测）",
                "Automatic face framing (local)",
                False,
            ),
            Param(
                "face_guides",
                "显示头顶、眼睛、下巴参考线",
                "Show crown, eye and chin guides",
                False,
            ),
            Param(
                "electronic",
                "电子版 · 每张独立照片",
                "Digital · one photo per page",
                False,
            ),
        ),
        photos,
    ),
)
register(
    "labels",
    Tool(
        "标签与卡片",
        "Labels & cards",
        "自定义尺寸与编号。在文本中输入 {n} 插入流水号。",
        "Set exact label dimensions. Use {n} to insert a serial number.",
        (
            measures("width", "标签宽 / mm", "Label width / mm", 60, 500, 5),
            measures("height", "标签高 / mm", "Label height / mm", 28, 500, 5),
            measures("gap", "间距 / mm", "Gap / mm", 3),
            integer("used", "首张纸已用行数", "Used rows on first sheet", 0, 100),
            integer("copies", "总张数", "Copies", 12, 10000, 1),
            integer("start", "起始编号", "Starting number", 1, 10000000),
            integer("digits", "编号位数", "Serial digits", 3, 20, 1),
            Param("text", "标签文字", "Label text", "No. {n}"),
        ),
        label,
        False,
    ),
)
register(
    "paper",
    Tool(
        "特种纸与校准",
        "Specialty & calibration",
        "制作实体毫米校准页、光盘封面或可调间距图纸。",
        "Create millimetre calibration sheets, disc covers, and ruled paper.",
        (
            Param(
                "style",
                "样式",
                "Style",
                "grid",
                ("grid", "ruled", "dots", "checker", "disc", "case", "calibration"),
            ),
            measures("step", "间距 / mm", "Pitch / mm", 5, 100, 2),
            measures("outer", "光盘外径 / mm", "Disc outer / mm", 120, 500, 1),
            measures("inner", "光盘内径 / mm", "Disc inner / mm", 23, 500, 1),
            measures("front", "封面宽 / mm", "Front / mm", 129, 1000, 1),
            measures("back", "封底宽 / mm", "Back / mm", 129, 1000, 1),
            measures("spine", "书脊宽 / mm", "Spine / mm", 14, 100, 1),
            measures("height", "盒高 / mm", "Case height / mm", 183, 1000, 1),
        ),
        stationery,
        False,
    ),
)
register(
    "pdf",
    Tool(
        "PDF 页面整理",
        "PDF organizer",
        "按素材顺序和页码序列合并、提取、复制或旋转页面，保留原始尺寸。",
        "Merge, extract, copy and rotate by source order and page sequence. Keep original sizes.",
        (),
        original,
    ),
)
register(
    "image",
    Tool(
        "图片处理",
        "Image adjustments",
        "为所选素材生成带非破坏性参数的处理页面。对 PDF 应用效果时会栅格化。",
        "Apply non-destructive settings. PDF pages with effects are rasterized.",
        (
            *[
                measures(k, zh, en, 1, 4, 0.1)
                for k, zh, en in (
                    ("brightness", "亮度", "Brightness"),
                    ("contrast", "对比度", "Contrast"),
                    ("saturation", "饱和度", "Saturation"),
                    ("gamma", "伽马", "Gamma"),
                    ("sharpness", "锐化", "Sharpness"),
                )
            ],
            integer(
                "threshold", "二值化（-1 关闭）", "Threshold (-1 = off)", -1, 255, -1
            ),
            *[
                Param(k, zh, en, False)
                for k, zh, en in (
                    ("trim", "裁白边", "Trim white"),
                    ("gray", "灰度", "Grayscale"),
                    ("ink", "淡墨", "Ink-saving preview"),
                    ("invert", "反色", "Invert"),
                    ("denoise", "降噪", "Denoise"),
                )
            ],
            measures("temperature", "色温偏移", "Warmth", 0, 150, -150),
            measures("exposure", "曝光 / EV", "Exposure / EV", 0, 4, -4),
            *[
                measures(key, zh, en, 1, 3, 0)
                for key, zh, en in (
                    ("red", "红色通道", "Red gain"),
                    ("green", "绿色通道", "Green gain"),
                    ("blue", "蓝色通道", "Blue gain"),
                )
            ],
            Param("autocontrast", "自动对比度", "Auto contrast", False),
            Param("cleanup", "文档背景清理", "Document background cleanup", False),
            Param("adaptive", "自适应二值化", "Adaptive threshold", False),
            Param("deskew", "自动纠偏（可选 OpenCV）", "Deskew (OpenCV)", False),
            Param(
                "perspective",
                "透视四角（左上开始顺时针）",
                "Perspective corners (clockwise from top-left)",
                "",
            ),
            Param("stack", "可排序参数栈（JSON）", "Ordered filter stack (JSON)", ""),
        ),
        effects,
    ),
)
register(
    "pack",
    Tool(
        "智能装箱",
        "Smart packing",
        "按素材物理尺寸装箱。占用区格式为 x,y,宽,高，使用分号分隔。",
        "Pack sources by physical size. Enter used regions as x,y,width,height; separated by semicolons.",
        (
            measures("scale", "缩放 / %", "Scale / %", 100, 500, 0.1),
            measures("gap", "间距 / mm", "Gap / mm", 2),
            Param("rotate", "允许旋转", "Allow rotation", True),
            Param("strategy", "策略", "Strategy", "area", ("area", "order")),
            Param("used", "首张纸占用区域", "Used areas on first sheet", ""),
        ),
        packed,
    ),
)

TEMPLATES = [
    (
        "contact",
        "九宫格照片索引",
        "Nine-photo index",
        "A4",
        False,
        {"rows": 3, "cols": 3, "labels": True},
    ),
    (
        "nup",
        "双页学习讲义",
        "Two-up handout",
        "A4",
        True,
        {"rows": 1, "cols": 2, "border": True},
    ),
    ("nup", "四页讲义", "Four-up handout", "A4", False, {"rows": 2, "cols": 2}),
    (
        "booklet",
        "16 页分帖 · 骑马钉",
        "16-page saddle stitch",
        "A4",
        True,
        {"signature": 16},
    ),
    ("poster", "A2 海报 · A4 拼接", "A2 poster on A4", "A4", False, {}),
    ("photo", "一寸 · 25 × 35 mm", "ID · 25 × 35 mm", '6"', True, {}),
    (
        "photo",
        "二寸 · 35 × 49 mm",
        "ID · 35 × 49 mm",
        '6"',
        True,
        {"width": 35, "height": 49},
    ),
    (
        "photo",
        "方形签证照 · 51 × 51 mm",
        "Square visa · 51 × 51 mm",
        '6"',
        True,
        {"width": 51, "height": 51},
    ),
    (
        "labels",
        "资产编号标签",
        "Asset tags",
        "A4",
        False,
        {"text": "ASSET-{n}", "copies": 24},
    ),
    ("paper", "5 mm 方格纸", "5 mm grid paper", "A4", False, {}),
    ("paper", "DVD 盒封面", "DVD case cover", "A4", True, {"style": "case"}),
    (
        "paper",
        "100 mm 打印校准",
        "100 mm print calibration",
        "A4",
        False,
        {"style": "calibration"},
    ),
]


register(
    "stitch",
    Tool(
        "扫描件拼接",
        "Tile assembly",
        "按行选择扫描图块，拼成一张物理尺寸明确的大幅页面。",
        "Assemble scan tiles row by row into a full-size page.",
        (
            integer("columns", "列数", "Columns", 2, 100, 1),
            integer("rows", "行数", "Rows", 2, 100, 1),
            measures("width", "成品宽 / mm", "Final width / mm", 420, 5000, 5),
            measures("height", "成品高 / mm", "Final height / mm", 594, 5000, 5),
            measures("overlap", "裁掉的重叠 / mm", "Trim overlap / mm", 0),
            measures("gap", "格间距 / mm", "Gutter / mm", 0),
        ),
        stitched,
    ),
)

register_tools(register, Tool, Param, integer, measures)


TEMPLATES.extend(
    [
        (
            "contact",
            "日期分组照片索引",
            "Dated photo index",
            "A4",
            False,
            {"style": "justified", "group": "date", "labels": True, "target": 48},
        ),
        (
            "folds",
            "A4 三折宣传页",
            "A4 roll-fold leaflet",
            "A4",
            True,
            {"style": "roll", "flap": 2},
        ),
        ("cover", "A5 书衣与书脊", "A5 dust jacket", "A3", True, {"flap": 14}),
        (
            "figure",
            "双栏科研组图",
            "Two-column research figure",
            "A4",
            True,
            {"width": 180, "height": 120, "rows": 2, "cols": 2},
        ),
        (
            "album",
            "月份照片书",
            "Photo book by month",
            "A4",
            True,
            {"group": "date", "dividers": True},
        ),
        (
            "calendar",
            "月历 · ISO 周数",
            "Month planner with ISO weeks",
            "A4",
            True,
            {"weeks": True},
        ),
        (
            "certificate",
            "变量数据证书",
            "Variable data certificate",
            "A4",
            True,
            {
                "title": "Certificate",
                "recipient": "{name}",
                "date_text": "{date}",
                "code": "{n}",
            },
        ),
        (
            "net",
            "毫米长方体纸盒",
            "Measured carton dieline",
            "A4",
            True,
            {"thickness": 0.25},
        ),
        (
            "quality",
            "双面对齐测试",
            "Duplex alignment chart",
            "A4",
            False,
            {"style": "duplex"},
        ),
        (
            "learning",
            "可打印五线谱",
            "Music staff sheet",
            "A4",
            False,
            {"style": "staff", "step": 3},
        ),
        ("vision", "圆点标定板 · 20 mm", "Dot calibration · 20 mm", "A4", True, {}),
    ]
)


def align_scans(assets, sheet, config, project, current):
    from .registration import register_tiles

    return [register_tiles(assets, sheet, **config)]


register(
    "registration",
    Tool(
        "图像自动配准",
        "Align scan tiles",
        "用本地特征匹配连接重叠的图像分片。可靠重叠不足时返回原因。输出可独立移动和旋转。",
        "Match overlapping image tiles locally. Reject unreliable overlaps. Each placed tile stays editable.",
        (
            integer("dpi", "成品 DPI", "Output DPI", 300, 2400, 36),
            integer(
                "max_side",
                "检测图像最长边 / px",
                "Feature image maximum / px",
                1400,
                4000,
                300,
            ),
            integer(
                "minimum_matches", "最低内点数量", "Minimum inlier count", 12, 200, 8
            ),
            measures(
                "max_error", "允许误差 / px", "Reprojection tolerance / px", 3, 10, 0.2
            ),
        ),
        align_scans,
    ),
)
