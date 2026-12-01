"""Schemas for the additional editable production tools."""

from .advanced_layout import album, cover, figure, folded, sequential_binding
from .generators import (
    calendar_pages,
    calibration_pattern,
    certificate,
    learning_paper,
    maintenance,
    paper_net,
)


def register_tools(register, Tool, Param, integer, measures):
    def choice(key, zh, en, default, *values):
        return Param(key, zh, en, default, values)

    def text(key, zh, en, default=""):
        return Param(key, zh, en, default)

    def toggle(key, zh, en, default=True):
        return Param(key, zh, en, default)

    def add(key, zh, en, zh_help, en_help, specs, implementation, sources=False):
        if sources:

            def generate(assets, sheet, config, project, current):
                return implementation(assets, sheet, **config)
        else:

            def generate(assets, sheet, config, project, current):
                return implementation(sheet, **config)

        register(key, Tool(zh, en, zh_help, en_help, tuple(specs), generate, sources))

    bind = choice("binding", "装订位置", "Binding edge", "left", "left", "right", "top")
    duplex = choice("flip", "双面翻转", "Duplex axis", "auto", "auto", "short", "long")
    rows = integer("rows", "行数", "Rows", 2, 30, 1)
    cols = integer("cols", "列数", "Columns", 2, 30, 1)
    gap = measures("gap", "间距 / mm", "Gap / mm", 4)

    add(
        "folds",
        "宣传折页",
        "Folded leaflets",
        "输入素材顺序作为阅读顺序。内卷折的折入页可缩短。",
        "Use reading order as input. The roll-fold panel can be shortened.",
        [
            choice("style", "折法", "Fold", "roll", "half", "roll", "z", "accordion"),
            measures("flap", "卷折页缩短 / mm", "Roll flap reduction / mm", 2, 100),
            choice("binding", "封面侧", "Cover side", "left", "left", "right"),
            duplex,
            toggle("instructions", "添加装配说明", "Include assembly notes", False),
        ],
        folded,
        True,
    )
    add(
        "binding",
        "胶装与活页",
        "Perfect & loose binding",
        "以阅读顺序生成镜像装订边。活页可添加参考孔位。",
        "Create sequential sides with mirrored gutters. Loose-leaf output adds reference punch positions.",
        [
            choice("kind", "装订类型", "Binding type", "perfect", "perfect", "loose"),
            bind,
            measures("gutter", "装订留白 / mm", "Gutter / mm", 10, 100),
            choice("first", "起始印刷面", "Opening side", "front", "front", "back"),
        ],
        sequential_binding,
        True,
    )
    add(
        "cover",
        "书籍封面",
        "Book cover",
        "按封底、封面的顺序选两张素材，可用 blank 留空。以纸叶数与厚度计算书脊。",
        "Select back and front artwork in that order. Use blank for an empty panel. Calculate the spine from leaf count and caliper.",
        [
            measures("panel_w", "单面宽 / mm", "Panel width / mm", 148, 1000, 10),
            measures("panel_h", "书高 / mm", "Cover height / mm", 210, 1000, 10),
            measures("spine", "书脊宽 / mm", "Spine / mm", 8),
            integer(
                "sheets", "纸叶数（0 使用手动值）", "Leaf count (0 = manual)", 0, 2000
            ),
            measures("thickness", "单叶厚度 / mm", "Leaf caliper / mm", 0.11, 10, 0.01),
            measures("flap", "每侧勒口 / mm", "Each flap / mm", 0),
            text("spine_text", "书脊文字", "Spine text"),
        ],
        cover,
        True,
    )
    add(
        "figure",
        "科研组图",
        "Research figures",
        "物理版宽、可编辑编号、像素标定比例尺和局部放大框。处理保留原素材。",
        "Physical column width, editable panel labels, calibrated scale bars and insets from the original sources.",
        [
            measures("width", "版宽 / mm", "Figure width / mm", 180, 1000, 30),
            measures("height", "版高 / mm", "Figure height / mm", 120, 1000, 30),
            rows,
            cols,
            gap,
            text("label", "编号格式", "Panel label", "({letter})"),
            measures("font_size", "标签字号 / pt", "Label type size / pt", 10, 96, 4),
            text("caption", "图例", "Caption"),
            measures("scale", "比例尺长度", "Scale bar length", 0, 100000),
            Param(
                "units_per_pixel",
                "每像素对应长度",
                "Units per pixel",
                0.0,
                low=0,
                high=100000,
                decimals=6,
            ),
            text("unit", "物理单位", "Physical unit", "µm"),
            text("roi", "放大区 l,t,r,b（0–1）", "Inset area l,t,r,b (0–1)"),
            text("ink", "标注颜色", "Annotation color", "#18314a"),
        ],
        figure,
        True,
    )
    add(
        "album",
        "照片书",
        "Photo book",
        "按日期或文件夹分章，生成封面、目录和连续相册页。",
        "Group by capture month or folder and produce a cover, contents and continuous album pages.",
        [
            text("title", "书名", "Title", "Photo book"),
            choice("group", "分组", "Group by", "date", "none", "date", "folder"),
            choice(
                "layout", "照片版式", "Photo layout", "justified", "justified", "grid"
            ),
            rows,
            cols,
            gap,
            toggle("dividers", "章节分隔页", "Chapter dividers"),
            toggle("date_sort", "按拍摄时间排序", "Sort by capture time"),
            toggle("captions", "文件名注释", "File captions"),
        ],
        album,
        True,
    )
    add(
        "calendar",
        "日历与周计划",
        "Calendar & week planner",
        "按起始月份生成可编辑日历。事件用 YYYY-MM-DD=事项，分号分隔。",
        "Create editable pages from the starting month. Enter events as YYYY-MM-DD=note, separated by semicolons.",
        [
            text("start", "起始日期", "Starting date", "2026-01-01"),
            integer("months", "月份数", "Months", 1, 120, 1),
            choice("style", "版式", "Layout", "month", "month", "week"),
            toggle("monday", "周一开始", "Week starts Monday"),
            toggle("weeks", "显示 ISO 周数", "Show ISO week numbers", False),
            text("events", "事件", "Events"),
        ],
        calendar_pages,
    )
    add(
        "certificate",
        "证书与纪念页",
        "Certificates",
        "生成可编辑证书，字段可交给变量数据合并。",
        "Generate an editable certificate. Merge text and QR fields with variable data.",
        [
            text("title", "标题", "Title", "Certificate"),
            text("recipient", "获奖者", "Recipient", "{name}"),
            text("body", "正文", "Body", "In recognition of your contribution."),
            text("date_text", "日期", "Date", "{date}"),
            text("signature", "签名区", "Signature", "Signature"),
            text("code", "二维码内容", "QR value"),
            text("ink", "图文颜色", "Ink", "#274765"),
        ],
        certificate,
    )
    add(
        "net",
        "纸制品展开图",
        "Paper dielines",
        "按毫米生成盒、信封、纸套、折卡及圆筒的裁切线和折线。",
        "Produce millimetre-accurate cut and score lines for boxes, envelopes, sleeves, cards and cylinders.",
        [
            choice(
                "style",
                "纸制品",
                "Paper product",
                "box",
                "box",
                "envelope",
                "sleeve",
                "card",
                "cylinder",
            ),
            measures(
                "length", "长 / 直径 / mm", "Length or diameter / mm", 52, 1000, 5
            ),
            measures("width", "宽 / mm", "Width / mm", 34, 1000, 5),
            measures("height", "高 / 翻盖 / mm", "Height or flap / mm", 25, 1000, 5),
            measures("tab", "粘贴边 / mm", "Glue flap / mm", 8, 100, 1),
            measures("thickness", "纸厚 / mm", "Caliper / mm", 0.25, 5),
            toggle("interior", "按内尺寸计算", "Use inside dimensions"),
            toggle("instructions", "显示组装说明", "Include assembly notes"),
        ],
        paper_net,
    )
    add(
        "quality",
        "打印质量测试",
        "Printer test charts",
        "生成颜色、灰阶、线宽、小字号与双面对齐通用测试样张。",
        "Generate generic color, tonal, stroke, small-type and duplex-registration sheets.",
        [
            choice(
                "style",
                "图案",
                "Pattern",
                "combined",
                "combined",
                "colors",
                "gray",
                "lines",
                "duplex",
            ),
            integer("density", "步级", "Steps", 12, 64, 2),
            measures("line_width", "最细线宽 / mm", "Minimum line / mm", 0.2, 5, 0.01),
            integer("region", "测试区比例 / %", "Test area / %", 90, 100, 10),
        ],
        maintenance,
    )
    add(
        "learning",
        "学习与坐标纸",
        "Practice & graph paper",
        "生成五线谱、四线三格、田字格、米字格、标尺及对数坐标。",
        "Make music staves, handwriting guides, millimetre rulers, and linear or logarithmic graph paper.",
        [
            choice(
                "style",
                "样式",
                "Style",
                "staff",
                "staff",
                "four",
                "mi",
                "tian",
                "ruler",
                "coordinates",
                "log",
            ),
            measures("step", "间距 / mm", "Spacing / mm", 5, 100, 2),
            integer(
                "units",
                "标尺厘米数 / 对数十进位数",
                "Ruler centimetres or log decades",
                10,
                50,
                1,
            ),
        ],
        learning_paper,
    )
    add(
        "vision",
        "视觉标定板",
        "Vision calibration",
        "以毫米生成矢量棋盘、圆点、ArUco、ChArUco 或 AprilTag。标记字典需要本地 OpenCV。",
        "Generate physical checkerboards, dots, ArUco, ChArUco and AprilTag. Dictionaries require local OpenCV.",
        [
            choice(
                "style",
                "标定图案",
                "Pattern",
                "dots",
                "dots",
                "checker",
                "aruco",
                "charuco",
                "apriltag",
            ),
            integer("columns", "列数", "Columns", 9, 50, 1),
            integer("rows", "行数", "Rows", 6, 50, 1),
            measures("pitch", "格边长 / mm", "Square pitch / mm", 20, 200, 1),
            measures(
                "marker",
                "标记边长 / 圆点直径 / mm",
                "Marker side or dot diameter / mm",
                13,
                200,
                1,
            ),
            choice(
                "dictionary",
                "字典",
                "Dictionary",
                "DICT_4X4_50",
                "DICT_4X4_50",
                "DICT_5X5_100",
                "DICT_6X6_250",
                "DICT_APRILTAG_16h5",
                "DICT_APRILTAG_25h9",
                "DICT_APRILTAG_36h11",
            ),
            integer("start", "起始标记编号", "First marker ID", 0, 5000),
        ],
        calibration_pattern,
    )
