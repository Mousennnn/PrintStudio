from __future__ import annotations

import copy
import json
import logging
import os
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

from PySide6.QtCore import (
    QDate,
    QSize,
    QStandardPaths,
    Qt,
    QThreadPool,
    QTimer,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPixmap,
)
from PySide6.QtPrintSupport import QAbstractPrintDialog, QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QInputDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QWidget,
)

from . import batch, printing
from .canvas import Canvas
from .editable_documents import EDITABLE_DOCUMENTS, document_pages, read_document
from .editor_views import DEFAULT as DEFAULT_CURVE
from .editor_views import EditorViews
from .filter_views import FilterViews
from .jobs import Cancelled, Job
from .layout import place, sequence
from .local_record_views import LocalRecordViews
from .model import PAPERS, Element, Page, Project, convert, uid
from .preflight import inspect_report
from .production_views import ProductionViews
from .project_tabs import ProjectTabs
from .render import export_images, export_pdf, preview, rotated_box
from .settings import SettingsManager
from .shortcuts import Shortcut, current, sequence as shortcut_sequence
from .sources import SUPPORTED, PasswordRequired, collect, inspect, natural
from .storage import atomic_target, load, save
from .theme import icon, stylesheet
from .tools import TEMPLATES, TOOLS
from .ui_parts import column, label, row, widget
from .workflow_view import WorkflowView
from .workshop_views import WorkshopViews
from .workspace_state import PreviewCache, preview_key
from .workspace_views import MeasureSpin, WorkspaceViews

DATA = Path(__file__).with_name("data")
NAV_ICONS = {
    "edit": "edit",
    "nup": "grid",
    "contact": "image",
    "booklet": "book",
    "poster": "poster",
    "stitch": "tiles",
    "photo": "photo",
    "labels": "tag",
    "paper": "paper",
    "pdf": "paper",
    "image": "adjust",
    "pack": "pack",
}
CHOICES_ZH = {
    "row": "逐行",
    "column": "逐列",
    "rtl": "从右到左",
    "snake": "蛇形",
    "reverse": "反序",
    "contain": "适应",
    "cover": "填满裁切",
    "stretch": "拉伸",
    "auto": "沿折线",
    "left": "左侧",
    "right": "右侧",
    "top": "顶部",
    "short": "短边",
    "long": "长边",
    "grid": "网格",
    "bottom": "由下向上",
    "none": "不分组",
    "date": "按月份",
    "folder": "按目录",
    "leave": "留白",
    "repeat": "重复素材",
    "justified": "等高自适应行",
    "star": "星形",
    "ellipse": "圆形 / 椭圆",
    "heart": "爱心",
    "hexagon": "六角蜂巢",
    "triangle": "三角形",
    "perfect": "胶装",
    "loose": "活页",
    "half": "对折",
    "roll": "三折卷折",
    "z": "Z 字折",
    "accordion": "四折手风琴",
    "front": "正面",
    "back": "反面",
    "month": "月历",
    "week": "周计划",
    "box": "长方体盒",
    "envelope": "信封",
    "sleeve": "纸套",
    "card": "折卡",
    "cylinder": "圆筒",
    "combined": "颜色、灰阶和线条",
    "colors": "颜色",
    "gray": "灰阶",
    "lines": "线宽与字号",
    "duplex": "双面对位",
    "staff": "五线谱",
    "four": "四线三格",
    "mi": "米字格",
    "tian": "田字格",
    "ruler": "标尺",
    "coordinates": "坐标网格",
    "log": "对数坐标",
    "feature": "主图与副图",
    "masonry": "瀑布流",
    "staggered": "交错",
    "instant": "拍立得",
    "ruled": "横线纸",
    "dots": "点阵纸",
    "checker": "棋盘格",
    "disc": "光盘盘面",
    "case": "光盘盒封面",
    "calibration": "100 mm 校准",
    "area": "优先节省纸张",
    "order": "顺序优先",
    "center": "居中",
}
ELEMENTS = {
    "text": ("文本", "Text"),
    "rich": ("富文本", "Rich text"),
    "table": ("表格", "Table"),
    "star": ("星形", "Star"),
    "roundrect": ("圆角矩形", "Rounded rectangle"),
    "path": ("贝塞尔路径", "Bezier path"),
    "rect": ("矩形", "Rectangle"),
    "ellipse": ("椭圆", "Ellipse"),
    "polygon": ("三角形", "Triangle"),
    "line": ("直线", "Line"),
    "arrow": ("箭头", "Arrow"),
    "qr": ("二维码", "QR code"),
    "barcode": ("Code 128", "Code 128"),
}


class Window(
    EditorViews,
    WorkspaceViews,
    ProductionViews,
    WorkshopViews,
    WorkflowView,
    ProjectTabs,
    LocalRecordViews,
    FilterViews,
    QMainWindow,
):
    def __init__(self, state_dir=None):
        super().__init__()
        self.settings = SettingsManager()
        self.preferences = self.settings.backend
        self.english = self.settings.english()
        self.theme = self.settings.get("theme")
        self.settings_center = None
        self.base_font = QFont(QApplication.font())
        user_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
        self.state_dir = Path(state_dir or user_dir or Path.home() / ".printstudio")
        self.state_dir.mkdir(parents=True, exist_ok=True)
        temp_root = self.settings.get("workspace/temp_directory")
        try:
            self.session = tempfile.TemporaryDirectory(prefix="printstudio-", dir=temp_root or None)
        except OSError:
            self.session = tempfile.TemporaryDirectory(prefix="printstudio-")
            logging.getLogger("printstudio").warning("Temporary folder unavailable: %s", temp_root)
        self.cache = self.state_dir / "assets"
        self.cache.mkdir(exist_ok=True)
        self.preview_cache = PreviewCache(self.state_dir / "thumbnails")
        self.recovery = self.state_dir / "recovery.printstudio"
        self.project = self.blank_project()
        self.path = None
        self.index = 0
        self.dirty = False
        self.recovery_pending = False
        self.undo_history = []
        self.redo_history = []
        self.selected = []
        self.clipboard = []
        self.mode = "edit"
        self.snap = 0
        self.smart_snap = self.settings.get("workspace/smart_snap")
        self.units = "mm"
        self.show_sidebars = True
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self.jobs = set()
        self.task = None
        self.preview_job = None
        self.layer_job = None
        self.layer_input = None
        self.preview_serial = 0
        self.view_mode = "normal"
        self.actions = []
        self.shortcuts = {}
        self.paper_controls = {}
        self.param_controls = {}
        self.property_controls = {}
        self.setMinimumSize(870, 580)
        self.resize(self.settings.get("general/window_width"), self.settings.get("general/window_height"))
        self.initialize_tabs()
        self.build()
        if self.settings.get("general/remember_window"):
            if geometry := self.settings.geometry("geometry"):
                self.restoreGeometry(geometry)
            if split := self.settings.geometry("splitter"):
                self.splitter.restoreState(split)
        self.refresh(reset=True)
        self.autosave = QTimer(self)
        self.autosave.timeout.connect(self.autosave_project)
        self.apply_operational_preferences()
        scheme_changed = getattr(QApplication.styleHints(), "colorSchemeChanged", None)
        if scheme_changed is not None:
            scheme_changed.connect(self.system_scheme_changed)

    def blank_project(self):
        width, height = PAPERS[self.settings.get("output/paper")]
        margins = (min(10, width / 5), min(10, height / 5)) * 2
        return Project(pages=[Page(width=width, height=height, margins=margins)])

    def initial_workspace(self, path=None):
        if path:
            self.open_path(path)
            return
        recoveries = self.recovery_paths()
        if recoveries and self.settings.get("workspace/recovery") == "latest":
            self.open_path(max(recoveries, key=lambda file: file.stat().st_mtime_ns), recovery=True)
            return
        startup = self.settings.get("general/startup")
        if startup == "last":
            self.restore_saved_workspace()
        elif startup == "example":
            self.open_example()
        if recoveries and self.settings.get("general/startup_tips"):
            self.message(self.trs("发现自动保存，可从「文件」恢复", "Autosave available in File → Recover"))

    def restore_saved_workspace(self):
        previous = self.preferences.value("workspace/open_projects", None)
        if previous is None:
            previous = [self.preferences.value("workspace/last_project", "")]
        elif isinstance(previous, str):
            previous = [previous]
        if not isinstance(previous, (list, tuple)):
            return
        paths = list(dict.fromkeys(
            value for value in previous if isinstance(value, str) and value and Path(value).is_file()
        ))
        active = self.preferences.value("workspace/active_project", "")
        active_tab = None

        def restore_next():
            nonlocal active_tab
            if not paths:
                if active_tab is not None:
                    self.tab_bar.setCurrentIndex(self.tab_index(active_tab))
                return
            filename = paths.pop(0)
            if self.path:
                self.new_tab()

            def loaded():
                nonlocal active_tab
                if filename == active:
                    active_tab = self.tab_id
                restore_next()

            def unavailable(error):
                logging.getLogger("printstudio").warning("Could not restore %s: %s", filename, error)
                restore_next()

            self.open_path(filename, on_loaded=loaded, on_error=unavailable)

        restore_next()

    def apply_operational_preferences(self):
        self.smart_snap = self.canvas.smart_snap = self.settings.get("workspace/smart_snap")
        self.autosave.setInterval(self.settings.get("workspace/autosave_seconds") * 1000)
        if self.settings.get("workspace/autosave"):
            self.autosave.start()
        else:
            self.autosave.stop()
        memory = self.settings.get("advanced/cache_memory") * 1024**2
        disk = self.settings.get("advanced/cache_disk") * 1024**2
        if (memory, disk) != (self.preview_cache.memory, self.preview_cache.disk):
            self.run_job(lambda _check, _progress: self.preview_cache.set_limits(memory, disk), lambda _: None)
        self.configure_logging()

    def configure_logging(self):
        from logging.handlers import RotatingFileHandler

        if not hasattr(self, "diagnostic_log"):
            logger = logging.getLogger("printstudio")
            self.diagnostic_log = logger
            target = self.state_dir / "environment" / "application.log"
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                handler = RotatingFileHandler(
                    target, maxBytes=1024**2, backupCount=2, encoding="utf-8", delay=True,
                )
            except OSError:
                return
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logger.addHandler(handler)
            self.diagnostic_log_handler = handler
        self.diagnostic_log.setLevel(self.settings.get("advanced/log_level").upper())

    def apply_preferences(self, changes, bindings):
        self.settings.save(changes)
        for key, value in bindings.items():
            spec = self.shortcuts[key]
            if value == spec.default:
                self.preferences.remove(f"shortcut/{key}")
            else:
                self.preferences.setValue(f"shortcut/{key}", value)
            spec.action.setShortcut(shortcut_sequence(value))
        self.preferences.sync()
        self.apply_operational_preferences()
        if any(key in {"language", "theme"} or key.startswith("appearance/") for key in changes):
            self.english = self.settings.english()
            self.theme = self.settings.get("theme")
            self.rebuild_workspace()

    def change_theme(self, theme):
        if not self.task:
            self.apply_preferences({"theme": theme}, {})

    def change_language(self):
        if not self.task:
            self.apply_preferences({"language": "zh" if self.english else "en"}, {})

    def rebuild_workspace(self):
        sizes = self.splitter.sizes()
        transform = self.canvas.transform()
        center = self.canvas.mapToScene(self.canvas.viewport().rect().center())
        self.build()
        self.splitter.setSizes(sizes)
        self.refresh(assets=True)
        self.canvas.setTransform(transform)
        self.canvas.centerOn(center)
        self.queue_preview()

    def system_scheme_changed(self, *_):
        if self.theme == "system":
            self.apply_theme()

    def apply_theme(self):
        self.dark = self.theme == "dark" or (
            self.theme == "system"
            and QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        )
        app = QApplication.instance()
        font = QFont(self.base_font)
        family = self.settings.get("appearance/font")
        if family in QFontDatabase.families():
            font.setFamilies([family, *[name for name in font.families() if name != family]])
        size = self.settings.get("appearance/font_size")
        scale = self.settings.get("appearance/scale") / 100
        font.setPixelSize(round(size * scale))
        app.setFont(font)
        app.setStyleSheet(stylesheet(
            self.dark, self.settings.get("appearance/accent"), size, scale,
            self.settings.get("appearance/density"),
        ))
        effect = Qt.UIEffect
        for flag in (effect.UI_AnimateMenu, effect.UI_FadeMenu, effect.UI_AnimateCombo,
                     effect.UI_AnimateTooltip, effect.UI_FadeTooltip):
            app.setEffectEnabled(flag, self.settings.get("appearance/animations"))

    def show_settings(self, category="general"):
        if self.settings_center is None:
            from .settings_view import SettingsCenter

            self.settings_center = SettingsCenter(self)
        self.settings_center.open_page(category)
        self.settings_center.show()
        self.settings_center.raise_()
        self.settings_center.activateWindow()

    def setting_directory(self, key):
        for name in (key, "general/work_directory"):
            if (value := self.settings.get(name)) and Path(value).is_dir():
                return str(Path(value).absolute())
        return ""

    def trs(self, zh, en):
        return en if self.english else zh

    @property
    def page(self):
        return self.project.pages[self.index]

    def glyph(self, name, primary=False):
        return icon(
            name, "#ffffff" if primary else "#aebddb" if self.dark else "#506482"
        )

    def button(self, text, operation, icon_name=None, *, primary=False, tip=None):
        button = QPushButton(text)
        if primary:
            button.setObjectName("primary")
        if icon_name:
            button.setIcon(self.glyph(icon_name, primary))
            button.setIconSize(QSize(16, 16))
        if tip:
            button.setToolTip(tip)
            button.setAccessibleName(tip)
        button.clicked.connect(operation)
        return button

    def form(self, layout):
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setVerticalSpacing(8)
        layout.addLayout(form)
        return form

    def combo(self, values, initial):
        combo = QComboBox()
        for value, name in values:
            combo.addItem(name, value)
        combo.setCurrentIndex(max(0, combo.findData(initial)))
        return combo

    def number(self, val, low, high, decimals=2, unit=""):
        if unit in {"mm", "cm", "in", "pt", "px"} and decimals:
            control = MeasureSpin(unit, self.page.dpi)
        else:
            control = QDoubleSpinBox() if decimals else QSpinBox()
        if decimals:
            control.setDecimals(decimals)
        control.setRange(low, high)
        control.setValue(val)
        control.setKeyboardTracking(False)
        if unit:
            control.setSuffix(" " + unit)
        return control

    def action(self, menu, zh, en, handler, shortcut=None):
        command = QAction(self.trs(zh, en), self)
        if shortcut:
            spec = Shortcut(en, (zh, en), menu.property("shortcutGroup"), shortcut, command)
            self.shortcuts[en] = spec
            command.setShortcut(shortcut_sequence(current(self.preferences, spec)))
        command.triggered.connect(handler)
        menu.addAction(command)
        self.actions.append((command, en))
        return command

    def build(self):
        self.apply_theme()
        self.setWindowIcon(self.glyph("logo"))
        for previous, _ in self.actions:
            previous.deleteLater()
        self.actions.clear()
        self.shortcuts.clear()
        self.build_menus()
        main = QWidget()
        root = column(main, spacing=0)
        self.setCentralWidget(main)

        header = widget("header")
        toolbar = row(header, (18, 11, 18, 11), 8)
        logotype = label("", "")
        logotype.setPixmap(self.glyph("logo").pixmap(26, 26))
        toolbar.addWidget(logotype)
        toolbar.addWidget(label("Print Studio", "brand"))
        toolbar.addSpacing(16)
        self.doc_title = label("", "quiet")
        toolbar.addWidget(self.doc_title, 1)
        for name, tip, op in (
            ("open", self.trs("打开项目", "Open project"), self.open_dialog),
            ("save", self.trs("保存项目", "Save project"), self.save_project),
            ("undo", self.trs("撤销", "Undo"), self.undo),
            ("redo", self.trs("重做", "Redo"), self.redo),
        ):
            toolbar.addWidget(self.button("", op, name, tip=tip))
        toolbar.addSpacing(7)
        toolbar.addWidget(
            self.button(self.trs("打印", "Print"), self.print_dialog, "print")
        )
        toolbar.addWidget(
            self.button(
                self.trs("导出", "Export"), self.export_dialog, "export", primary=True
            )
        )
        root.addWidget(header)
        self.build_tabs(root)
        self.tab_bar.tabMoved.connect(self.tab_order)

        self.splitter = QSplitter()
        self.splitter.setChildrenCollapsible(False)
        root.addWidget(self.splitter, 1)
        self.build_side()
        self.build_stage()
        self.build_inspector()
        self.splitter.setSizes([218, 902, 282])
        self.splitter.setStretchFactor(1, 1)

        footer = widget("bottom")
        status = row(footer, (16, 6, 16, 6))
        self.status = label(self.trs("就绪", "Ready"), "quiet")
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(84)
        self.progress.hide()
        self.cancel = self.button(self.trs("取消任务", "Cancel task"), self.cancel_task)
        self.cancel.hide()
        self.sheet_status = label("", "quiet")
        status.addWidget(self.status, 1)
        status.addWidget(self.progress)
        status.addWidget(self.cancel)
        status.addWidget(self.sheet_status)
        root.addWidget(footer)
        self.nav.setCurrentRow(self.tool_keys().index(self.mode))

    def build_menus(self):
        bar = self.menuBar()
        bar.clear()
        bar.setNativeMenuBar(False)
        file = bar.addMenu(self.trs("文件", "File"))
        file.setProperty("shortcutGroup", ("文件", "File"))
        self.action(file, "新建项目", "New project", self.new_project, "Ctrl+N")
        self.action(file, "新项目标签", "New project tab", self.new_tab, "Ctrl+T")
        self.action(
            file,
            "关闭当前标签",
            "Close current tab",
            lambda: self.close_tab(self.tab_bar.currentIndex()),
            "Ctrl+W",
        )
        self.action(file, "打开项目", "Open project", self.open_dialog, "Ctrl+O")
        self.action(file, "最近项目", "Recent projects", self.recent)
        self.action(file, "保存项目", "Save project", self.save_project, "Ctrl+S")
        self.action(
            file,
            "项目另存为",
            "Save as",
            lambda: self.save_project(force=True),
            "Ctrl+Shift+S",
        )
        self.action(
            file,
            "打包项目",
            "Package project",
            lambda: self.save_project(force=True, package=True),
        )
        self.action(file, "恢复自动保存", "Recover autosave", self.recover)
        self.action(file, "创建项目快照", "Create snapshot", self.make_snapshot)
        self.action(file, "打开项目快照", "Open snapshot", self.restore_snapshot)
        self.action(
            file, "导出多格式 ZIP", "Export multi-format ZIP", self.output_archive
        )
        file.addSeparator()
        self.action(file, "导入文件", "Import files", self.import_dialog, "Ctrl+I")
        self.action(
            file,
            "导入可编辑文档…",
            "Import editable document…",
            self.import_editable_dialog,
        )
        self.action(file, "导入文件夹", "Import folder", self.import_folder)
        self.action(
            file, "导入剪贴板图片", "Import clipboard image", self.import_clipboard
        )
        self.action(file, "导出", "Export", self.export_dialog, "Ctrl+E")
        self.action(file, "打印", "Print", self.print_dialog, "Ctrl+P")
        edit = bar.addMenu(self.trs("编辑", "Edit"))
        edit.setProperty("shortcutGroup", ("编辑", "Edit"))
        for zh, en, handler, key in (
            ("撤销", "Undo", self.undo, "Ctrl+Z"),
            ("重做", "Redo", self.redo, "Ctrl+Shift+Z"),
            ("全选元素", "Select all elements", self.select_all, "Ctrl+A"),
            ("复制元素", "Copy elements", self.copy_elements, "Ctrl+C"),
            ("剪切元素", "Cut elements", self.cut_elements, "Ctrl+X"),
            ("粘贴元素", "Paste elements", self.paste_elements, "Ctrl+V"),
            ("删除元素", "Delete elements", self.delete_elements, "Delete"),
            ("组合", "Group", lambda: self.group(True), "Ctrl+G"),
            ("取消组合", "Ungroup", lambda: self.group(False), "Ctrl+Shift+G"),
            (
                "移动到最上层",
                "Bring to front",
                lambda: self.reorder_elements(True),
                None,
            ),
            (
                "移动到最下层",
                "Send to back",
                lambda: self.reorder_elements(False),
                None,
            ),
            (
                "左对齐所选元素",
                "Align selected left",
                lambda: self.align_items("x"),
                None,
            ),
            (
                "顶对齐所选元素",
                "Align selected top",
                lambda: self.align_items("y"),
                None,
            ),
            ("等距横向分布", "Distribute horizontally", self.distribute, None),
        ):
            self.action(edit, zh, en, handler, key)
        self.action(edit, "整体变换", "Transform selection", self.transform_selection)
        self.action(edit, "交换所选素材", "Swap selected sources", self.swap_assets)
        self.action(edit, "图形布尔运算", "Shape operations", self.shape_operation)
        self.action(
            edit, "从所选创建母版", "Create master from selection", self.create_master
        )
        self.action(edit, "应用母版", "Apply master", self.apply_master)
        view = bar.addMenu(self.trs("视图", "View"))
        view.setProperty("shortcutGroup", ("视图", "View"))
        self.action(
            view, "适应页面", "Fit page", lambda: self.canvas.fit_paper(), "Ctrl+0"
        )
        self.action(
            view, "页面管理", "Page organizer", self.page_overview, "Ctrl+Shift+P"
        )
        self.action(view, "适应宽度", "Fit width", lambda: self.canvas.fit_paper(True))
        self.action(view, "实际尺寸参考", "Actual-size reference", self.actual_size)
        self.action(
            view, "灰度预览", "Grayscale preview", lambda: self.set_view("gray")
        )
        self.action(
            view, "双面叠加预览", "Duplex overlay", lambda: self.set_view("overlay")
        )
        self.action(
            view, "双页展开", "Two-page spread", lambda: self.set_view("spread")
        )
        self.action(view, "常规预览", "Normal preview", lambda: self.set_view("normal"))
        self.action(view, "ICC 软打样", "ICC soft proof", self.proof_view)
        self.action(
            view,
            "加工前后对照",
            "Original and adjusted",
            lambda: self.set_view("before"),
        )
        self.action(
            view, "裁切后预览", "Trimmed preview", lambda: self.set_view("trimmed")
        )

        self.action(
            view, "切换侧栏", "Toggle sidebars", self.toggle_sidebars, "Ctrl+Shift+B"
        )
        self.action(
            view,
            "全屏",
            "Fullscreen",
            lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen(),
            "F11",
        )
        tools = bar.addMenu(self.trs("工具", "Tools"))
        tools.setProperty("shortcutGroup", ("工具", "Tools"))
        self.action(
            tools, "命令面板", "Command palette", self.command_palette, "Ctrl+K"
        )
        self.action(tools, "印前检查", "Preflight", self.preflight)
        self.action(tools, "PDF 结构工具", "PDF structure tools", self.pdf_dialog)
        self.action(
            tools, "提取 PDF 内容", "Extract PDF contents", self.extract_pdf_contents
        )
        self.action(tools, "可变数据合并", "Variable data merge", self.variable_data)
        self.action(tools, "批量工作流", "Batch workflow", self.workflow_dialog)
        self.action(tools, "节点工作流", "Workflow graph", self.workflow_canvas)
        self.action(tools, "模板中心", "Template center", self.template_center)
        self.action(tools, "保存工具预设", "Save tool preset", self.save_preset)
        self.action(tools, "打印机与队列", "Printers & queue", self.printer_manager)
        self.action(tools, "打印校准", "Print calibration", self.calibration)
        self.action(
            tools,
            "多点仿射校准",
            "Multi-point affine calibration",
            self.affine_calibration,
        )

        self.action(tools, "打印历史", "Print history", self.print_history)
        self.action(
            tools, "本地设备验收记录", "Hardware test record", self.record_hardware
        )
        self.action(tools, "示例项目", "Example project", self.open_example)
        self.action(
            tools, "管理 CUPS 打印任务", "Manage CUPS print jobs", self.manage_queue
        )
        self.action(
            tools, "栅格导出色彩配置", "Raster export color profile", self.color_dialog
        )
        self.action(
            tools,
            "页眉、页脚和水印",
            "Headers, footers and watermarks",
            self.page_marks,
        )
        self.action(tools, "海报拼接总览", "Poster assembly map", self.poster_map)
        self.action(
            tools, "本机导入能力", "Local import capabilities", self.conversion_report
        )
        self.action(
            tools,
            "从项目创建模板",
            "Save project as template",
            lambda: self.project_template(),
        )
        self.action(
            tools,
            "从当前页创建模板",
            "Save page as template",
            lambda: self.project_template(True),
        )
        self.action(
            tools, "打开项目模板", "Open project template", self.open_project_template
        )
        self.action(
            tools,
            "标记所选占用区",
            "Reserve selected item bounds",
            self.reserve_element,
        )
        self.action(
            tools, "清除本页占用区", "Clear used areas", self.clear_reservations
        )
        self.action(tools, "本地任务队列", "Local workflow queue", self.queue_dialog)
        self.action(
            tools,
            "监听目录并转换 PDF",
            "Watch folder for PDF conversion",
            self.watch_dialog,
        )
        self.action(tools, "扫描仪工作站", "Scanner workstation", self.scan_dialog)
        self.action(tools, "手动双面打印", "Manual duplex printing", self.manual_duplex)
        self.action(
            tools, "比较当前页装箱方案", "Compare packing plans", self.compare_packing
        )
        self.action(tools, "分卷归档索引", "Archive volumes", self.archive_inventory)
        self.action(
            tools,
            "保存归档校验清单",
            "Save archive manifest",
            self.save_archive_manifest,
        )
        self.action(
            tools,
            "将当前项目转为骑马钉",
            "Impose the current project",
            self.impose_current_book,
        )
        self.action(tools, "编辑 PDF 书签", "Edit PDF bookmarks", self.edit_bookmarks)
        self.action(
            tools, "图片处理参数栈", "Image filter stack", self.edit_filter_stack
        )
        options = bar.addMenu(self.trs("设置", "Settings"))
        options.setProperty("shortcutGroup", ("设置", "Settings"))
        self.action(options, "设置…", "Settings…", lambda: self.show_settings(), "Ctrl+,")
        self.action(options, "关于 Print Studio", "About Print Studio", self.about_studio)
        help_menu = bar.addMenu(self.trs("帮助", "Help"))
        self.action(help_menu, "关于 Print Studio", "About Print Studio", self.about_studio)

    def about_studio(self):
        self.show_settings("about")

    def reset_workspace(self):
        self.resize(1400, 890)
        self.splitter.setSizes([218, 902, 282])
        self.canvas.fit_paper()

    @staticmethod
    def tool_keys():
        return [*NAV_ICONS, *(key for key in TOOLS if key not in NAV_ICONS)]

    def build_side(self):
        self.side = widget("side")
        self.side.setMinimumWidth(175)
        layout = column(self.side, (13, 16, 13, 12), 8)
        layout.addWidget(label(self.trs("排版工具", "LAYOUT TOOLS"), "section"))
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setMaximumHeight(365)
        self.nav.setMinimumHeight(210)
        for key in self.tool_keys():
            sign = NAV_ICONS.get(key, "paper")
            text = (
                self.trs("自由排版", "Free layout")
                if key == "edit"
                else self.trs(TOOLS[key].zh, TOOLS[key].en)
            )
            item = QListWidgetItem(self.glyph(sign), text)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.nav.addItem(item)
        tool_search = QLineEdit()
        tool_search.setPlaceholderText(self.trs("查找工具", "Find tools"))

        def filter_tools(value):
            for i in range(self.nav.count()):
                item = self.nav.item(i)
                item.setHidden(
                    value.casefold() not in item.text().casefold()
                    and item != self.nav.currentItem()
                )

        tool_search.textChanged.connect(filter_tools)
        layout.addWidget(tool_search)
        self.nav.currentItemChanged.connect(self.on_mode)
        layout.addWidget(self.nav, 3)
        self.workspace_tabs = QTabWidget()
        layout.addWidget(self.workspace_tabs, 3)
        media = QWidget()
        section = column(media, (0, 8, 0, 0))
        self.asset_filter = QLineEdit()
        self.asset_filter.setPlaceholderText(self.trs("筛选素材", "Filter sources"))
        self.asset_filter.setToolTip(
            "type:pdf · tag:ABC · group:2026 · px:1500 · mb:1 · after:2025 · favorite:yes"
        )
        self.asset_filter.textChanged.connect(self.filter_assets)
        section.addWidget(self.asset_filter)
        self.assets = QListWidget()
        self.assets.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.assets.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.assets.model().rowsMoved.connect(self.asset_order)
        self.assets.itemDoubleClicked.connect(self.add_asset_item)
        self.assets.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.assets.customContextMenuRequested.connect(self.asset_menu)
        self.assets.setIconSize(QSize(32, 32))
        section.addWidget(self.assets, 1)
        section.addWidget(
            self.button(
                self.trs("导入素材", "Import sources"), self.import_dialog, "plus"
            )
        )
        self.workspace_tabs.addTab(media, self.trs("素材", "Sources"))

        pages = QWidget()
        section = column(pages, (0, 8, 0, 0))
        self.pages = QListWidget()
        self.pages.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.pages.model().rowsMoved.connect(self.page_order)
        self.pages.currentRowChanged.connect(self.go)
        self.pages.setIconSize(QSize(34, 39))
        section.addWidget(self.pages, 1)
        buttons = row(spacing=4)
        buttons.addWidget(
            self.button("+", self.add_page, tip=self.trs("新增页面", "Add page"))
        )
        buttons.addWidget(
            self.button(
                "＋1", self.copy_page, tip=self.trs("复制页面", "Duplicate page")
            )
        )
        buttons.addWidget(
            self.button("−", self.delete_page, tip=self.trs("删除页面", "Delete page"))
        )
        buttons.addWidget(
            self.button(
                "",
                self.page_overview,
                "grid",
                tip=self.trs("页面管理", "Page organizer"),
            )
        )
        section.addLayout(buttons)
        self.workspace_tabs.addTab(pages, self.trs("页面", "Pages"))
        self.splitter.addWidget(self.side)

    def build_stage(self):
        area = QWidget()
        layout = column(area, spacing=0)
        stage = widget("stagebar")
        bar = row(stage, (14, 9, 14, 9), 7)
        self.stage_title = label(self.trs("自由排版", "Free layout"), "title")
        bar.addWidget(self.stage_title)
        bar.addStretch()
        self.add_menu = QMenu(self)
        for key, names in ELEMENTS.items():
            command = self.add_menu.addAction(self.trs(*names))
            command.triggered.connect(
                lambda checked=False, kind=key: self.add_element(kind)
            )
        for zh, en, kind in (
            ("动态页码", "Page number", "number"),
            ("日期", "Date", "date"),
        ):
            command = self.add_menu.addAction(self.trs(zh, en))
            command.triggered.connect(
                lambda checked=False, kind=kind: self.add_element(kind)
            )
        add = self.button(self.trs("添加元素", "Add element"), lambda: None, "plus")
        add.setMenu(self.add_menu)
        bar.addWidget(add)
        bar.addWidget(
            self.button(self.trs("模板", "Templates"), self.template_center, "tiles")
        )
        bar.addWidget(
            self.button(
                "", self.preflight, "paper", tip=self.trs("印前检查", "Preflight")
            )
        )
        layout.addWidget(stage)
        self.canvas = Canvas()
        self.canvas.dark = self.dark
        self.canvas.smart_snap = self.smart_snap
        self.canvas.selection.connect(self.select)
        self.canvas.moved.connect(self.move_items)
        self.canvas.transformed.connect(self.transform_item)
        self.canvas.ruler_changed.connect(self.change_ruler)
        self.canvas.dropped.connect(self.import_paths)
        self.canvas.edit_requested.connect(self.edit_canvas_content)
        self.canvas.zoomed.connect(self.zoom_changed)
        self.canvas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self.canvas_menu)
        self.canvas_host = QWidget()
        canvas_layout = column(self.canvas_host, spacing=0)
        canvas_layout.addWidget(self.canvas)
        self.hero = widget("hero")
        self.hero.setParent(self.canvas.viewport())
        hero_layout = column(self.hero, (24, 21, 24, 21), 11)
        title = label(self.trs("从一张纸开始", "Start with a sheet"), "heroTitle")
        hero_layout.addWidget(title)
        body = label(
            self.trs(
                "拖入图片、文档或 PDF，即可开始排版。",
                "Drop images, documents, or PDFs to start laying out.",
            ),
            "heroBody",
        )
        body.setWordWrap(True)
        hero_layout.addWidget(body)
        hero_buttons = row()
        hero_buttons.addWidget(
            self.button(
                self.trs("导入素材", "Import files"),
                self.import_dialog,
                "plus",
                primary=True,
            )
        )
        hero_buttons.addWidget(
            self.button(self.trs("查看示例", "Open example"), self.open_example)
        )
        hero_buttons.addStretch()
        hero_layout.addLayout(hero_buttons)
        self.canvas.viewport().installEventFilter(self)
        layout.addWidget(self.canvas_host, 1)

        stage_footer = widget("stagebar")
        controls = row(stage_footer, (13, 7, 13, 7), 7)
        controls.addWidget(
            self.button(
                "",
                lambda: self.go(self.index - 1),
                "left",
                tip=self.trs("上一页", "Previous page"),
            )
        )
        self.page_counter = self.button("", self.jump_page)
        controls.addWidget(self.page_counter)
        controls.addWidget(
            self.button(
                "",
                lambda: self.go(self.index + 1),
                "right",
                tip=self.trs("下一页", "Next page"),
            )
        )
        self.side_note = label("", "quiet")
        controls.addWidget(self.side_note)
        controls.addStretch()
        self.zoom_label = label("", "quiet")
        controls.addWidget(self.button("−", lambda: self.manual_zoom(1 / 1.2)))
        controls.addWidget(self.zoom_label)
        controls.addWidget(self.button("+", lambda: self.manual_zoom(1.2)))
        controls.addWidget(
            self.button(
                self.trs("适合页面", "Fit page"), lambda: self.canvas.fit_paper()
            )
        )
        layout.addWidget(stage_footer)
        self.splitter.addWidget(area)

    def build_inspector(self):
        self.inspector = widget("inspector")
        self.inspector.setMinimumWidth(227)
        self.inspector.setMaximumWidth(480)
        layout = column(self.inspector, (14, 15, 14, 12), 9)
        layout.addWidget(label(self.trs("属性与设置", "INSPECTOR"), "section"))
        self.inspector_tabs = QTabWidget()
        layout.addWidget(self.inspector_tabs, 1)
        self.page_tab, self.paper_layout = self.scrolled()
        self.element_tab, self.element_layout = self.scrolled()
        self.tool_tab, self.tool_layout = self.scrolled()
        self.inspector_tabs.addTab(self.page_tab, self.trs("纸张", "Paper"))
        self.inspector_tabs.addTab(self.element_tab, self.trs("元素", "Element"))
        self.inspector_tabs.addTab(self.tool_tab, self.trs("工具", "Tool"))
        self.splitter.addWidget(self.inspector)

    def scrolled(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("inspectContent")
        scroll.setWidget(content)
        return scroll, column(content, (1, 12, 4, 4), 10)

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
            if item.layout():
                self.clear_layout(item.layout())
                item.layout().deleteLater()

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent

        if (
            hasattr(self, "canvas")
            and watched is self.canvas.viewport()
            and event.type() == QEvent.Type.Resize
        ):
            self.position_hero()
        return super().eventFilter(watched, event)

    def position_hero(self):
        if hasattr(self, "hero"):
            viewport = self.canvas.viewport()
            self.hero.resize(
                min(344, max(240, viewport.width() - 28)), self.hero.sizeHint().height()
            )
            self.hero.move(
                (viewport.width() - self.hero.width()) // 2,
                (viewport.height() - self.hero.height()) // 2,
            )
            self.hero.raise_()

    def message(self, value):
        self.status.setText(str(value))
        self.status.setToolTip(str(value))

    def error(self, error):
        self.message(str(error))
        QMessageBox.warning(
            self, self.trs("操作未完成", "Operation failed"), str(error)
        )

    def popup_text(self, title, value):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(670, 460)
        layout = column(dialog, (15, 15, 15, 15))
        body = QPlainTextEdit(value)
        body.setReadOnly(True)
        layout.addWidget(body, 1)
        layout.addWidget(self.button(self.trs("关闭", "Close"), dialog.accept))
        dialog.exec()

    def run_job(self, operation, callback, title=None, on_error=None, *, priority=-1):
        if title and self.task is not None:
            self.message(self.trs("已有任务运行中", "A task is already running"))
            return None
        job = Job(operation)
        self.jobs.add(job)
        if title:
            self.task = job
            self.progress.setValue(0)
            self.progress.show()
            self.cancel.show()
            self.message(title)
            job.events.progress.connect(self.progress.setValue)

        def finish():
            self.jobs.discard(job)
            if self.task is job:
                self.task = None
                self.progress.hide()
                self.cancel.hide()

        def success(value):
            finish()
            callback(value)

        def failure(error):
            finish()
            if on_error:
                on_error(error)
            elif isinstance(error, Cancelled):
                if title:
                    self.message(self.trs("任务已取消", "Task cancelled"))
            elif title:
                self.error(error)
            else:
                self.message(str(error))

        job.events.done.connect(success, Qt.ConnectionType.QueuedConnection)
        job.events.failed.connect(failure, Qt.ConnectionType.QueuedConnection)
        self.pool.start(job, 0 if title else priority)
        return job

    def cancel_task(self):
        if self.task:
            self.task.cancelled.set()

    def mark(self):
        self.undo_history.append((self.project.data(), self.index))
        if len(self.undo_history) > 32:
            del self.undo_history[0]
        self.redo_history.clear()
        self.dirty = self.recovery_pending = True

    def undo(self):
        if self.undo_history:
            self.redo_history.append((self.project.data(), self.index))
            self.restore(self.undo_history.pop())

    def redo(self):
        if self.redo_history:
            self.undo_history.append((self.project.data(), self.index))
            self.restore(self.redo_history.pop())

    def restore(self, entry):
        data, self.index = entry
        self.project = Project.from_data(data)
        self.tool_properties()
        self.selected = []
        self.dirty = self.recovery_pending = True
        self.refresh(assets=True)

    def refresh(self, assets=False, reset=False):
        self.update_tab_title()
        self.setWindowTitle(
            f"{self.project.title}{' *' if self.dirty else ''} · Print Studio"
        )
        self.doc_title.setText(
            self.path.name
            if self.path
            else self.project.title
            if self.project.title != "Print Studio"
            else self.trs("未命名项目", "Untitled project")
        )
        self.doc_title.setToolTip(str(self.path) if self.path else "")
        if assets or self.assets.count() != len(self.project.assets):
            self.refresh_assets()
        thumbnails = {
            self.pages.item(i).data(Qt.ItemDataRole.UserRole): self.pages.item(i).icon()
            for i in range(self.pages.count())
        }
        self.pages.blockSignals(True)
        self.pages.clear()
        for i, page in enumerate(self.project.pages):
            title = page.name or self.trs(f"页面 {i + 1}", f"Page {i + 1}")
            item = QListWidgetItem(
                f"{i + 1:02d}   {title}" if page.name and str(i + 1) != title else title
            )
            key = id(page)
            item.setData(Qt.ItemDataRole.UserRole, key)
            if key in thumbnails:
                item.setIcon(thumbnails[key])
            item.setToolTip(
                f"{page.width:g} × {page.height:g} mm · {len(page.elements)}"
            )
            self.pages.addItem(item)
        self.pages.setCurrentRow(self.index)
        self.pages.blockSignals(False)
        self.refresh_page(reset)

    def refresh_page(self, reset=False):
        self.layer_input = None
        if self.layer_job:
            self.layer_job.cancelled.set()
        page = self.page
        self.canvas.load_page(page, self.snap, self.selected, reset)
        self.canvas.used = page.used
        self.page_counter.setText(f"{self.index + 1} / {len(self.project.pages)}")
        side = {
            "front": self.trs("正面", "Front"),
            "back": self.trs("反面", "Back"),
        }.get(page.side, "")
        self.side_note.setText(side or page.name)
        self.sheet_status.setText(
            f"{page.width:g} × {page.height:g} mm    ·    {page.dpi} DPI"
        )
        visible = (
            not page.elements
            and not page.guides
            and not self.project.assets
            and self.mode == "edit"
        )
        self.hero.setVisible(visible)
        if visible:
            self.position_hero()
        self.paper_properties()
        self.queue_preview()

    def queue_preview(self):
        if self.preview_job:
            self.preview_job.cancelled.set()
        self.preview_serial += 1
        serial = self.preview_serial
        current = self.index
        preview_mode = self.view_mode
        resolution = min(
            210, max(70, round(self.canvas.transform().m11() * 25.4 * 1.55))
        )
        page = self.page
        resolution = min(
            resolution, max(10, int(25.4 * 2600 / max(page.width, page.height)))
        )
        partner = current + 1 if current % 2 == 0 else current - 1
        selection = [page] + (
            [self.project.pages[partner]]
            if preview_mode in {"overlay", "spread"}
            and 0 <= partner < len(self.project.pages)
            else []
        )
        selection = [self.project.effective_page(item) for item in selection]
        total = len(self.project.pages)
        referenced = {
            item.asset for p in selection for item in p.elements if item.asset
        }
        referenced.update(p.background_asset for p in selection if p.background_asset)
        miniature = copy.deepcopy(
            Project(
                selection,
                [asset for asset in self.project.assets if asset.id in referenced],
                self.project.title,
                self.project.settings,
            )
        )
        adjust = miniature.settings.get(
            "calibration_enabled"
        ) and miniature.settings.get("calibration")
        settings = miniature.settings
        if adjust:
            if not miniature.pages[0].side and current % 2:
                miniature.pages[0].side = "back"
            if len(miniature.pages) == 2 and not miniature.pages[1].side:
                miniature.pages[1].side = "back" if partner % 2 else "front"
            miniature = printing.Calibration(**adjust).apply(
                miniature, settings.get("calibration_stock")
            )

        def work(check, progress):
            from io import BytesIO

            from PIL import Image, ImageOps

            base_page = miniature.pages[0]
            key = preview_key(miniature, base_page, current, total, resolution)
            try:
                png = self.preview_cache.get(key)
            except OSError:
                png = None
            if png is None:
                png = preview(miniature, 0, resolution, current, total, check=check)
                check()
                try:
                    self.preview_cache.put(key, png)
                except OSError:
                    pass
            check()
            if preview_mode == "normal" or (
                preview_mode in {"overlay", "spread"} and len(selection) == 1
            ):
                return png
            first = Image.open(BytesIO(png)).convert("RGB")
            if preview_mode == "gray":
                first = ImageOps.grayscale(first)
            elif preview_mode == "proof":
                from .color import soft_proof

                first = soft_proof(
                    first,
                    settings["icc"],
                    settings.get("icc_intent", 1),
                    settings.get("icc_bpc", False),
                    settings.get("icc_gamut", False),
                )
            elif preview_mode == "trimmed":
                from .model import convert

                trim = page.boxes.get("trim") or (
                    (page.bleed,) * 4 if page.bleed else (0, 0, 0, 0)
                )
                l, t, r, b = [
                    round(convert(value, "mm", "px", resolution)) for value in trim
                ]
                first = first.crop((l, t, first.width - r, first.height - b))
            elif preview_mode == "before":
                before = copy.deepcopy(miniature)
                for item in before.pages[0].elements:
                    if item.kind == "asset":
                        item.effects.clear()
                original = Image.open(
                    BytesIO(preview(before, 0, resolution, current, total, check=check))
                ).convert("RGB")
                pair = Image.new("RGB", (first.width * 2 + 16, first.height), "#d8e0ed")
                pair.paste(original, (0, 0))
                pair.paste(first, (first.width + 16, 0))
                first = pair
            else:
                second = Image.open(
                    BytesIO(
                        preview(miniature, 1, resolution, partner, total, check=check)
                    )
                ).convert("RGB")
                if preview_mode == "overlay":
                    axis = settings.get("duplex_axis", "auto")
                    if axis == "auto":
                        axis = self.duplex_hint(miniature)
                    flip_x = (
                        miniature.pages[0].height >= miniature.pages[0].width
                    ) == (axis == "long")
                    second = (
                        ImageOps.mirror(second) if flip_x else ImageOps.flip(second)
                    )
                    first = Image.blend(first, second.resize(first.size), 0.36)
                else:
                    left, right = (
                        (first, second) if current % 2 == 0 else (second, first)
                    )
                    pair = Image.new(
                        "RGB",
                        (left.width + right.width + 16, max(left.height, right.height)),
                        "#d8e0ed",
                    )
                    pair.paste(left, (0, 0))
                    pair.paste(right, (left.width + 16, 0))
                    first = pair
            out = BytesIO()
            first.save(out, "PNG")
            return out.getvalue()

        def display(data):
            if serial != self.preview_serial:
                return
            if (
                preview_mode == "spread"
                and len(selection) == 2
                and self.canvas.paper.width() == page.width
            ):
                self.canvas.load_page(
                    Page(
                        page.width + selection[1].width + 4,
                        max(page.height, selection[1].height),
                        (0, 0, 0, 0),
                    ),
                    0,
                    reset=True,
                )
            if (
                preview_mode in {"before", "trimmed"}
                and self.canvas.paper.width() == page.width
            ):
                if preview_mode == "before":
                    width, height = page.width * 2 + 4, page.height
                else:
                    l, t, r, b = page.boxes.get("trim") or (page.bleed,) * 4
                    width, height = page.width - l - r, page.height - t - b
                if width != page.width or height != page.height:
                    self.canvas.load_page(
                        Page(width, height, (0, 0, 0, 0)), 0, reset=True
                    )
            self.canvas.set_preview(data)
            if preview_mode == "normal" and not adjust and not self.canvas.underlay:
                self.layer_input = (
                    serial,
                    miniature,
                    resolution,
                    current,
                    total,
                    tuple(item.id for item in page.elements),
                    len(page.elements),
                )
                self.schedule_layers()
            thumbnail = QPixmap()
            thumbnail.loadFromData(data, "PNG")
            item = self.pages.item(current)
            if item and preview_mode == "normal":
                item.setIcon(
                    QIcon(
                        thumbnail.scaled(
                            32,
                            40,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    )
                )

        self.preview_job = self.run_job(
            work,
            display,
            on_error=lambda error: (
                self.message(str(error)) if serial == self.preview_serial else None
            ),
        )

    def schedule_layers(self):
        if self.layer_input is None:
            return
        serial, miniature, dpi, index, total, editable, count = self.layer_input
        moving = tuple(self.selected) if count > 24 else ()
        if count > 24 and not moving:
            self.canvas.underlay = None
            self.canvas.proxies.clear()
            if self.layer_job:
                self.layer_job.cancelled.set()
            return
        if self.layer_job:
            self.layer_job.cancelled.set()
        from .render import preview_layers

        def done(data):
            if serial == self.preview_serial and (
                count <= 24 or moving == tuple(self.selected)
            ):
                self.canvas.set_layers(data)

        self.layer_job = self.run_job(
            lambda check, progress: preview_layers(
                miniature, 0, dpi, index, total, check, moving=moving, editable=editable
            ),
            done,
            on_error=lambda _: None,
            priority=-2,
        )

    def change_ruler(self, axis, value, original):
        if self.page.rulers_locked:
            return
        limit = self.page.width if axis == "x" else self.page.height
        changed = [item for item in self.page.rulers if item != (axis, original)]
        if 0 <= value <= limit:
            item = (axis, round(value, 3))
            if item not in changed:
                changed.append(item)
        if changed != self.page.rulers:
            self.mark()
            self.page.rulers = changed
            self.refresh()

    def set_view(self, name):
        self.view_mode = name
        self.refresh_page(reset=True)

    def go(self, number):
        if 0 <= number < len(self.project.pages) and number != self.index:
            self.index = number
            self.selected = []
            self.pages.setCurrentRow(number)
            self.refresh_page()

    def jump_page(self):
        value, ok = QInputDialog.getInt(
            self,
            self.trs("跳转页面", "Go to page"),
            self.trs("页码", "Page"),
            self.index + 1,
            1,
            len(self.project.pages),
        )
        if ok:
            self.go(value - 1)

    def zoom_changed(self, scale):
        self.zoom_label.setText(f"{scale * 25.4 / 96:.0%}")
        if hasattr(self, "zoom_preview_timer"):
            self.zoom_preview_timer.start(280)
        else:
            self.zoom_preview_timer = QTimer(self)
            self.zoom_preview_timer.setSingleShot(True)
            self.zoom_preview_timer.timeout.connect(self.queue_preview)

    def manual_zoom(self, factor):
        current = self.canvas.transform().m11()
        if 0.05 < current * factor < 40:
            self.canvas.scale(factor, factor)
            self.zoom_changed(self.canvas.transform().m11())

    def actual_size(self):
        scale = self.screen().physicalDotsPerInch() / 25.4
        self.canvas.resetTransform()
        self.canvas.scale(scale, scale)
        self.canvas.centerOn(self.canvas.paper.center())
        self.zoom_changed(scale)

    def toggle_sidebars(self):
        self.show_sidebars = not self.show_sidebars
        self.side.setVisible(self.show_sidebars)
        self.inspector.setVisible(self.show_sidebars)

    def add_page(self):
        self.mark()
        self.project.pages.insert(
            self.index + 1, replace(self.page, elements=[], guides=[], name="", side="")
        )
        self.index += 1
        self.selected = []
        self.refresh()

    def copy_page(self):
        self.mark()
        copied = copy.deepcopy(self.page)
        for element in copied.elements:
            element.id = uid()
        self.project.pages.insert(self.index + 1, copied)
        self.index += 1
        self.selected = []
        self.refresh()

    def delete_page(self):
        self.mark()
        self.project.pages.pop(self.index)
        if not self.project.pages:
            self.project.pages.append(Page())
        self.index = min(self.index, len(self.project.pages) - 1)
        self.selected = []
        self.refresh()

    def page_order(self, *args):
        listing = {id(page): page for page in self.project.pages}
        reordered = [
            listing[self.pages.item(i).data(Qt.ItemDataRole.UserRole)]
            for i in range(self.pages.count())
        ]
        if [id(page) for page in reordered] != [
            id(page) for page in self.project.pages
        ]:
            current = self.page
            self.mark()
            self.project.pages = reordered
            self.index = next(i for i, page in enumerate(reordered) if page is current)
            QTimer.singleShot(0, self.refresh)

    def on_mode(self, item, previous):
        if item is None:
            return
        self.mode = item.data(Qt.ItemDataRole.UserRole)
        self.stage_title.setText(item.text())
        self.tool_properties()
        self.hero.setVisible(
            not self.page.elements
            and not self.page.guides
            and not self.project.assets
            and self.mode == "edit"
        )
        if self.mode != "edit":
            self.inspector_tabs.setCurrentWidget(self.tool_tab)
        elif not self.selected:
            self.inspector_tabs.setCurrentWidget(self.page_tab)

    def paper_properties(self):
        self.clear_layout(self.paper_layout)
        layout = self.paper_layout
        layout.addWidget(label(self.trs("当前页面", "CURRENT SHEET"), "section"))
        form = self.form(layout)
        page = self.page
        options = [
            (name, f"{name}  ·  {w:g} × {h:g} mm") for name, (w, h) in PAPERS.items()
        ]
        options.insert(0, ("custom", self.trs("自定义", "Custom")))
        standard = next(
            (
                key
                for key, (w, h) in PAPERS.items()
                if {round(w, 3), round(h, 3)}
                == {round(page.width, 3), round(page.height, 3)}
            ),
            "custom",
        )
        self.paper_controls = {}
        paper = self.combo(options, standard)
        form.addRow(self.trs("纸张规格", "Paper stock"), paper)
        orientation = self.combo(
            [
                ("portrait", self.trs("纵向", "Portrait")),
                ("landscape", self.trs("横向", "Landscape")),
                ("auto", self.trs("根据首个素材", "From first source")),
            ],
            "landscape" if page.width > page.height else "portrait",
        )
        form.addRow(self.trs("方向", "Orientation"), orientation)
        unit = self.combo(
            [(item, item) for item in ("mm", "cm", "in", "pt", "px")], self.units
        )
        unit.currentIndexChanged.connect(
            lambda _: self.update_units(unit.currentData())
        )
        form.addRow(self.trs("尺寸单位", "Units"), unit)
        dpi = self.number(page.dpi, 36, 2400, 0, "DPI")
        for key, value, zh, en in (
            ("width", page.width, "宽度", "Width"),
            ("height", page.height, "高度", "Height"),
            ("left", page.margins[0], "左边距", "Left margin"),
            ("top", page.margins[1], "上边距", "Top margin"),
            ("right", page.margins[2], "右边距", "Right margin"),
            ("bottom", page.margins[3], "下边距", "Bottom margin"),
            ("bleed", page.bleed, "出血", "Bleed"),
        ):
            spin = self.number(
                convert(value, "mm", self.units, page.dpi), 0, 1000000, 3, self.units
            )
            form.addRow(self.trs(zh, en), spin)
            self.paper_controls[key] = spin
        form.addRow(self.trs("输出分辨率", "Output resolution"), dpi)

        def display_dpi(value):
            for control in self.paper_controls.values():
                if isinstance(control, MeasureSpin):
                    control.dpi = value

        dpi.valueChanged.connect(display_dpi)
        background = QLineEdit(page.background)
        background.setPlaceholderText(self.trs("留空为透明", "Blank = transparent"))
        form.addRow(self.trs("背景颜色", "Background"), background)
        self.paper_controls.update(dpi=dpi, background=background)

        def preset(use_stock=False):
            if use_stock and paper.currentData() != "custom":
                w, h = PAPERS[paper.currentData()]
            else:
                w = self.paper_controls["width"].value()
                h = self.paper_controls["height"].value()
            orient = orientation.currentData()
            wide = orient == "landscape" or (
                orient == "auto"
                and self.project.assets
                and self.project.assets[0].width > self.project.assets[0].height
            )
            w, h = sorted((w, h), reverse=wide)
            if use_stock and paper.currentData() != "custom":
                w = convert(w, "mm", self.units, page.dpi)
                h = convert(h, "mm", self.units, page.dpi)
            self.paper_controls["width"].setValue(w)
            self.paper_controls["height"].setValue(h)

        paper.currentIndexChanged.connect(lambda _: preset(True))
        orientation.currentIndexChanged.connect(lambda _: preset())
        snap = QCheckBox(self.trs("吸附到 5 mm 网格", "Snap to 5 mm grid"))
        snap.setChecked(bool(self.snap))
        snap.toggled.connect(self.toggle_snap)
        intelligent = QCheckBox(
            self.trs("智能边缘与中心吸附", "Snap to edges and centers")
        )
        intelligent.setChecked(self.smart_snap)
        intelligent.toggled.connect(self.toggle_smart_snap)
        layout.addWidget(intelligent)
        layout.addWidget(
            self.button(
                self.trs("印刷区域与纸张…", "Print regions & stock…"), self.page_extras
            )
        )
        safe = QCheckBox(self.trs("显示安全边距", "Show safety margins"))
        safe.setChecked(self.canvas.show_margins)
        safe.toggled.connect(self.toggle_margins)
        layout.addWidget(snap)
        layout.addWidget(safe)
        layout.addWidget(
            self.button(
                self.trs("应用到当前页面", "Apply to current page"),
                self.apply_paper,
                primary=True,
            )
        )
        layout.addWidget(
            self.button(
                self.trs("应用到全部页面", "Apply to all pages"),
                lambda: self.apply_paper(True),
            )
        )
        layout.addStretch()

    def update_units(self, value):
        old = self.units
        self.units = value
        dpi = self.paper_controls["dpi"].value()
        for control in self.paper_controls.values():
            if isinstance(control, MeasureSpin):
                length = convert(control.value(), old, value, dpi)
                control.unit = value
                control.dpi = dpi
                control.setSuffix(f" {value}")
                control.setDecimals(5 if value in {"in", "cm"} else 3)
                control.setValue(length)

    def toggle_snap(self, enabled):
        self.snap = 5 if enabled else 0
        for item in self.canvas.handles.values():
            item.snap = self.snap

    def toggle_smart_snap(self, value):
        self.smart_snap = self.canvas.smart_snap = value
        self.preferences.setValue("workspace/smart_snap", value)

    def toggle_margins(self, enabled):
        self.canvas.show_margins = enabled
        self.canvas.viewport().update()

    def read_paper(self):
        values = self.paper_controls
        dpi = values["dpi"].value()
        background = values["background"].text().strip()
        if background and not QColor(background).isValid():
            raise ValueError(
                self.trs(
                    "背景颜色无效，请输入 #RRGGBB",
                    "Use a valid background color such as #RRGGBB",
                )
            )
        if background:
            background = QColor(background).name()
        width, height, left, top, right, bottom, bleed = [
            convert(values[key].value(), self.units, "mm", dpi)
            for key in ("width", "height", "left", "top", "right", "bottom", "bleed")
        ]
        result = replace(
            self.page,
            width=width,
            height=height,
            margins=(left, top, right, bottom),
            background=background,
            dpi=dpi,
            bleed=bleed,
        )
        if not 5 <= min(width, height) <= max(width, height) <= 5000:
            raise ValueError(
                self.trs(
                    "纸张边长应在 5–5000 mm",
                    "Paper dimensions must be between 5 and 5000 mm",
                )
            )
        _ = result.area
        from .geometry import validate_box

        for box in result.boxes.values():
            validate_box(result.width, result.height, box)
        if result.bleed and "trim" not in result.boxes:
            validate_box(result.width, result.height, (result.bleed,) * 4)
        return result

    def apply_paper(self, all_pages=False):
        try:
            paper = self.read_paper()
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        self.project.pages = [
            replace(
                paper,
                elements=page.elements,
                guides=page.guides,
                name=page.name,
                side=page.side,
                rulers=page.rulers,
                used=page.used,
                signature=page.signature,
            )
            if all_pages or i == self.index
            else page
            for i, page in enumerate(self.project.pages)
        ]
        self.refresh(reset=True)

    def field(self, param, value):
        if param.choices:
            return self.combo(
                [
                    (
                        choice,
                        CHOICES_ZH.get(choice, choice)
                        if not self.english
                        else choice.title(),
                    )
                    for choice in param.choices
                ],
                value,
            )
        if isinstance(param.default, bool):
            field = QCheckBox()
            field.setChecked(value)
            return field
        if isinstance(param.default, (int, float)):
            return self.number(
                value,
                param.low,
                param.high,
                param.decimals if isinstance(param.default, float) else 0,
            )
        return QLineEdit(str(value))

    def tool_properties(self):
        self.clear_layout(self.tool_layout)
        self.param_controls = {}
        layout = self.tool_layout
        if self.mode == "edit":
            layout.addWidget(
                label(
                    self.trs(
                        "从左侧选择一个排版工具。",
                        "Choose a layout tool from the sidebar.",
                    )
                )
            )
            layout.addStretch()
            return
        tool = TOOLS[self.mode]
        layout.addWidget(label(self.trs(tool.zh, tool.en), "title"))
        detail = label(self.trs(tool.description_zh, tool.description_en), "quiet")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        form = self.form(layout)
        self.source_range = QLineEdit("all")
        self.source_range.setToolTip("all · odd · even · reverse · 1-5,8,3x2,blank")
        if tool.requires_sources:
            form.addRow(self.trs("素材序列", "Source sequence"), self.source_range)
        saved = self.project.settings.get("tool_options", {}).get(self.mode, {})
        for param in tool.params:
            control = self.field(param, saved.get(param.key, param.default))
            form.addRow(self.trs(param.zh, param.en), control)
            self.param_controls[param.key] = control

        advanced = QCheckBox(self.trs("高级参数", "Advanced parameters"))
        advanced.setChecked(False)

        def filter_fields(query):
            for index, param in enumerate(tool.params):
                field = self.param_controls[param.key]
                title = form.labelForField(field)
                shown = (
                    query.casefold() in title.text().casefold()
                    if query
                    else advanced.isChecked() or index < 9
                )
                field.setVisible(shown)
                title.setVisible(shown)

        search = QLineEdit()
        search.setPlaceholderText(self.trs("搜索参数", "Search parameters"))
        search.textChanged.connect(filter_fields)
        layout.insertWidget(2, search)
        if len(tool.params) > 9:
            layout.insertWidget(3, advanced)
            advanced.toggled.connect(lambda _: filter_fields(search.text()))
        filter_fields("")
        add = QCheckBox(self.trs("追加到现有页面", "Append to current project"))
        layout.addWidget(add)
        generate = self.button(
            self.trs("生成排版", "Generate layout"),
            lambda: self.generate_layout(add.isChecked()),
            "grid",
            primary=True,
        )

        def update_generate():
            replaced = any(page.elements for page in self.project.pages)
            wording = (
                ("生成并追加", "Generate and append")
                if add.isChecked()
                else ("生成并替换现有页面", "Generate and replace pages")
                if replaced
                else ("生成排版", "Generate layout")
            )
            generate.setText(self.trs(*wording))

        add.toggled.connect(update_generate)
        add.setChecked(any(page.elements for page in self.project.pages))
        update_generate()
        layout.addWidget(generate)
        layout.addWidget(
            self.button(self.trs("恢复默认参数", "Restore defaults"), self.reset_tool)
        )
        layout.addStretch()

    def reset_tool(self):
        self.mark()
        self.project.settings.setdefault("tool_options", {}).pop(self.mode, None)
        self.tool_properties()

    def tool_options(self):
        result = {}
        for name, control in self.param_controls.items():
            if isinstance(control, QComboBox):
                value = control.currentData()
            elif isinstance(control, QCheckBox):
                value = control.isChecked()
            elif isinstance(control, QLineEdit):
                value = control.text()
            else:
                value = control.value()
            result[name] = value
        return result

    def generate_layout(self, append=False):
        mode = self.mode
        options = self.tool_options()
        tool = TOOLS[mode]
        try:
            paper = self.read_paper()
            project = copy.deepcopy(self.project)
            picked = {
                item.data(Qt.ItemDataRole.UserRole)
                for item in self.assets.selectedItems()
            }
            inventory = [
                asset for asset in project.assets if not picked or asset.id in picked
            ]
            if not tool.requires_sources:
                chosen = []
            else:
                chosen = [
                    inventory[i] if i is not None else None
                    for i in sequence(self.source_range.text(), len(inventory))
                ]
        except ValueError as error:
            self.error(error)
            return
        stamp = self.project.data()
        current_page = self.index

        def work(check, progress):
            pages = tool.generate(chosen, paper, options, project, current_page)
            if not pages:
                raise ValueError(
                    self.trs("排版没有产生页面", "Layout produced no pages")
                )
            return pages

        def applied(pages):
            if stamp != self.project.data():
                self.message(
                    self.trs(
                        "项目在任务期间有修改，请重新生成",
                        "Project changed during the task. Generate again.",
                    )
                )
                return
            self.mark()
            self.selected = []
            self.index = len(self.project.pages) if append else 0
            self.project.pages = self.project.pages + pages if append else pages
            settings = self.project.settings
            settings.setdefault("tool_options", {})[mode] = options
            if mode in {"booklet", "folds"}:
                settings["duplex_axis"] = (
                    options["flip"]
                    if options["flip"] != "auto"
                    else (
                        "long"
                        if (
                            (paper.width >= paper.height)
                            if options["binding"] == "top"
                            else (paper.height >= paper.width)
                        )
                        else "short"
                    )
                )
            self.view_mode = "normal"
            self.workspace_tabs.setCurrentIndex(1)
            self.refresh(reset=True)
            self.message(
                self.trs(f"已生成 {len(pages)} 页", f"Generated {len(pages)} sheets")
            )

            if mode == "pack":
                filled = sum(
                    w * h
                    for sheet in pages
                    for _, _, w, h in map(rotated_box, sheet.elements)
                )
                printable = sum(w * h for _, _, w, h in (sheet.area for sheet in pages))
                self.message(
                    self.trs(
                        f"已生成 {len(pages)} 页 · 可用区域占用 {filled / printable:.1%}",
                        f"{len(pages)} sheets · printable area used {filled / printable:.1%}",
                    )
                )

        self.run_job(work, applied, self.trs("正在生成排版…", "Generating layout…"))

    def refresh_assets(self):
        selected = {
            item.data(Qt.ItemDataRole.UserRole) for item in self.assets.selectedItems()
        }
        icons = {
            self.assets.item(i).data(Qt.ItemDataRole.UserRole): self.assets.item(
                i
            ).icon()
            for i in range(self.assets.count())
        }
        self.assets.blockSignals(True)
        self.assets.clear()
        for asset in self.project.assets:
            item = QListWidgetItem(
                icons.get(
                    asset.id, self.glyph("image" if asset.kind == "image" else "paper")
                ),
                asset.label,
            )
            item.setData(Qt.ItemDataRole.UserRole, asset.id)
            item.setToolTip(
                f"{asset.label}\n{asset.width:g} × {asset.height:g} mm\n"
                f"{' × '.join(map(str, asset.pixels)) if asset.pixels else asset.kind.upper()}"
                f" {asset.color}\n{asset.captured}"
            )
            self.assets.addItem(item)
            item.setSelected(asset.id in selected)
        self.assets.blockSignals(False)
        self.filter_assets(self.asset_filter.text())

    def filter_assets(self, value):
        import shlex

        try:
            tokens = shlex.split(value.casefold())
        except ValueError:
            tokens = value.casefold().split()
        records = {asset.id: asset for asset in self.project.assets}
        for i in range(self.assets.count()):
            item = self.assets.item(i)
            source = records[item.data(Qt.ItemDataRole.UserRole)]
            hidden = not self.source_matches(source, tokens)
            item.setHidden(hidden)
            if hidden:
                item.setSelected(False)

    @staticmethod
    def source_matches(source, tokens):
        path = Path(source.original or source.path)
        source_type = path.suffix.casefold().lstrip(".")
        for token in tokens:
            key, separator, value = token.partition(":")
            if not separator:
                passed = token in source.label.casefold()
            elif key == "type":
                passed = value in {source.kind, source_type}
            elif key == "tag":
                passed = any(value in tag.casefold() for tag in source.tags)
            elif key == "group":
                passed = value in source.group.casefold()
            elif key == "favorite":
                passed = source.favorite == (value in {"yes", "true", "1"})
            elif key == "after":
                passed = (
                    bool(source.captured) and source.captured.replace(":", "-") >= value
                )
            elif key in {"px", "mb"}:
                try:
                    amount = (
                        max(source.pixels or (0, 0))
                        if key == "px"
                        else path.stat().st_size / 1024**2
                    )
                    passed = amount >= float(value)
                except (OSError, ValueError):
                    passed = False
            else:
                passed = token in source.label.casefold()
            if not passed:
                return False
        return True

    def asset_order(self, *args):
        listing = {asset.id: asset for asset in self.project.assets}
        ids = [
            self.assets.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.assets.count())
        ]
        if ids != [asset.id for asset in self.project.assets]:
            self.mark()
            self.project.assets = [listing[key] for key in ids]
            self.setWindowTitle(f"{self.project.title} * · Print Studio")

    def asset_menu(self, point):
        menu = QMenu(self)
        for zh, en, op in (
            ("插入到当前页面", "Place on current sheet", self.add_selected_assets),
            ("素材缩略图", "Source thumbnails", self.source_thumbnails),
            ("反选", "Invert selection", self.invert_assets),
            ("复制素材页", "Duplicate source pages", lambda: self.edit_assets("copy")),
            (
                "旋转素材页 90°",
                "Rotate source pages 90°",
                lambda: self.edit_assets("rotate"),
            ),
            ("删除素材页", "Remove source pages", lambda: self.edit_assets("delete")),
            ("替换 / 重新定位", "Replace / locate source", self.relocate_asset),
            (
                "按名称排序",
                "Sort by name",
                lambda: self.sort_assets(lambda asset: natural(asset.label)),
            ),
            (
                "按拍摄时间排序",
                "Sort by capture time",
                lambda: self.sort_assets(lambda asset: asset.captured),
            ),
            (
                "按修改时间排序",
                "Sort by modification time",
                lambda: self.sort_assets(
                    lambda asset: (
                        Path(asset.path).stat().st_mtime
                        if Path(asset.path).is_file()
                        else 0
                    )
                ),
            ),
            (
                "按创建时间排序",
                "Sort by creation time",
                lambda: self.sort_assets(lambda asset: self.creation_time(asset.path)),
            ),
        ):
            menu.addAction(self.trs(zh, en), op)
        menu.addSeparator()
        menu.addAction(
            self.trs("分组、标签与收藏", "Group, tags & favorite"), self.asset_metadata
        )
        menu.addAction(
            self.trs("检测重复素材", "Find identical sources"), self.source_duplicates
        )
        menu.addAction(
            self.trs("定位原始文件夹", "Reveal source folder"), self.reveal_asset
        )
        menu.exec(self.assets.viewport().mapToGlobal(point))

    @staticmethod
    def creation_time(path):
        try:
            stat = Path(path).stat()
        except OSError:
            return 0
        return getattr(
            stat, "st_birthtime", stat.st_ctime if os.name == "nt" else stat.st_mtime
        )

    def asset_ids(self):
        return {
            item.data(Qt.ItemDataRole.UserRole) for item in self.assets.selectedItems()
        }

    def invert_assets(self):
        for i in range(self.assets.count()):
            item = self.assets.item(i)
            item.setSelected(not item.isHidden() and not item.isSelected())

    def sort_assets(self, key):
        self.mark()
        self.project.assets.sort(key=key)
        self.refresh(assets=True)

    def edit_assets(self, operation):
        ids = self.asset_ids()
        if not ids:
            return
        if (
            operation == "delete"
            and any(
                element.asset in ids
                for page in self.project.pages
                for element in page.elements
            )
            and not self.confirm(
                self.trs(
                    "移除素材及其在所有页面中的元素？",
                    "Remove sources and their placed elements on every page?",
                )
            )
        ):
            return
        self.mark()
        if operation == "delete":
            self.project.assets = [
                asset for asset in self.project.assets if asset.id not in ids
            ]
            for page in self.project.pages:
                page.elements = [
                    element for element in page.elements if element.asset not in ids
                ]
        elif operation == "rotate":
            for asset in self.project.assets:
                if asset.id in ids:
                    asset.rotation = (asset.rotation + 90) % 360
        else:
            self.project.assets.extend(
                [
                    replace(asset, id=uid())
                    for asset in self.project.assets
                    if asset.id in ids
                ]
            )
        self.refresh(assets=True)

    def relocate_asset(self):
        ids = self.asset_ids()
        if len(ids) != 1:
            self.message(self.trs("请先选择一个素材页", "Select one source page"))
            return
        key = next(iter(ids))
        path, _ = QFileDialog.getOpenFileName(
            self, self.trs("定位替换素材", "Locate replacement source")
        )
        if not path:
            return
        previous = next(asset for asset in self.project.assets if asset.id == key)

        def apply(replacements):
            if previous not in self.project.assets:
                return
            self.mark()
            index = self.project.assets.index(previous)
            self.project.assets[index] = replace(
                replacements[min(previous.page, len(replacements) - 1)], id=key
            )
            self.refresh(assets=True)

        self.run_job(
            lambda check, progress: inspect(path, self.cache, check=check),
            apply,
            self.trs("正在读取素材…", "Reading source…"),
        )

    def source_thumbnails(self):
        ids = self.asset_ids()
        assets = copy.deepcopy(
            [asset for asset in self.project.assets if not ids or asset.id in ids]
        )[:80]

        def work(check, progress):
            results = []
            for index, asset in enumerate(assets):
                check()
                page = Page(52, 60, (2, 2, 2, 2), elements=[place(asset, 2, 2, 48, 56)])
                try:
                    data = preview(Project([page], [asset]), 0, 46)
                except (ValueError, RuntimeError, OSError):
                    continue
                results.append((asset.id, data))
                progress((index + 1) * 100 // len(assets))
            return results

        def apply(results):
            items = {
                self.assets.item(i).data(Qt.ItemDataRole.UserRole): self.assets.item(i)
                for i in range(self.assets.count())
            }
            for key, data in results:
                if key in items:
                    pixmap = QPixmap()
                    pixmap.loadFromData(data)
                    items[key].setIcon(QIcon(pixmap))
            self.message(
                self.trs(
                    f"生成 {len(results)} 个缩略图",
                    f"Rendered {len(results)} thumbnails",
                )
            )

        self.run_job(work, apply, self.trs("正在生成缩略图…", "Rendering thumbnails…"))

    def import_dialog(self):
        filters = (
            self.trs("支持的文件", "Supported files")
            + " ("
            + " ".join("*" + ext for ext in sorted(SUPPORTED))
            + ")"
        )
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            self.trs("导入素材", "Import sources"),
            self.setting_directory("workspace/import_directory"),
            filters + ";;" + self.trs("所有文件", "All files") + " (*)",
        )
        if paths:
            self.import_paths(paths)

    def import_editable_dialog(self):
        extensions = " ".join(f"*{ext}" for ext in sorted(EDITABLE_DOCUMENTS))
        source, _ = QFileDialog.getOpenFileName(
            self,
            self.trs("导入可编辑文档", "Import editable document"),
            self.setting_directory("workspace/import_directory"),
            f"{self.trs('可编辑文档', 'Editable documents')} ({extensions})",
        )
        if source:
            self.import_editable_document(source)

    def import_editable_document(self, source):
        source = Path(source)

        def work(check, progress):
            document = read_document(source, check)
            if not document.blocks:
                raise ValueError(
                    self.trs("文档没有可编辑正文", "No editable body content")
                )
            pages = document_pages(document, source.stem, check)
            progress(100)
            return pages, document.omissions

        def apply(result):
            pages, omissions = result
            self.mark()
            self.index = len(self.project.pages)
            self.project.pages.extend(pages)
            self.selected = []
            self.refresh(reset=True)
            self.message(
                self.trs("已新增可编辑文档页", "Added editable document pages")
            )
            if omissions:
                self.popup_text(
                    self.trs("可编辑导入限制", "Editable import limits"),
                    "\n".join(omissions),
                )

        self.run_job(
            work, apply, self.trs("正在读取可编辑文档…", "Reading editable document…")
        )

    def edit_canvas_content(self, element_id):
        element = next(
            (item for item in self.page.elements if item.id == element_id), None
        )
        if element is None or element.locked:
            return
        if element.kind == "rich":
            self.edit_rich(element)
        elif element.kind == "table":
            self.edit_table(element)

    def import_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, self.trs("导入文件夹", "Import folder"),
            self.setting_directory("workspace/import_directory"),
        )
        if path:
            self.import_paths([path])

    def import_clipboard(self):
        image = QApplication.clipboard().image()
        if image.isNull():
            self.message(self.trs("剪贴板中没有图片", "No image on the clipboard"))
            return
        path = self.cache / f"clipboard-{uid()}.png"
        if image.save(str(path)):
            self.import_paths([path])

    def import_paths(self, paths, password=None):
        paths = list(filter(None, paths))
        if len(paths) == 1 and str(paths[0]).lower().endswith(".printstudio"):
            if self.discard_changes():
                self.open_path(paths[0])
            return
        if (len(paths) == 1 and Path(paths[0]).suffix.lower() in EDITABLE_DOCUMENTS
                and self.settings.get("output/document_import") == "editable"):
            self.import_editable_document(paths[0])
            return

        def work(check, progress):
            files, errors, locked = [], [], []
            names = collect(paths)
            for i, path in enumerate(names):
                check()
                try:
                    files.extend(inspect(path, self.cache, password, check=check))
                except PasswordRequired:
                    locked.append(path)
                except Cancelled:
                    raise
                except Exception as error:  # noqa: BLE001 - report per-file adapter failures
                    errors.append(f"{path.name} · {error}")
                progress((i + 1) * 100 // max(len(names), 1))
            return files, errors, locked

        def apply(result):
            files, errors, locked = result
            if files:
                self.mark()
                self.project.assets.extend(files)
                self.refresh(assets=True)
                self.workspace_tabs.setCurrentIndex(0)
            self.message(
                self.trs(
                    f"已导入 {len(files)} 个素材页",
                    f"Imported {len(files)} source pages",
                )
            )
            if errors:
                self.popup_text(
                    self.trs("部分文件未能导入", "Some files could not be imported"),
                    "\n".join(errors),
                )
            if locked:
                value, ok = QInputDialog.getText(
                    self,
                    self.trs("加密 PDF", "Encrypted PDF"),
                    self.trs(
                        f"输入 {locked[0].name} 的密码",
                        f"Password for {locked[0].name}",
                    ),
                    QLineEdit.EchoMode.Password,
                )
                if ok:
                    self.import_paths(locked, value)

        self.run_job(work, apply, self.trs("正在读取素材…", "Reading sources…"))

    def add_asset_item(self, item):
        self.add_selected_assets({item.data(Qt.ItemDataRole.UserRole)})

    def add_selected_assets(self, ids=None):
        ids = ids or self.asset_ids()
        assets = [asset for asset in self.project.assets if asset.id in ids]
        if not assets:
            return
        self.mark()
        x, y, w, h = self.page.area
        fit = self.settings.get("output/image_fit")
        new = [
            place(
                asset,
                x + i * 3,
                y + i * 3,
                min(w, max(8, asset.width)),
                min(h, max(8, asset.height)),
                fit=fit if asset.kind == "image" else "contain",
            )
            for i, asset in enumerate(assets)
        ]
        self.page.elements.extend(new)
        self.selected = [element.id for element in new]
        self.refresh()

    def add_element(self, kind):
        self.mark()
        x, y, w, h = self.page.area
        text = {
            "text": self.trs(
                "双击素材可添加图片，在右侧编辑文本。",
                "Edit this text in the inspector.",
            ),
            "rich": "<p>Print Studio</p>",
            "qr": "Print Studio",
            "barcode": "PS-0001",
            "number": "{page}",
            "date": QDate.currentDate().toString(Qt.DateFormat.ISODate),
        }.get(kind, "")
        element = Element(
            "text" if kind in {"number", "date"} else kind,
            x + min(10, w / 5),
            y + min(10, h / 5),
            min(w * 0.75, 80),
            min(h * 0.6, 26),
            text=text,
            font_size=15,
            stroke="#315fdc" if not text else "",
            fill="#e9efff"
            if kind in {"rect", "roundrect", "ellipse", "polygon", "star"}
            else "",
            table=[["A", "B"], ["", ""]] if kind == "table" else [],
            curve=list(DEFAULT_CURVE) if kind == "path" else [],
        )
        self.page.elements.append(element)
        self.selected = [element.id]
        self.refresh()
        self.inspector_tabs.setCurrentWidget(self.element_tab)

    def select(self, values):
        previous = self.selected
        self.selected = values
        if self.layer_input and len(self.page.elements) > 24 and values != previous:
            self.canvas.underlay = None
            self.canvas.proxies.clear()
            self.schedule_layers()
        self.element_properties()
        if self.selected and self.mode == "edit":
            self.inspector_tabs.setCurrentWidget(self.element_tab)

    def elements(self, groups=True):
        group_ids = {
            item.group
            for item in self.page.elements
            if item.id in self.selected and item.group
        }
        return [
            item
            for item in self.page.elements
            if item.id in self.selected or (groups and item.group in group_ids)
        ]

    def move_items(self, changes):
        movable = {item.id for item in self.page.elements if not item.locked}
        targets = {item_id: (x, y) for item_id, x, y in changes if item_id in movable}
        if not targets:
            return
        self.mark()
        deltas = {}
        for item in self.page.elements:
            if item.id in targets and item.group:
                x, y = targets[item.id]
                deltas[item.group] = (x - item.x, y - item.y)
        for item in self.page.elements:
            if item.id in targets:
                item.x, item.y = targets[item.id]
            elif item.group in deltas and not item.locked:
                dx, dy = deltas[item.group]
                item.x, item.y = item.x + dx, item.y + dy
        self.refresh()

    def transform_item(self, key, values):
        item = next((item for item in self.page.elements if item.id == key), None)
        if (
            item
            and not item.locked
            and any(
                abs(getattr(item, name) - value) > 1e-5
                for name, value in values.items()
            )
        ):
            self.mark()
            for name, value in values.items():
                setattr(item, name, value)
            self.refresh()

    def element_properties(self):
        self.clear_layout(self.element_layout)
        layout = self.element_layout
        chosen = self.elements(False)
        if chosen:
            current = chosen[-1]
            layout.addWidget(label(self.trs("所选元素", "SELECTED ELEMENT"), "section"))
            settings = self.form(layout)
            self.property_controls = {}
            for key, zh, en, low, high in (
                ("x", "横坐标 / mm", "X / mm", -8000, 8000),
                ("y", "纵坐标 / mm", "Y / mm", -8000, 8000),
                ("w", "宽度 / mm", "Width / mm", 0.01, 8000),
                ("h", "高度 / mm", "Height / mm", 0.01, 8000),
                ("rotation", "旋转 / °", "Rotation / °", -360, 360),
                ("opacity", "不透明度", "Opacity", 0, 1),
                ("font_size", "字号 / pt", "Font size / pt", 1, 1000),
                ("line", "线宽 / mm", "Stroke / mm", 0.01, 30),
            ):
                if key == "font_size" and current.kind not in {"text", "rich", "table"}:
                    continue
                if key == "line" and current.kind in {"asset", "text", "qr", "barcode"}:
                    continue
                unit = "mm" if key in {"x", "y", "w", "h", "line"} else ""
                control = self.number(getattr(current, key), low, high, 2, unit)
                settings.addRow(self.trs(zh, en), control)
                self.property_controls[key] = control
            aspect = QCheckBox(
                self.trs("宽度变化时保持比例", "Preserve ratio when changing width")
            )
            self.property_controls["aspect"] = aspect
            settings.addRow(aspect)
            for key, zh, en in (
                ("locked", "锁定移动", "Lock movement"),
                ("hidden", "隐藏", "Hide"),
                ("printable", "打印及导出", "Print and export"),
                ("flip_x", "水平翻转", "Flip horizontally"),
                ("flip_y", "垂直翻转", "Flip vertically"),
            ):
                control = QCheckBox()
                control.setChecked(getattr(current, key))
                settings.addRow(self.trs(zh, en), control)
                self.property_controls[key] = control
            pivot = QLineEdit(",".join(f"{v:g}" for v in current.pivot))
            pivot.setPlaceholderText("0.5,0.5")
            settings.addRow(self.trs("旋转中心（0–1）", "Rotation anchor (0–1)"), pivot)
            self.property_controls["pivot"] = pivot
            if current.kind in {"text", "qr", "barcode", "asset"}:
                text = QPlainTextEdit(current.text)
                text.setMaximumHeight(86)
                settings.addRow(
                    self.trs("数据字段 / 路径", "Data field / path")
                    if current.kind == "asset"
                    else self.trs("内容", "Content"),
                    text,
                )
                self.property_controls["text"] = text
            if current.kind == "path":
                settings.addRow(
                    self.button(
                        self.trs("编辑路径…", "Edit path…"),
                        lambda: self.edit_contour(current),
                    )
                )
            if current.kind == "asset":
                settings.addRow(
                    self.button(
                        self.trs("矢量遮罩…", "Vector mask…"),
                        lambda: self.edit_contour(current, True),
                    )
                )
                if current.clip_curve:
                    settings.addRow(
                        self.button(
                            self.trs("清除矢量遮罩", "Clear vector mask"),
                            lambda: self.clear_curve_mask(current),
                        )
                    )
            if current.kind in {"rich", "table"}:
                callback = self.edit_rich if current.kind == "rich" else self.edit_table
                settings.addRow(
                    self.button(
                        self.trs("编辑内容…", "Edit content…"),
                        lambda: callback(current),
                    )
                )
                for key, name, english, low, high in (
                    ("text_padding", "文字内缩 / mm", "Text inset / mm", 0, 30),
                    ("line_height", "行距倍率", "Line spacing", 0.5, 4),
                ):
                    control = self.number(getattr(current, key), low, high)
                    settings.addRow(self.trs(name, english), control)
                    self.property_controls[key] = control
            if current.kind == "asset":
                settings.addRow(
                    self.button(
                        self.trs("形状遮罩…", "Shape mask…"),
                        lambda: self.choose_mask(current),
                    )
                )
            if current.kind == "asset":
                fit = self.field(
                    next(param for param in TOOLS["nup"].params if param.key == "fit"),
                    current.fit,
                )
                settings.addRow(self.trs("填充方式", "Image fit"), fit)
                self.property_controls["fit"] = fit
                crop = QLineEdit(
                    ",".join(f"{value:.5g}" for value in current.crop)
                    if current.crop
                    else ""
                )
                crop.setPlaceholderText("0,0,1,1")
                settings.addRow(
                    self.trs("裁切比例 l,t,r,b", "Crop l,t,r,b (0–1)"), crop
                )
                self.property_controls["crop"] = crop
            if current.kind == "text":
                settings.addRow(
                    self.button(
                        self.trs("选择本地字体…", "Choose local typeface…"),
                        lambda: self.choose_typeface(current),
                    )
                )
                if current.font_file:
                    settings.addRow(label(Path(current.font_file).name, "quiet"))
                    settings.addRow(
                        self.button(
                            self.trs("使用默认字体", "Use default font"),
                            lambda: self.clear_typeface(current),
                        )
                    )
            if current.kind == "text":
                font = self.combo(
                    [
                        (key, self.trs(zh, en))
                        for key, zh, en in (
                            ("sans", "无衬线", "Sans"),
                            ("bold", "无衬线粗体", "Sans bold"),
                            ("serif", "衬线", "Serif"),
                            ("mono", "等宽", "Monospace"),
                        )
                    ],
                    current.font,
                )
                settings.addRow(self.trs("字体", "Typeface"), font)
                self.property_controls["font"] = font
            if current.kind == "text":
                align = self.combo(
                    [
                        (key, CHOICES_ZH[key] if not self.english else key.title())
                        for key in ("left", "center", "right")
                    ],
                    current.align,
                )
                settings.addRow(self.trs("文字对齐", "Text alignment"), align)
                self.property_controls["align"] = align
            for key, zh, en in (
                ("fill", "填充颜色", "Fill"),
                ("stroke", "描边颜色", "Stroke"),
            ):
                if current.kind in {"asset", "barcode"} or (
                    key == "stroke" and current.kind in {"qr", "text"}
                ):
                    continue
                lines = row()
                control = QLineEdit(getattr(current, key))
                lines.addWidget(control)
                lines.addWidget(
                    self.button(
                        "…",
                        lambda checked=False, target=control: self.pick_color(target),
                    )
                )
                settings.addRow(self.trs(zh, en), lines)
                self.property_controls[key] = control
            layout.addWidget(
                self.button(
                    self.trs("应用元素属性", "Apply properties"),
                    lambda: self.apply_element(current),
                    primary=True,
                )
            )
        layout.addWidget(
            label(self.trs("图层 · 当前页面", "LAYERS · CURRENT SHEET"), "section")
        )
        layers = QListWidget()
        layers.setMinimumHeight(120)
        layers.setMaximumHeight(260)
        for item in reversed(self.page.elements):
            title = self.trs(*ELEMENTS.get(item.kind, ("素材", "Source")))
            if item.kind == "asset":
                title = next(
                    (
                        asset.label
                        for asset in self.project.assets
                        if asset.id == item.asset
                    ),
                    title,
                )
            mark = self.trs(" · 已隐藏", " · Hidden") if item.hidden else ""
            layer = QListWidgetItem(f"{title}{mark}")
            layer.setData(Qt.ItemDataRole.UserRole, item.id)
            layers.addItem(layer)
            if item in chosen:
                layer.setSelected(True)
        layers.itemClicked.connect(
            lambda item: self.layer_selected(item.data(Qt.ItemDataRole.UserRole))
        )
        layout.addWidget(layers)
        layout.addStretch()

    def pick_color(self, control):
        value = QColorDialog.getColor(QColor(control.text() or "#315fdc"), self)
        if value.isValid():
            control.setText(value.name())

    def apply_element(self, element):
        data = {}
        try:
            for key, control in self.property_controls.items():
                if key == "aspect":
                    continue
                if isinstance(control, QPlainTextEdit):
                    data[key] = control.toPlainText()
                elif isinstance(control, QCheckBox):
                    data[key] = control.isChecked()
                elif isinstance(control, QComboBox):
                    data[key] = control.currentData()
                elif key == "pivot":
                    point = tuple(
                        float(value.strip()) for value in control.text().split(",")
                    )
                    if len(point) != 2 or not all(0 <= value <= 1 for value in point):
                        raise ValueError(
                            "Enter two values between 0 and 1 / 输入两个 0–1 的旋转中心坐标"
                        )
                    data[key] = point
                elif key == "crop":
                    text = control.text().strip()
                    values = (
                        tuple(float(value) for value in text.split(","))
                        if text
                        else None
                    )
                    if values and (
                        len(values) != 4
                        or not (
                            0 <= values[0] < values[2] <= 1
                            and 0 <= values[1] < values[3] <= 1
                        )
                    ):
                        raise ValueError(
                            self.trs(
                                "裁切值必须为有效的四个 0–1 坐标",
                                "Crop requires four ordered 0–1 coordinates",
                            )
                        )
                    data[key] = values
                elif isinstance(control, QLineEdit):
                    value = control.text().strip()
                    if value and not QColor(value).isValid():
                        raise ValueError(
                            self.trs("请输入有效的颜色代码", "Enter a valid color")
                        )
                    data[key] = QColor(value).name() if value else ""
                else:
                    data[key] = control.value()
            if self.property_controls["aspect"].isChecked():
                data["h"] = element.h * data["w"] / element.w
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        self.page.elements = [
            replace(item, **data) if item.id == element.id else item
            for item in self.page.elements
        ]
        self.refresh()
        if element.id not in self.canvas.handles:
            self.selected = [element.id]
            self.element_properties()

    def layer_selected(self, key):
        self.canvas.scene().blockSignals(True)
        self.canvas.scene().clearSelection()
        if key in self.canvas.handles:
            self.canvas.handles[key].setSelected(True)
        self.canvas.scene().blockSignals(False)
        self.select([key])

    def canvas_menu(self, position):
        menu = QMenu(self)
        menu.addAction(self.trs("复制", "Copy"), self.copy_elements)
        menu.addAction(self.trs("粘贴", "Paste"), self.paste_elements)
        menu.addAction(self.trs("删除", "Delete"), self.delete_elements)
        menu.addAction(
            self.trs("移至顶层", "Bring to front"), lambda: self.reorder_elements(True)
        )
        menu.addAction(
            self.trs("移至底层", "Send to back"), lambda: self.reorder_elements(False)
        )
        menu.exec(self.canvas.mapToGlobal(position))

    def select_all(self):
        if QApplication.focusWidget() in {self.assets, self.pages}:
            QApplication.focusWidget().selectAll()
            return
        self.canvas.scene().blockSignals(True)
        for item in self.canvas.handles.values():
            item.setSelected(True)
        self.canvas.scene().blockSignals(False)
        self.canvas.notify_selection()

    def copy_elements(self):
        chosen = self.elements()
        if chosen:
            self.clipboard = copy.deepcopy(chosen)
            keys = {item.asset for item in chosen if item.asset}
            self.clipboard_assets = {
                item.id: copy.deepcopy(item)
                for item in self.project.assets
                if item.id in keys
            }

    def cut_elements(self):
        self.copy_elements()
        self.delete_elements()

    def paste_elements(self):
        if not self.clipboard:
            self.import_clipboard()
            return
        self.mark()
        resolved = {}
        local = {asset.id: asset for asset in self.project.assets}
        for key, asset in self.clipboard_assets.items():
            if key not in local:
                self.project.assets.append(copy.deepcopy(asset))
                resolved[key] = key
            elif local[key].path != asset.path or local[key].page != asset.page:
                alternate = replace(asset, id=uid())
                self.project.assets.append(alternate)
                resolved[key] = alternate.id
            else:
                resolved[key] = key
        groups = {}
        existing_assets = {asset.id for asset in self.project.assets}
        created = [
            replace(
                item,
                id=uid(),
                asset=resolved.get(item.asset, item.asset),
                x=item.x + 3,
                y=item.y + 3,
                group=groups.setdefault(item.group, uid()) if item.group else "",
            )
            for item in self.clipboard
            if item.kind != "asset" or item.asset in existing_assets
        ]
        self.page.elements.extend(created)
        self.selected = [item.id for item in created]
        self.refresh(assets=True)

    def delete_elements(self):
        chosen = {item.id for item in self.elements()}
        if chosen:
            self.mark()
            self.page.elements = [
                item for item in self.page.elements if item.id not in chosen
            ]
            self.selected = []
            self.refresh()

    def group(self, enabled):
        chosen = self.elements()
        if chosen:
            self.mark()
            group = uid() if enabled else ""
            for item in chosen:
                item.group = group
            self.refresh()

    def reorder_elements(self, front):
        chosen = {item.id for item in self.elements()}
        if chosen:
            self.mark()
            self.page.elements.sort(key=lambda item: (item.id in chosen) == front)
            self.refresh()

    def align_items(self, axis):
        items = [item for item in self.elements() if not item.locked]
        if len(items) > 1:
            self.mark()
            target = min(getattr(item, axis) for item in items)
            for item in items:
                setattr(item, axis, target)
            self.refresh()

    def distribute(self):
        items = sorted(
            (item for item in self.elements() if not item.locked), key=lambda e: e.x
        )
        if len(items) > 2:
            self.mark()
            space = (
                items[-1].x + items[-1].w - items[0].x - sum(item.w for item in items)
            ) / (len(items) - 1)
            x = items[0].x
            for item in items:
                item.x = x
                x += item.w + space
            self.refresh()

    def confirm(self, text):
        return (
            QMessageBox.question(
                self,
                "Print Studio",
                text,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        )

    def discard_changes(self):
        return not self.dirty or self.confirm(
            self.trs(
                "当前项目有未保存的修改。继续并放弃修改？",
                "Continue and discard unsaved project changes?",
            )
        )

    def set_project(self, project, path=None, modified=False):
        self.project, self.path, self.index = project, path, 0
        self.selected = []
        self.undo_history.clear()
        self.redo_history.clear()
        self.dirty = self.recovery_pending = modified
        self.view_mode = "normal"
        self.tool_properties()
        self.refresh(assets=True, reset=True)

    def new_project(self):
        if self.task is None and self.discard_changes():
            self.set_project(self.blank_project())

    def open_dialog(self):
        if self.task is not None:
            return
        target, _ = QFileDialog.getOpenFileName(
            self,
            self.trs("打开项目", "Open project"),
            self.setting_directory("general/work_directory"),
            "Print Studio (*.printstudio)",
        )
        if target and self.discard_changes():
            self.open_path(target)

    def open_path(self, path, recovery=False, example=False, *, on_loaded=None, on_error=None):
        path = Path(path)
        if not (recovery or example) and self.other_tab_owns(path):
            tab = next(
                item
                for item in self.tabs.values()
                if item.path and item.path.resolve() == path.resolve()
            )
            self.tab_bar.setCurrentIndex(self.tab_index(tab.id))
            return

        def apply(project):
            self.set_project(project, None if recovery or example else path, recovery)
            if not (recovery or example):
                self.remember(path)
            self.message(self.trs("项目已打开", "Project opened"))
            if any(not Path(asset.path).is_file() for asset in project.assets):
                self.message(
                    self.trs(
                        "部分素材已丢失，可右键定位素材",
                        "Missing sources. Right-click a source to locate it.",
                    )
                )

            if on_loaded:
                on_loaded()

        self.run_job(
            lambda check, progress: load(path, self.cache, check),
            apply,
            self.trs("正在打开项目…", "Opening project…"),
            on_error=on_error,
        )

    def open_example(self):
        if self.task is None and self.discard_changes():
            self.open_path(DATA / "example.printstudio", example=True)

    def remember(self, path):
        recent = self.settings.recent_paths()
        resolved = str(path.resolve())
        self.preferences.setValue("workspace/last_project", resolved)
        self.preferences.setValue(
            "recent", ([resolved] + [item for item in recent if item != resolved])[:self.settings.get("general/recent_limit")]
        )

    def recent(self):
        values = self.settings.recent_paths()
        if not values:
            self.message(self.trs("暂无最近项目", "No recent projects"))
            return
        path, ok = QInputDialog.getItem(
            self,
            self.trs("最近项目", "Recent projects"),
            "Print Studio",
            values,
            editable=False,
        )
        if ok and self.discard_changes():
            self.open_path(path)

    def save_project(self, force=False, package=None):
        if self.task is not None:
            return
        path = self.path
        if force or path is None:
            name, _ = QFileDialog.getSaveFileName(
                self,
                self.trs("保存项目", "Save project"),
                str(path or Path(self.setting_directory("general/work_directory")) / "Print Studio.printstudio"),
                "Print Studio (*.printstudio)",
                options=QFileDialog.Option.DontConfirmOverwrite,
            )
            if not name:
                return
            path = Path(name)
            if path.suffix.lower() != ".printstudio":
                path = path.with_suffix(".printstudio")
            if path.is_file() and not self.confirm(
                self.trs(f"覆盖 {path.name}？", f"Replace {path.name}?")
            ):
                return
        if self.other_tab_owns(path):
            self.error(
                self.trs(
                    "此文件已在另一个标签中打开", "This file is open in another tab"
                )
            )
            return
        if job := getattr(self.tabs[self.tab_id], "save_job", None):
            job.cancelled.set()
        snapshot = copy.deepcopy(self.project)
        previous_data = snapshot.data()
        approved_overwrite = path.exists()
        packaging = (
            False if package is None and (force or self.path is None) else package
        )

        def apply(_):
            self.path = path
            self.remember(path)
            if previous_data == self.project.data():
                self.dirty = self.recovery_pending = False
                self.recovery.unlink(missing_ok=True)
            self.refresh()
            self.message(self.trs("项目已保存", "Project saved"))

        self.run_job(
            lambda check, progress: save(
                snapshot,
                path,
                package=packaging,
                overwrite=approved_overwrite,
                check=check,
            ),
            apply,
            self.trs("正在保存项目…", "Saving project…"),
        )

    def autosave_project(self):
        self.autosave_tabs()

    def recovery_paths(self):
        return [
            path for path in [
                self.state_dir / "recovery.printstudio",
                *sorted((self.state_dir / "recoveries").glob("*.printstudio")),
            ] if path.is_file()
        ]

    def recover(self):
        paths = self.recovery_paths()
        if not paths:
            self.message(self.trs("暂无自动保存", "No recovery snapshot"))
            return
        candidates = [str(path) for path in paths]
        if len(candidates) > 1:
            path, ok = QInputDialog.getItem(
                self,
                self.trs("恢复自动保存", "Recover project"),
                self.trs("保存文件", "Recovery file"),
                candidates,
                editable=False,
            )
        else:
            path, ok = candidates[0], True
        if ok and self.discard_changes():
            self.open_path(path, recovery=True)

    def closeEvent(self, event):
        if self.settings_center and self.settings_center.environment.job:
            self.message(self.trs("请等待环境操作结束", "Wait for the environment operation to finish"))
            event.ignore()
            return
        if self.task:
            self.message(
                self.trs(
                    "请先取消任务或等待任务完成",
                    "Cancel the task or wait until it finishes",
                )
            )
            event.ignore()
            return
        if self.settings.get("general/confirm_close") and not self.confirm(
            self.trs("退出 Print Studio？", "Quit Print Studio?")
        ):
            event.ignore()
            return
        if not self.approve_window_close():
            event.ignore()
            return
        if hasattr(self, "watch_timer"):
            self.watch_timer.stop()
        for job in list(self.jobs):
            job.cancelled.set()
        self.pool.waitForDone()
        open_projects = [str(tab.path.resolve()) for tab in self.tabs.values() if tab.path]
        self.preferences.setValue("workspace/open_projects", open_projects)
        self.preferences.setValue("workspace/active_project", str(self.path.resolve()) if self.path else "")
        if self.settings.get("general/remember_window"):
            self.preferences.setValue("workspace/geometry", self.saveGeometry())
            self.preferences.setValue("workspace/splitter", self.splitter.saveState())
        if self.settings_center:
            self.settings_center.close()
        self.preferences.sync()
        if hasattr(self, "diagnostic_log_handler"):
            self.diagnostic_log.removeHandler(self.diagnostic_log_handler)
            self.diagnostic_log_handler.close()
        self.session.cleanup()
        event.accept()

    def choose_range(self, title, print_mode=False):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = column(dialog, (18, 16, 18, 16))
        form = self.form(layout)
        selection = QLineEdit("all")
        selection.setToolTip("all · odd · even · reverse · 1-5,8,3x2")
        side = self.combo(
            [
                ("all", self.trs("全部", "All")),
                ("front", self.trs("仅正面 / 奇数", "Fronts / odd")),
                ("back", self.trs("仅反面 / 偶数", "Backs / even")),
            ],
            "all",
        )
        flip = self.combo(
            [
                ("default", self.trs("打印机默认值", "Printer default")),
                ("single", self.trs("单面", "Single sided")),
                ("long", self.trs("长边翻转", "Long-edge duplex")),
                ("short", self.trs("短边翻转", "Short-edge duplex")),
            ],
            self.project.settings.get("duplex_axis", "default")
            if self.settings.get("printing/duplex") == "default"
            else self.settings.get("printing/duplex"),
        )
        resolution = self.page.dpi if print_mode else self.settings.get("output/dpi") or self.page.dpi
        dpi = self.number(max(36, resolution), 36, 2400, 0, "DPI")
        quality = self.number(self.settings.get("output/quality"), 1, 100, 0, "%")
        form.addRow(self.trs("页面范围", "Page sequence"), selection)
        form.addRow(self.trs("纸张面", "Sheet sides"), side)
        form.addRow(self.trs("源图像分辨率", "Source image resolution"), dpi)
        reverse = QCheckBox(self.trs("反向输出", "Reverse order"))
        form.addRow(reverse)
        if print_mode:
            form.addRow(self.trs("双面翻转", "Duplex"), flip)
            if side.currentData() != "all":
                flip.setCurrentIndex(flip.findData("single"))
            side.currentIndexChanged.connect(
                lambda _: (
                    flip.setCurrentIndex(flip.findData("single"))
                    if side.currentData() != "all"
                    else None
                )
            )
        else:
            form.addRow(self.trs("有损图像质量", "Lossy image quality"), quality)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return None
        try:
            indices = sequence(selection.text(), len(self.project.pages))
            if None in indices:
                raise ValueError(
                    self.trs(
                        "输出范围不能包含 blank", "Output range cannot contain blank"
                    )
                )
            side_choice = side.currentData()
            if side_choice != "all":
                indices = [
                    index
                    for index in indices
                    if (
                        self.project.pages[index].side
                        or ("back" if index % 2 else "front")
                    )
                    == side_choice
                ]
            if not indices:
                raise ValueError(
                    self.trs("范围内没有页面", "There are no pages in that range")
                )
            if reverse.isChecked():
                indices.reverse()
            return indices, dpi.value(), quality.value(), flip.currentData()
        except ValueError as error:
            self.error(error)
            return None

    def render_project(self):
        project = copy.deepcopy(self.project)
        if project.settings.get("calibration_enabled") and project.settings.get(
            "calibration"
        ):
            project = printing.Calibration(**project.settings["calibration"]).apply(
                project, project.settings.get("calibration_stock")
            )
        return project

    def output_path(self, name, options):
        destination, selected = QFileDialog.getSaveFileName(
            self,
            self.trs("选择输出文件", "Choose output file"),
            str(Path(self.setting_directory("workspace/export_directory")) / name),
            ";;".join(options),
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if not destination:
            return None
        path = Path(destination)
        if not path.suffix:
            path = path.with_suffix(
                selected.partition("*.")[2].split()[0].replace(")", "")
            )
        return path

    def proof_view(self):
        if not self.project.settings.get("icc"):
            self.message(
                self.trs(
                    "先在工具菜单选择目标 ICC", "Select a target ICC profile in Tools"
                )
            )
            return
        self.set_view("proof")

    def color_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("导出色彩配置", "Export color profile"))
        layout = column(dialog, (18, 16, 18, 16))
        hint = label(
            self.trs(
                "选择本地 ICC 文件。应用于 PNG、JPEG 和 TIFF，CMYK 限 JPEG 及 TIFF。",
                "Choose a local ICC profile for PNG, JPEG or TIFF. Use JPEG or TIFF for CMYK.",
            )
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        field = QLineEdit(self.project.settings.get("icc", ""))
        fields = row()
        fields.addWidget(field)

        def choose():
            path, _ = QFileDialog.getOpenFileName(
                dialog, self.trs("选择 ICC", "Choose ICC"), "", "ICC (*.icc *.icm)"
            )
            if path:
                field.setText(path)

        fields.addWidget(self.button("…", choose))
        layout.addLayout(fields)
        layout.addWidget(
            self.button(self.trs("清除配置", "Clear profile"), field.clear)
        )
        form = self.form(layout)
        intent = self.combo(
            [
                (0, self.trs("感知", "Perceptual")),
                (1, self.trs("相对色度", "Relative colorimetric")),
                (2, self.trs("饱和度", "Saturation")),
                (3, self.trs("绝对色度", "Absolute colorimetric")),
            ],
            self.project.settings.get("icc_intent", 1),
        )
        bpc = QCheckBox(self.trs("黑点补偿", "Black point compensation"))
        bpc.setChecked(self.project.settings.get("icc_bpc", False))
        gamut = QCheckBox(
            self.trs("软打样标记超出色域", "Mark out-of-gamut colors in proof")
        )
        gamut.setChecked(self.project.settings.get("icc_gamut", False))
        intent_pdf = QCheckBox(
            self.trs(
                "嵌入为普通 PDF 输出意图（保留原有颜色）",
                "Embed as an ordinary PDF output intent (preserve existing colors)",
            )
        )
        intent_pdf.setChecked(self.project.settings.get("icc_pdf", False))
        form.addRow(self.trs("转换意图", "Rendering intent"), intent)
        form.addRow(bpc)
        form.addRow(gamut)
        form.addRow(intent_pdf)
        tiff_codec = self.combo(
            [("tiff_deflate", "Deflate"), ("raw", self.trs("未压缩", "Uncompressed"))],
            self.project.settings.get("tiff_compression", "tiff_deflate"),
        )
        form.addRow(self.trs("TIFF 压缩", "TIFF compression"), tiff_codec)
        self.dialog_buttons(dialog, layout)
        if dialog.exec():
            value = field.text().strip()
            if value and not Path(value).is_file():
                self.error(self.trs("ICC 文件不存在", "ICC profile does not exist"))
                return
            self.mark()
            if value:
                self.project.settings["icc"] = str(Path(value).resolve())
            else:
                self.project.settings.pop("icc", None)
                if self.view_mode == "proof":
                    self.view_mode = "normal"
            self.project.settings.update(
                icc_intent=intent.currentData(),
                icc_bpc=bpc.isChecked(),
                icc_gamut=gamut.isChecked(),
                icc_pdf=bool(value) and intent_pdf.isChecked(),
                tiff_compression=tiff_codec.currentData(),
            )
            self.refresh()

    def export_dialog(self):
        if self.task is not None:
            return
        result = self.choose_range(self.trs("导出设置", "Export settings"))
        if not result:
            return
        indices, dpi, quality, _ = result
        filters = [
            "PDF (*.pdf)",
            "PNG (*.png)",
            "JPEG (*.jpg *.jpeg)",
            "TIFF (*.tiff *.tif)",
            "WEBP (*.webp)",
            "BMP (*.bmp)",
            "SVG (*.svg)",
        ]
        preferred = self.settings.get("output/format")
        filters.sort(key=lambda value: not value.startswith(preferred + " "))
        path = self.output_path("Print Studio", filters)
        if not path:
            return
        suffix = path.suffix.lower()
        if suffix not in {
            ".pdf",
            ".png",
            ".jpg",
            ".jpeg",
            ".tif",
            ".tiff",
            ".webp",
            ".bmp",
            ".svg",
        }:
            self.error(self.trs("扩展名不受支持", "Unsupported output extension"))
            return
        targets = (
            [path]
            if len(indices) == 1 or suffix in {".pdf", ".tif", ".tiff"}
            else [
                path.with_stem(f"{path.stem}-{i + 1:03d}") for i in range(len(indices))
            ]
        )
        protected = {
            Path(path).resolve()
            for asset in self.project.assets
            for path in (asset.path, asset.original)
            if path
        }
        if any(target.resolve() in protected for target in targets):
            self.error(
                self.trs(
                    "请选择不同于原始素材的输出路径",
                    "Choose an output path outside the original sources",
                )
            )
            return
        existing = [target for target in targets if target.exists()]
        if existing and self.settings.get("output/confirm_overwrite") and not self.confirm(
            self.trs(
                f"覆盖 {len(existing)} 个已有输出文件？",
                f"Replace {len(existing)} existing output files?",
            )
        ):
            return
        project = self.render_project()

        def work(check, progress):
            if suffix == ".pdf":
                export_pdf(
                    project,
                    path,
                    indices,
                    dpi,
                    bool(existing),
                    progress,
                    check,
                    output_intent=project.settings.get("icc")
                    if project.settings.get("icc_pdf")
                    else None,
                )
            elif suffix == ".svg":
                from .exports import export_svg

                for index, target in zip(indices, targets):
                    export_svg(
                        project,
                        target,
                        index,
                        dpi,
                        overwrite=target in existing,
                        check=check,
                    )
            else:
                export_images(
                    project,
                    path,
                    indices,
                    dpi,
                    quality,
                    bool(existing),
                    progress,
                    check,
                    tiff_compression=project.settings.get(
                        "tiff_compression", "tiff_deflate"
                    ),
                    icc=project.settings.get("icc"),
                    intent=project.settings.get("icc_intent", 1),
                    black_point=project.settings.get("icc_bpc", False),
                )

        self.run_job(
            work,
            lambda _: self.message(
                self.trs(f"已导出到 {path.parent}", f"Exported to {path.parent}")
            ),
            self.trs("正在导出…", "Exporting…"),
        )

    def dialog_buttons(self, dialog, layout):
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(
            self.trs("确定", "OK")
        )
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(
            self.trs("取消", "Cancel")
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

    @staticmethod
    def duplex_hint(project):
        page = project.pages[0]
        return "long" if page.height >= page.width else "short"

    def print_dialog(self):
        if self.task:
            return
        if not printing.printers():
            self.error(
                self.trs(
                    "系统未配置打印机。安装驱动或添加打印队列后再试，或先导出 PDF。",
                    "No system printer is configured. Add a printer or export a PDF first.",
                )
            )
            return
        result = self.choose_range(self.trs("准备打印", "Prepare to print"), True)
        if not result:
            return
        indices, dpi, _, axis = result
        project = self.render_project()
        spool = Path(self.session.name) / f"{uid()}.pdf"
        paper = self.settings.get("printing/paper")
        orientation = self.settings.get("printing/orientation")
        dimensions = PAPERS.get(paper)

        def ready(first_size):
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printing.apply_defaults(printer, self.settings)
            printer.setDocName(project.title)
            printing.set_sheet(printer, *first_size)
            if self.settings.get("printing/preview") and not self.show_spool_preview(spool):
                return
            duplex = {
                "single": QPrinter.DuplexMode.DuplexNone,
                "long": QPrinter.DuplexMode.DuplexLongSide,
                "short": QPrinter.DuplexMode.DuplexShortSide,
            }
            if axis in duplex:
                printer.setDuplex(duplex[axis])
            dialog = QPrintDialog(printer, self)
            dialog.setOption(
                QAbstractPrintDialog.PrintDialogOption.PrintPageRange, False
            )
            dialog.setOption(QAbstractPrintDialog.PrintDialogOption.PrintToFile, False)
            if dialog.exec():
                if {
                    printer.printerName()
                } & self.calibration_names() and not project.settings.get(
                    "calibration_enabled"
                ):
                    self.message(
                        self.trs(
                            "所选打印机有校准方案，可从工具菜单加载",
                            "This printer has saved calibration profiles",
                        )
                    )
                self.submit_spool(spool, printer)

        def prepare(check, progress):
            export_pdf(project, spool, indices, dpi, progress=progress, check=check, page_boxes=False)
            if dimensions or orientation != "project":
                printing.fit_pdf_sheets(spool, dimensions, orientation, check)
            return printing.pdf_first_sheet(spool)

        self.run_job(prepare, ready, self.trs("正在准备打印数据…", "Preparing print data…"))

    def show_spool_preview(self, spool):
        import pymupdf

        from .sources import PDF_LOCK

        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("打印版面预览", "Print layout preview"))
        dialog.resize(600, 650)
        layout = column(dialog, (14, 14, 14, 14))
        preview_area = QScrollArea()
        preview_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image = label("")
        preview_area.setWidget(image)
        layout.addWidget(preview_area, 1)
        with PDF_LOCK, pymupdf.open(spool) as document:
            page_number = self.number(1, 1, len(document), 0)
        self.form(layout).addRow(self.trs("页面", "Page"), page_number)

        def draw(index):
            with PDF_LOCK, pymupdf.open(spool) as document:
                page = document[index - 1]
                scale = min(520 / page.rect.width, 520 / page.rect.height)
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale))
                result = QPixmap()
                result.loadFromData(pixmap.tobytes("png"), "PNG")
            image.setPixmap(result)
            image.adjustSize()

        page_number.valueChanged.connect(draw)
        draw(1)
        self.dialog_buttons(dialog, layout)
        return bool(dialog.exec())

    def submit_spool(self, spool, printer):
        reverse = printer.pageOrder() == QPrinter.PageOrder.LastPageFirst
        printer_name, title = printer.printerName(), printer.docName()

        def work(check, progress):
            printing.submit_pdf(
                spool, printer, reverse=reverse, check=check, progress=progress
            )

        def saved(_):
            try:
                self.record_print(spool, printer_name, title)
            except OSError as error:
                self.message(
                    self.trs(
                        f"已提交打印。历史记录保存失败：{error}",
                        f"Job submitted. Could not save print history: {error}",
                    )
                )

        self.run_job(
            work, saved, self.trs("正在向打印机提交…", "Submitting to printer…")
        )

    def record_print(self, spool, printer_name, title):
        from shutil import copyfile

        folder = self.state_dir / "print-history"
        folder.mkdir(exist_ok=True)
        now = QDate.currentDate().toString(Qt.DateFormat.ISODate)
        track = f"{now}-{uid()}.pdf"
        with atomic_target(folder / track) as staged:
            copyfile(spool, staged)
        history = self.preferences.value("print_history", [], list)
        history.insert(
            0, json.dumps({"file": track, "printer": printer_name, "title": title})
        )
        for entry in history[30:]:
            (folder / json.loads(entry)["file"]).unlink(missing_ok=True)
        self.preferences.setValue("print_history", history[:30])
        self.message(
            self.trs(
                "已向系统打印队列提交任务", "Job submitted to the system print queue"
            )
        )

    def print_history(self):
        entries = [
            json.loads(entry)
            for entry in self.preferences.value("print_history", [], list)
        ]
        if not entries:
            self.message(self.trs("暂无打印历史", "No print history"))
            return
        choices = [
            f"{index + 1:02} · {item['file'][:10]} · {item['title']} · {item['printer']}"
            for index, item in enumerate(entries)
        ]
        value, ok = QInputDialog.getItem(
            self,
            self.trs("打印历史", "Print history"),
            self.trs("选择已提交的任务以重新打印", "Select a submitted job to reprint"),
            choices,
            editable=False,
        )
        if ok:
            spool = (
                self.state_dir / "print-history" / entries[choices.index(value)]["file"]
            )
            if not printing.printers() or not spool.is_file():
                self.error(
                    self.trs(
                        "打印机或历史文件不可用", "Printer or history file unavailable"
                    )
                )
                return
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            printer.setPrinterName(entries[choices.index(value)]["printer"])
            printer.setDocName(entries[choices.index(value)]["title"])
            if QPrintDialog(printer, self).exec():
                self.submit_spool(spool, printer)

    def printer_manager(self):
        devices = printing.printers()
        content = []
        for device in devices:
            info = printing.capabilities(device)
            name = info["name"] + (
                self.trs("（默认）", " (default)") if info["default"] else ""
            )
            data = [
                name,
                info["description"],
                " · ".join(info["sizes"]),
                "DPI: " + ", ".join(map(str, info["dpi"])),
                self.trs("双面  ", "Duplex  ") + ", ".join(info["duplex"]),
                self.trs("颜色  ", "Color  ") + ", ".join(info["color"]),
            ]
            content.append("\n".join(value for value in data if value))
        try:
            queue = printing.cups_queue()
        except (ValueError, OSError) as error:
            queue = str(error)
        report = "\n\n".join(content) or self.trs(
            "系统未配置打印机", "No system printers"
        )
        self.popup_text(
            self.trs("打印机与队列", "Printers & queue"),
            report + "\n\n" + (queue or self.trs("队列为空", "Queue is empty")),
        )

    def manage_queue(self):
        try:
            queue = printing.cups_queue()
            jobs = [line.split()[0] for line in queue.splitlines() if line.split()]
        except (ValueError, OSError) as error:
            self.error(error)
            return
        if not jobs:
            self.message(self.trs("打印队列为空", "The print queue is empty"))
            return
        job, ok = QInputDialog.getItem(
            self,
            self.trs("管理 CUPS 队列", "Manage CUPS queue"),
            self.trs("选择任务", "Select a job"),
            jobs,
            editable=False,
        )
        if not ok:
            return
        actions = {
            "hold": self.trs("暂停", "Hold"),
            "resume": self.trs("恢复", "Resume"),
            "cancel": self.trs("取消", "Cancel"),
        }
        value, ok = QInputDialog.getItem(
            self,
            job,
            self.trs("选择操作", "Choose action"),
            list(actions.values()),
            editable=False,
        )
        if not ok:
            return
        action = next(key for key, name in actions.items() if value == name)
        if action == "cancel" and not self.confirm(
            self.trs(f"取消打印任务 {job}？", f"Cancel print job {job}?")
        ):
            return
        try:
            printing.control_cups(job, action)
            self.message(
                self.trs(
                    f"CUPS 已接受任务操作：{job}",
                    f"CUPS accepted the job action: {job}",
                )
            )
        except (ValueError, OSError) as error:
            self.error(error)

    def calibration_names(self):
        return set(json.loads(self.preferences.value("calibration_profiles", "{}")))

    def calibration(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("打印校准", "Print calibration"))
        layout = column(dialog, (18, 16, 18, 16))
        hint = label(
            self.trs(
                "用校准页打印 100 mm 正方形，输入实测横向和纵向长度。正数偏移向右或向下。",
                "Print the 100 mm square and enter the measured sides. Positive offsets move right or down.",
            ),
            "quiet",
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = self.form(layout)
        profiles = json.loads(self.preferences.value("calibration_profiles", "{}"))
        values = self.project.settings.get("calibration", {})
        device = self.combo(
            [("", self.trs("仅当前项目", "Current project only"))]
            + [
                (name, name)
                for name in sorted(
                    set(profiles) | {p.printerName() for p in printing.printers()}
                )
            ],
            "",
        )
        form.addRow(self.trs("打印机方案", "Printer profile"), device)
        fields = {}
        for key, zh, en, val, lo, hi in (
            (
                "w",
                "实测横向 / mm",
                "Measured width / mm",
                100 / values.get("sx", 1),
                50,
                150,
            ),
            (
                "h",
                "实测纵向 / mm",
                "Measured height / mm",
                100 / values.get("sy", 1),
                50,
                150,
            ),
            ("dx", "横向偏移 / mm", "X offset / mm", values.get("dx", 0), -50, 50),
            ("dy", "纵向偏移 / mm", "Y offset / mm", values.get("dy", 0), -50, 50),
            (
                "back_dx",
                "反面附加横移 / mm",
                "Back X shift / mm",
                values.get("back_dx", 0),
                -50,
                50,
            ),
            (
                "back_dy",
                "反面附加纵移 / mm",
                "Back Y shift / mm",
                values.get("back_dy", 0),
                -50,
                50,
            ),
            (
                "back_rotation",
                "反面附加旋转 / °",
                "Back rotation / °",
                values.get("back_rotation", 0),
                -180,
                180,
            ),
        ):
            control = self.number(val, lo, hi, 3)
            fields[key] = control
            form.addRow(self.trs(zh, en), control)
        enabled = QCheckBox(
            self.trs("应用到预览、导出和打印", "Apply to preview, export and printing")
        )
        enabled.setChecked(self.project.settings.get("calibration_enabled", False))
        layout.addWidget(enabled)

        def load_profile():
            current = profiles.get(device.currentData(), values)
            for key, control in fields.items():
                val = (
                    100 / current.get("sx" if key == "w" else "sy", 1)
                    if key in {"w", "h"}
                    else current.get(key, 0)
                )
                control.setValue(val)

        device.currentIndexChanged.connect(load_profile)
        self.dialog_buttons(dialog, layout)
        if dialog.exec():
            args = {key: control.value() for key, control in fields.items()}
            cal = printing.Calibration.measured(args.pop("w"), args.pop("h"), **args)
            self.mark()
            self.project.settings.update(
                calibration=asdict(cal), calibration_enabled=enabled.isChecked()
            )
            if device.currentData():
                profiles[device.currentData()] = asdict(cal)
                self.preferences.setValue(
                    "calibration_profiles", json.dumps(profiles, ensure_ascii=False)
                )
            self.refresh()

    def preflight(self):
        report = inspect_report(self.render_project())
        if not report:
            self.message(self.trs("印前检查未发现问题", "Preflight found no issues"))
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("印前检查", "Preflight"))
        dialog.resize(660, 430)
        layout = column(dialog, (16, 14, 16, 14))
        listing = QListWidget()
        issues = QCheckBox(self.trs("隐藏信息提示", "Hide informational findings"))
        for i, issue in enumerate(report):
            page = f"{issue.page:02d}  " if issue.page else "–  "
            tags = {
                "warn": self.trs("警告", "Warning"),
                "error": self.trs("错误", "Error"),
                "info": self.trs("提示", "Info"),
            }
            item = QListWidgetItem(
                f"{page}{tags[issue.level]}  ·  {self.trs(issue.zh, issue.en)}"
            )
            item.setData(Qt.ItemDataRole.UserRole, i)
            listing.addItem(item)

        def filtered(checked):
            for i, issue in enumerate(report):
                listing.item(i).setHidden(checked and issue.level == "info")

        issues.toggled.connect(filtered)
        layout.addWidget(issues)
        layout.addWidget(listing, 1)
        layout.addWidget(
            label(
                self.trs("双击跳转到问题位置", "Double-click to locate a finding"),
                "quiet",
            )
        )
        chosen = []

        def locate(item):
            issue = report[item.data(Qt.ItemDataRole.UserRole)]
            if issue.page:
                chosen.append(issue)
                dialog.accept()

        listing.itemDoubleClicked.connect(locate)
        self.dialog_buttons(dialog, layout)
        dialog.exec()
        if chosen:
            self.go(chosen[0].page - 1)
            if chosen[0].element:
                self.layer_selected(chosen[0].element)

    def variable_data(self):
        if self.task:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("可变数据合并", "Variable data merge"))
        layout = column(dialog, (18, 16, 18, 16))
        text = label(
            self.trs(
                "以当前页面为模板。在文字、二维码、条码和素材路径中使用 {字段名}。"
                " {n} 为编号，_copies 列指定份数。",
                "Use {field} in text, codes, and source paths. {n} is the serial; _copies sets copies.",
            )
        )
        text.setWordWrap(True)
        layout.addWidget(text)
        form = self.form(layout)
        source = QLineEdit(self.project.settings.get("data_source", ""))
        file_row = row()
        file_row.addWidget(source)

        def browse():
            path, _ = QFileDialog.getOpenFileName(
                self, "Data", "", "Data files (*.csv *.xlsx *.json)"
            )
            if path:
                source.setText(path)

        file_row.addWidget(self.button("…", browse))
        form.addRow(self.trs("数据文件", "Data file"), file_row)
        prefix = QLineEdit()
        suffix = QLineEdit()
        digits = self.number(3, 1, 20, 0)
        form.addRow(self.trs("编号前缀", "Serial prefix"), prefix)
        form.addRow(self.trs("编号后缀", "Serial suffix"), suffix)
        form.addRow(self.trs("编号位数", "Serial length"), digits)
        variable_name = QLineEdit()
        empty = QCheckBox(
            self.trs("空值替换为空文本", "Replace empty fields with blank text")
        )
        form.addRow(
            self.trs("输出分组名称字段", "Output record name field"), variable_name
        )
        form.addRow(empty)
        edited = None

        def review():
            nonlocal edited
            result = self.review_data(source.text().strip(), edited)
            if result is not None:
                edited = result

        def reset():
            nonlocal edited
            edited = None

        source.textChanged.connect(reset)
        layout.addWidget(
            self.button(self.trs("复核 / 编辑数据…", "Review / edit data…"), review)
        )
        self.dialog_buttons(dialog, layout)
        if not dialog.exec():
            return
        snapshot = copy.deepcopy(self.project)
        template = snapshot.pages[self.index]
        stamp = snapshot.data()
        args = source.text(), prefix.text(), suffix.text(), digits.value()

        def apply(project):
            if self.project.data() != stamp:
                self.message(
                    self.trs(
                        "项目已修改，请重新运行",
                        "Project changed. Run the merge again.",
                    )
                )
                return
            self.mark()
            project.settings["data_source"] = args[0]
            self.project, self.index, self.selected = project, 0, []
            self.refresh(assets=True, reset=True)
            self.message(
                self.trs(
                    f"已合并 {len(project.pages)} 页",
                    f"Merged {len(project.pages)} pages",
                )
            )

        empty_policy = "blank" if empty.isChecked() else "error"
        name_field = variable_name.text().strip()
        self.run_job(
            lambda check, progress: batch.merge(
                snapshot,
                template,
                args[0],
                self.cache,
                *args[1:],
                check=check,
                empty=empty_policy,
                rows=edited,
                name_field=name_field,
            ),
            apply,
            self.trs("正在合并数据…", "Merging data…"),
        )

    def template_center(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("模板中心", "Template center"))
        dialog.resize(710, 540)
        layout = column(dialog, (18, 16, 18, 16))
        favs = set(self.preferences.value("favorite_presets", [], list))
        custom = json.loads(self.preferences.value("presets", "[]"))
        records = [
            (mode, self.trs(zh, en), paper, wide, values, i)
            for i, (mode, zh, en, paper, wide, values) in enumerate(TEMPLATES)
        ] + [
            (rec["tool"], rec["name"], rec["paper"], rec["wide"], rec["values"], None)
            for rec in custom
        ]
        search = QLineEdit()
        search.setPlaceholderText(self.trs("搜索模板", "Search templates"))
        layout.addWidget(search)
        pane = row()
        listing = QListWidget()
        listing.setMinimumWidth(300)
        pane.addWidget(listing, 1)
        thumb_pane = column()
        thumb = label("", "quiet")
        thumb.setMinimumSize(180, 220)
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb_pane.addWidget(thumb, 1)
        detail = label("", "quiet")
        detail.setWordWrap(True)
        thumb_pane.addWidget(detail)
        pane.addLayout(thumb_pane, 1)
        layout.addLayout(pane, 1)
        favorites_only = QCheckBox(self.trs("只看收藏", "Favorites only"))
        layout.addWidget(favorites_only)

        def refill():
            listing.clear()
            for number, rec in enumerate(records):
                mode, name, *_ = rec
                if (
                    search.text().casefold()
                    not in (name + self.trs(TOOLS[mode].zh, TOOLS[mode].en)).casefold()
                ):
                    continue
                if favorites_only.isChecked() and name not in favs:
                    continue
                item = QListWidgetItem(("★  " if name in favs else "") + name)
                item.setData(Qt.ItemDataRole.UserRole, number)
                listing.addItem(item)
            if listing.count():
                listing.setCurrentRow(0)
            else:
                thumb.clear()
                detail.clear()

        def current():
            item = listing.currentItem()
            return records[item.data(Qt.ItemDataRole.UserRole)] if item else None

        def describe():
            record = current()
            if not record:
                return
            mode, _name, paper, _wide, _params, number = record
            tool = TOOLS[mode]
            image = (
                QPixmap(str(DATA / "templates" / f"{number}.png"))
                if number is not None
                else QPixmap()
            )
            if not image.isNull():
                thumb.setPixmap(
                    image.scaled(
                        240,
                        300,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:
                thumb.setText(self.trs("自定义参数预设", "Custom parameter preset"))
            detail.setText(
                f"{paper}  ·  " + self.trs(tool.description_zh, tool.description_en)
            )

        def favorite():
            record = current()
            if record:
                name = record[1]
                if name in favs:
                    favs.remove(name)
                else:
                    favs.add(name)
                self.preferences.setValue("favorite_presets", list(favs))
                refill()

        def delete():
            record = current()
            if record and record[-1] is None:
                custom[:] = [item for item in custom if item["name"] != record[1]]
                records.remove(record)
                self.preferences.setValue(
                    "presets", json.dumps(custom, ensure_ascii=False)
                )
                refill()

        search.textChanged.connect(refill)
        favorites_only.toggled.connect(refill)
        listing.currentItemChanged.connect(describe)
        listing.itemDoubleClicked.connect(dialog.accept)
        extra = row()
        extra.addWidget(
            self.button(self.trs("收藏 / 取消收藏", "Toggle favorite"), favorite)
        )
        extra.addWidget(
            self.button(self.trs("删除自定义预设", "Delete custom preset"), delete)
        )
        layout.addLayout(extra)
        self.dialog_buttons(dialog, layout)
        refill()
        if dialog.exec() and current():
            mode, name, paper, wide, params, _ = current()
            self.apply_preset(mode, paper, wide, params)
            self.message(
                self.trs(
                    f"已加载「{name}」，调整工具参数后生成排版",
                    f"Loaded {name}. Adjust tool settings and generate.",
                )
            )

    def apply_preset(self, mode, paper, wide, params):
        w, h = sorted(
            PAPERS.get(paper, (self.page.width, self.page.height)), reverse=wide
        )
        new = replace(self.page, width=w, height=h)
        try:
            _ = new.area
        except ValueError:
            new.margins = (0, 0, 0, 0)
        self.mark()
        self.project.pages[self.index] = new
        self.project.settings.setdefault("tool_options", {})[mode] = dict(params)
        self.nav.setCurrentRow(self.tool_keys().index(mode))
        self.tool_properties()
        self.inspector_tabs.setCurrentWidget(self.tool_tab)
        self.refresh(reset=True)

    def save_preset(self):
        if self.mode == "edit":
            self.message(self.trs("请先选择排版工具", "Choose a layout tool first"))
            return
        name, ok = QInputDialog.getText(
            self, self.trs("保存工具预设", "Save tool preset"), self.trs("名称", "Name")
        )
        if ok and name.strip():
            name = name.strip()
            presets = json.loads(self.preferences.value("presets", "[]"))
            if any(entry["name"] == name for entry in presets) and not self.confirm(
                self.trs(f"覆盖预设 {name}？", f"Replace preset {name}?")
            ):
                return
            size = (self.page.width, self.page.height)
            paper = next(
                (key for key, pair in PAPERS.items() if set(pair) == set(size)),
                "custom",
            )
            presets = [entry for entry in presets if entry["name"] != name]
            presets.append(
                {
                    "tool": self.mode,
                    "name": name,
                    "paper": paper,
                    "wide": size[0] > size[1],
                    "values": self.tool_options(),
                }
            )
            self.preferences.setValue(
                "presets", json.dumps(presets, ensure_ascii=False)
            )
            self.message(self.trs("工具预设已保存", "Tool preset saved"))

    def workflow_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("本地批量工作流", "Local batch workflow"))
        dialog.resize(650, 520)
        layout = column(dialog, (18, 16, 18, 16))
        steps = json.loads(self.preferences.value("workflow", "[]"))
        heading = label(
            self.trs(
                "添加步骤后拖动调整顺序。每一步的参数使用 JSON。",
                "Add and reorder steps. Edit step parameters as JSON.",
            )
        )
        heading.setWordWrap(True)
        layout.addWidget(heading)
        listing = QListWidget()
        listing.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        layout.addWidget(listing, 2)
        editor = QPlainTextEdit()
        layout.addWidget(editor, 3)
        title = {
            "import": self.trs("导入", "Import"),
            "effects": self.trs("图像调整", "Effects"),
            "grid": self.trs("网格排版", "Grid"),
            "export_pdf": self.trs("导出 PDF", "Export PDF"),
            "filter": self.trs("筛选", "Filter"),
            "layout": self.trs("工具排版", "Layout tool"),
            "export": self.trs("多格式输出", "Multi-format export"),
        }

        def add_record(step):
            item = QListWidgetItem(title[step["action"]])
            item.setData(
                Qt.ItemDataRole.UserRole, json.dumps(step, ensure_ascii=False, indent=2)
            )
            listing.addItem(item)
            listing.setCurrentItem(item)

        for entry in steps:
            add_record(entry)

        def save_step():
            item = listing.currentItem()
            if item:
                try:
                    new = json.loads(editor.toPlainText())
                    action = new["action"]
                    item.setText(title[action])
                except (KeyError, ValueError, TypeError) as error:
                    self.error(error)
                    return False
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    json.dumps(new, ensure_ascii=False, indent=2),
                )
            return True

        listing.currentItemChanged.connect(
            lambda item, old: editor.setPlainText(
                item.data(Qt.ItemDataRole.UserRole) if item else ""
            )
        )
        if listing.currentItem():
            editor.setPlainText(listing.currentItem().data(Qt.ItemDataRole.UserRole))

        def gather():
            return [
                json.loads(listing.item(i).data(Qt.ItemDataRole.UserRole))
                for i in range(listing.count())
            ]

        bar = row()
        for key, default in (
            ("import", {"paths": []}),
            ("effects", {"values": {"trim": True}}),
            ("grid", {"options": {"rows": 3, "cols": 3, "labels": True}}),
            (
                "export_pdf",
                {"path": str(Path.home() / "contact-sheet.pdf"), "dpi": 300},
            ),
        ):
            bar.addWidget(
                self.button(
                    "+ " + title[key],
                    lambda checked=False, action=key, params=default: add_record(
                        {"action": action, **params}
                    ),
                )
            )
        layout.addLayout(bar)
        tools = row()
        tools.addWidget(
            self.button(self.trs("应用步骤参数", "Apply step parameters"), save_step)
        )
        tools.addWidget(
            self.button(
                self.trs("移除步骤", "Remove step"),
                lambda: (
                    listing.takeItem(listing.currentRow())
                    if listing.currentRow() >= 0
                    else None
                ),
            )
        )
        tools.addWidget(
            self.button(
                self.trs("保存工作流", "Save workflow"),
                lambda: (
                    self.preferences.setValue("workflow", json.dumps(gather()))
                    if save_step()
                    else None
                ),
            )
        )
        layout.addLayout(tools)
        layout.addWidget(
            self.button(
                self.trs("运行工作流", "Run workflow"),
                lambda: dialog.accept() if save_step() else None,
                primary=True,
            )
        )
        if dialog.exec():
            configuration = {"steps": gather()}
            self.run_job(
                lambda check, progress: batch.workflow(
                    configuration, self.cache, check, progress
                ),
                lambda _: self.message(self.trs("工作流已完成", "Workflow completed")),
                self.trs("正在运行工作流…", "Running workflow…"),
            )

    def command_palette(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("命令面板", "Command palette"))
        dialog.resize(520, 420)
        layout = column(dialog, (14, 14, 14, 14))
        search = QLineEdit()
        search.setPlaceholderText(
            self.trs("搜索命令或工具", "Search commands or tools")
        )
        layout.addWidget(search)
        listing = QListWidget()
        layout.addWidget(listing)
        commands = [
            (action.text(), action.trigger)
            for action, _ in self.actions
            if action.isEnabled()
        ] + [
            (
                self.trs(tool.zh, tool.en),
                lambda key=key: self.nav.setCurrentRow(self.tool_keys().index(key)),
            )
            for key, tool in TOOLS.items()
        ]

        def refill():
            listing.clear()
            for i, (name, callback) in enumerate(commands):
                if search.text().casefold() in name.casefold():
                    item = QListWidgetItem(name)
                    item.setData(Qt.ItemDataRole.UserRole, i)
                    listing.addItem(item)
            listing.setCurrentRow(0)

        search.textChanged.connect(refill)
        search.returnPressed.connect(dialog.accept)
        listing.itemDoubleClicked.connect(dialog.accept)
        refill()
        if dialog.exec() and listing.currentItem():
            commands[listing.currentItem().data(Qt.ItemDataRole.UserRole)][1]()

    def pdf_dialog(self):
        from .pdf_tools import process

        if self.task:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("PDF 结构工具", "PDF structure tools"))
        dialog.resize(540, 455)
        layout = column(dialog, (18, 16, 18, 16))
        form = self.form(layout)
        operation = self.combo(
            [
                ("merge", self.trs("合并 / 提取 / 旋转", "Merge / extract / rotate")),
                ("split", self.trs("按固定页数拆分", "Split every N pages")),
                (
                    "split_bookmarks",
                    self.trs("按一级书签拆分", "Split by root bookmarks"),
                ),
                ("interleave", self.trs("逐页交替合并", "Interleave files")),
                (
                    "scans",
                    self.trs(
                        "双面扫描（反面逆序）", "Two-sided scans (backs reversed)"
                    ),
                ),
                (
                    "compress",
                    self.trs(
                        "无损压缩与字体子集", "Lossless compression and font subsets"
                    ),
                ),
                ("ocr", self.trs("添加 OCR 文字层", "Add OCR text layer")),
            ],
            "merge",
        )
        form.addRow(self.trs("操作", "Operation"), operation)
        paths = QListWidget()
        paths.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        paths.setMinimumHeight(93)
        form.addRow(
            self.trs("输入文件（拖动排序）", "Sources (drag to reorder)"), paths
        )

        def add():
            names, _ = QFileDialog.getOpenFileNames(
                dialog, self.trs("选择文件", "Choose files"), "", "PDF (*.pdf)"
            )
            paths.addItems(names)

        controls = row()
        controls.addWidget(self.button(self.trs("添加 PDF", "Add PDF"), add))
        controls.addWidget(
            self.button(
                self.trs("移除所选", "Remove selected"),
                lambda: (
                    paths.takeItem(paths.currentRow())
                    if paths.currentRow() >= 0
                    else None
                ),
            )
        )
        form.addRow(controls)
        spec = QLineEdit("all")
        form.addRow(self.trs("页码序列", "Page sequence"), spec)
        password = QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow(self.trs("打开密码（如有）", "Open password (if any)"), password)
        rotate = self.combo([(a, f"{a}°") for a in (0, 90, 180, 270)], 0)
        form.addRow(self.trs("顺时针旋转", "Rotate clockwise"), rotate)
        blank = QCheckBox(
            self.trs("识别并跳过近似空白页面", "Detect and skip near-blank pages")
        )
        form.addRow(blank)
        language = QLineEdit("eng")
        language.setToolTip("eng · chi_sim · eng+chi_sim")
        form.addRow(self.trs("OCR 语言", "OCR languages"), language)
        data = QLineEdit(os.environ.get("TESSDATA_PREFIX", ""))
        data.setPlaceholderText(
            self.trs(
                "自动检测或输入 tessdata 文件夹",
                "Auto-detect or enter a tessdata directory",
            )
        )
        form.addRow("Tesseract", data)
        details = QGroupBox(self.trs("高级 PDF 选项", "Advanced PDF options"))
        details.setCheckable(True)
        details.setChecked(False)
        panel = QWidget()
        detailed_layout = column(details)
        detailed_layout.addWidget(panel)
        f = self.form(column(panel))
        split_size = self.number(1, 1, 5000, 0)
        pw = QLineEdit()
        pw.setEchoMode(QLineEdit.EchoMode.Password)
        title = QLineEdit()
        author = QLineEdit()
        trim = self.number(-1.0, -1, 25)
        flatten = QCheckBox(
            self.trs("扁平化注释及表单", "Flatten annotations and forms")
        )
        for zh, en, field in (
            ("每组页数", "Pages per file", split_size),
            ("输出打开密码", "Output open password", pw),
            ("元数据标题", "Metadata title", title),
            ("作者", "Author", author),
            ("裁白边留量 / mm（-1 关闭）", "White trim margin / mm (-1 off)", trim),
        ):
            f.addRow(self.trs(zh, en), field)
        f.addRow(flatten)
        details.toggled.connect(panel.setVisible)
        panel.hide()
        layout.addWidget(details)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec() or not paths.count():
            return
        output = self.output_path("Print Studio", ["PDF (*.pdf)"])
        if not output:
            return
        if output.suffix.lower() != ".pdf":
            output = output.with_suffix(".pdf")
        allow_replace = output.exists() and not operation.currentData().startswith(
            "split"
        )
        if allow_replace and not self.confirm(
            self.trs("覆盖已有 PDF？", "Replace the existing PDF?")
        ):
            return
        filenames = [paths.item(i).text() for i in range(paths.count())]
        params = {
            "operation": operation.currentData(),
            "spec": spec.text(),
            "password": password.text(),
            "rotate": rotate.currentData(),
            "overwrite": allow_replace,
            "language": language.text(),
            "tessdata": data.text() or None,
            "skip_blank": blank.isChecked(),
            "chunk_size": split_size.value(),
            "output_password": pw.text(),
            "metadata": {
                key: control.text()
                for key, control in (("title", title), ("author", author))
                if control.text()
            },
            "trim_mm": trim.value() if trim.value() >= 0 else None,
            "flatten": flatten.isChecked(),
        }
        self.run_job(
            lambda check, progress: process(
                filenames, output, **params, check=check, progress=progress
            ),
            lambda targets: self.message(
                self.trs(f"已输出 {len(targets)} 个 PDF", f"Wrote {len(targets)} PDFs")
            ),
            self.trs("正在处理 PDF…", "Processing PDF…"),
        )

    def page_marks(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(
            self.trs("页眉、页脚和水印", "Headers, footers and watermarks")
        )
        layout = column(dialog, (18, 16, 18, 16))
        form = self.form(layout)
        selection = QLineEdit("all")
        selection.setToolTip("all · odd · even · 1-6,8")
        form.addRow(self.trs("页面范围", "Page sequence"), selection)
        header = QLineEdit()
        footer = QLineEdit("{page} / {pages}")
        watermark = QLineEdit()
        form.addRow(self.trs("页眉文字", "Header"), header)
        form.addRow(self.trs("页脚文字", "Footer"), footer)
        form.addRow(self.trs("水印文字", "Watermark"), watermark)
        angle = self.number(-30, -180, 180)
        opacity = self.number(0.16, 0.01, 1)
        font = self.number(10, 4, 100, 0, "pt")
        offset = self.number(4, 0, 1000, 2, "mm")
        form.addRow(self.trs("水印角度", "Watermark angle"), angle)
        form.addRow(self.trs("水印不透明度", "Watermark opacity"), opacity)
        form.addRow(self.trs("页眉页脚字号", "Header/footer size"), font)
        form.addRow(self.trs("距离纸边", "Distance from paper edge"), offset)
        hint = label(
            self.trs(
                "文字可使用 {page}、{pages}。标记将添加为可编辑元素。",
                "Use {page} and {pages}. Marks are added as editable elements.",
            ),
            "quiet",
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.dialog_buttons(dialog, layout)
        if not dialog.exec() or not any(
            field.text() for field in (header, footer, watermark)
        ):
            return
        try:
            pages = list(
                dict.fromkeys(sequence(selection.text(), len(self.project.pages)))
            )
            if None in pages:
                raise ValueError(
                    self.trs("请指定实际页面", "Choose actual project pages")
                )
        except ValueError as error:
            self.error(error)
            return
        self.mark()
        for index in pages:
            page = self.project.pages[index]
            x, _, width, _ = page.area
            box = min(2 + font.value() * 25.4 / 72 * 1.65, page.height / 4)
            edge = min(offset.value(), page.height / 2 - box)
            for y, content in (
                (edge, header.text()),
                (page.height - edge - box, footer.text()),
            ):
                if content:
                    page.elements.append(
                        Element(
                            "text",
                            x,
                            y,
                            width,
                            box,
                            text=content,
                            font_size=font.value(),
                            align="center",
                        )
                    )
            if watermark.text():
                height = min(page.height / 5, 29)
                page.elements.append(
                    Element(
                        "text",
                        x,
                        (page.height - height) / 2,
                        width,
                        height,
                        text=watermark.text(),
                        font_size=37,
                        rotation=angle.value(),
                        opacity=opacity.value(),
                        align="center",
                        fill="#30435f",
                        font="bold",
                    )
                )
        self.refresh()

    def poster_map(self):
        rendered = self.page
        element = next(
            (
                value
                for value in rendered.elements
                if value.kind == "asset" and value.crop
            ),
            None,
        )
        if (
            not rendered.name.startswith("R")
            or " · C" not in rendered.name
            or not element
        ):
            self.message(
                self.trs("请先打开一页海报分片", "Open a generated poster tile first")
            )
            return
        candidates = [
            (
                page.name,
                next(
                    (
                        value
                        for value in page.elements
                        if value.asset == element.asset and value.crop
                    ),
                    None,
                ),
            )
            for page in self.project.pages
            if page.name.startswith("R") and " · C" in page.name
        ]
        l, t, r, b = element.crop
        w, h = element.w / (r - l), element.h / (b - t)
        model = Page(
            w,
            h,
            (0, 0, 0, 0),
            elements=[Element("asset", 0, 0, w, h, asset=element.asset, fit="stretch")],
        )
        for name, tile in candidates:
            if tile is None:
                continue
            l, t, r, b = tile.crop
            if abs(tile.w / (r - l) - w) > 0.1 or abs(tile.h / (b - t) - h) > 0.1:
                continue
            bx, by, bw, bh = l * w, t * h, (r - l) * w, (b - t) * h
            model.elements.append(
                Element(
                    "rect",
                    bx,
                    by,
                    bw,
                    bh,
                    stroke="#406ee4",
                    line=max(w, h) / 650,
                )
            )
            size = min(w, h) / 30
            model.elements.append(
                Element(
                    "rect",
                    bx + size / 2,
                    by + size / 2,
                    size * 3.6,
                    size,
                    fill="#eef3ff",
                )
            )
            model.elements.append(
                Element(
                    "text",
                    bx + size * 0.7,
                    by + size / 2,
                    size * 3.35,
                    size,
                    text=name,
                    font_size=size * 1.6,
                    fill="#203d80",
                )
            )
        project = copy.deepcopy(Project([model], self.project.assets))
        resolution = max(4, min(220, round(22_000 / max(w, h))))

        def show(data):
            dialog = QDialog(self)
            dialog.setWindowTitle(self.trs("海报拼接总览", "Poster assembly map"))
            layout = column(dialog, (16, 14, 16, 16))
            layout.addWidget(label(f"{w:g} × {h:g} mm", "section"))
            sample = label("")
            picture = QPixmap()
            picture.loadFromData(data)
            sample.setPixmap(
                picture.scaled(
                    800,
                    600,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            layout.addWidget(sample)
            layout.addWidget(self.button(self.trs("关闭", "Close"), dialog.accept))
            dialog.exec()

        self.run_job(
            lambda check, progress: preview(project, 0, resolution),
            show,
            self.trs("正在生成海报总览…", "Rendering poster map…"),
        )
