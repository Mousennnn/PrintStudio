"""Nonmodal settings window built from the application's preference schema."""

import platform
from datetime import date
from importlib import metadata

import PySide6
from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QKeySequenceEdit,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QWidget,
)

from . import __version__, printing
from .environment_view import EnvironmentView
from .settings import FIELDS
from .shortcuts import PORTABLE, conflicts, current, sequence
from .ui_parts import column, label, row, widget

CATEGORIES = {
    "general": ("通用", "General"),
    "appearance": ("外观", "Appearance"),
    "language": ("语言", "Language"),
    "shortcuts": ("快捷键", "Shortcuts"),
    "workspace": ("文件与工作区", "Files & Workspace"),
    "output": ("导入与导出", "Import & Export"),
    "printing": ("打印", "Printing"),
    "advanced": ("性能与高级", "Performance & Advanced"),
    "environment": ("环境与依赖", "Environment & Dependencies"),
    "about": ("关于 Print Studio", "About Print Studio"),
}

OPTIONS = {
    "contain": ("等比例适应", "Fit proportionally"),
    "cover": ("填满并裁切", "Fill and crop"),
    "stretch": ("拉伸至框", "Stretch to frame"),
    "system": ("跟随系统", "Follow system"),
    "zh": ("简体中文", "简体中文"),
    "light": ("浅色", "Light"),
    "dark": ("深色", "Dark"),
    "blue": ("蓝色", "Blue"),
    "teal": ("青色", "Teal"),
    "violet": ("紫色", "Violet"),
    "compact": ("紧凑", "Compact"),
    "standard": ("标准", "Standard"),
    "comfortable": ("宽松", "Comfortable"),
    "blank": ("新建空白项目", "New blank project"),
    "last": ("恢复上次打开的项目", "Restore previously open projects"),
    "example": ("打开示例", "Open example"),
    "manual": ("从文件菜单恢复", "Recover from File menu"),
    "latest": ("启动时恢复最新快照", "Recover latest snapshot on startup"),
    "fixed": ("固定版式素材", "Fixed-layout source"),
    "editable": ("可编辑文档", "Editable document"),
    "project": ("使用项目页面", "Use project pages"),
    "portrait": ("纵向", "Portrait"),
    "landscape": ("横向", "Landscape"),
    "driver": ("打印机默认值", "Printer default"),
    "color": ("彩色", "Color"),
    "gray": ("灰度", "Grayscale"),
    "default": ("项目或打印机默认值", "Project or printer default"),
    "single": ("单面", "Single sided"),
    "long": ("长边翻转", "Long-edge duplex"),
    "short": ("短边翻转", "Short-edge duplex"),
    "debug": ("调试", "Debug"),
    "info": ("信息", "Info"),
    "warning": ("警告", "Warning"),
    "error": ("错误", "Error"),
}

LABELS = {
    "general/startup": ("启动时打开", "Open on startup"),
    "general/startup_tips": ("显示启动提示", "Show startup tips"),
    "general/work_directory": ("默认工作目录", "Default working folder"),
    "general/recent_limit": ("最近项目上限", "Recent project limit"),
    "general/window_width": ("默认窗口宽度", "Default window width"),
    "general/window_height": ("默认窗口高度", "Default window height"),
    "general/remember_window": (
        "记住窗口和分栏位置",
        "Remember window and panel positions",
    ),
    "general/confirm_close": ("退出前确认", "Confirm before quitting"),
    "theme": ("界面主题", "Interface theme"),
    "appearance/accent": ("强调色", "Accent color"),
    "appearance/scale": ("界面缩放 (%)", "Interface scale (%)"),
    "appearance/density": ("控件密度", "Control density"),
    "appearance/font": ("界面字体", "Interface font"),
    "appearance/font_size": ("基础字号 (px)", "Base font size (px)"),
    "appearance/animations": ("启用界面动画", "Enable interface animations"),
    "language": ("显示语言", "Display language"),
    "workspace/smart_snap": ("智能吸附", "Smart snapping"),
    "workspace/import_directory": ("默认导入目录", "Default import folder"),
    "workspace/export_directory": ("默认导出目录", "Default export folder"),
    "workspace/temp_directory": ("临时文件目录", "Temporary files folder"),
    "workspace/autosave": ("自动保存恢复快照", "Save recovery snapshots automatically"),
    "workspace/autosave_seconds": ("自动保存间隔（秒）", "Autosave interval (seconds)"),
    "workspace/recovery": ("自动恢复策略", "Recovery policy"),
    "output/image_fit": ("图片放置方式", "Image placement"),
    "output/document_import": (
        "支持的单个文档默认导入方式",
        "Default for one supported document",
    ),
    "output/paper": ("新项目纸张", "Paper for new projects"),
    "output/format": ("默认导出格式", "Default export format"),
    "output/dpi": ("导出图像分辨率 (DPI)", "Export image resolution (DPI)"),
    "output/quality": ("有损导出质量 (%)", "Lossy output quality (%)"),
    "output/confirm_overwrite": (
        "覆盖导出文件前确认",
        "Confirm before replacing output files",
    ),
    "printing/printer": ("默认打印机", "Default printer"),
    "printing/paper": ("默认纸张", "Default paper"),
    "printing/orientation": ("默认纸张方向", "Default orientation"),
    "printing/color": ("色彩模式", "Color mode"),
    "printing/dpi": ("打印质量 (DPI)", "Print quality (DPI)"),
    "printing/duplex": ("双面方式", "Duplex mode"),
    "printing/copies": ("默认份数", "Default copies"),
    "printing/preview": (
        "提交前预览打印版面",
        "Preview print layout before submission",
    ),
    "advanced/cache_memory": ("缩略图内存上限 (MiB)", "Thumbnail memory limit (MiB)"),
    "advanced/cache_disk": ("缩略图磁盘上限 (MiB)", "Thumbnail disk limit (MiB)"),
    "advanced/log_level": ("诊断日志级别", "Diagnostic log level"),
}

HELP = {
    "general": (
        "记住窗口位置时，下次启动优先使用上次保存的尺寸。",
        "Saved window geometry takes precedence over the default size.",
    ),
    "workspace": (
        "自动保存生成独立的恢复快照。清理缩略图可释放空间。",
        "Autosave writes separate recovery snapshots. Clearing thumbnails frees disk space.",
    ),
    "output": (
        "分辨率为 0 时使用项目页面设置。多文件导入继续使用固定版式素材流程。",
        "A resolution of 0 uses the project page setting. Multiple documents use fixed-layout source import.",
    ),
    "printing": (
        "指定纸张或方向会等比例缩放内容并居中。分辨率为 0 时使用打印机默认质量。",
        "Choosing paper or orientation scales the content to fit and centers it. A resolution of 0 uses the driver default.",
    ),
    "advanced": (
        "缓存上限设为 0 可关闭对应缓存。PDF 渲染沿用串行处理。",
        "Set a cache limit to 0 to disable it. PDF rendering uses serial processing.",
    ),
}


class SettingsCenter(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowFlag(Qt.WindowType.Window, True)
        self.window = window
        self.trs = window.trs
        self.setMinimumSize(755, 540)
        self.resize(1000, 680)
        self.environment = EnvironmentView(window)
        self.active = "general"
        self.rebuild()

    def rebuild(self):
        t = self.trs
        self.setWindowTitle(t("Print Studio 设置", "Print Studio Settings"))
        self.setWindowIcon(self.window.windowIcon())
        if self.layout() is None:
            self.root = column(self, spacing=0)
        if hasattr(self, "frame"):
            self.environment.setParent(self)
            self.root.removeWidget(self.frame)
            self.frame.hide()
            self.frame.deleteLater()
        self.fields, self.results, self.bindings, self.pages = {}, [], {}, {}
        self.frame = QWidget()
        self.root.addWidget(self.frame)
        layout = column(self.frame, spacing=0)
        header = widget("header")
        top = row(header, (20, 14, 20, 14))
        top.addWidget(label(t("设置中心", "Settings Center"), "title"), 1)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            t("搜索设置和快捷键", "Search settings and shortcuts")
        )
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(270)
        top.addWidget(self.search)
        layout.addWidget(header)

        content = row(margins=(16, 12, 16, 12), spacing=16)
        self.nav = QListWidget()
        self.nav.setObjectName("settingsNav")
        self.nav.setFixedWidth(
            max(
                205,
                max(
                    self.nav.fontMetrics().horizontalAdvance(t(*names)) + 25
                    for names in CATEGORIES.values()
                ),
            )
        )
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setAccessibleName(t("设置分类", "Settings categories"))
        for key, names in CATEGORIES.items():
            self.nav.addItem(t(*names))
            for keyword in names:
                if keyword:
                    self.results.append((names, key, None, keyword))
        content.addWidget(self.nav)
        self.stack = QStackedWidget()
        content.addWidget(self.stack, 1)
        layout.addLayout(content, 1)

        for key, names in CATEGORIES.items():
            page = widget("settingsPage")
            body = column(page, (18, 12, 18, 18), 11)
            body.addWidget(label(t(*names), "title"))
            if key in HELP:
                self.paragraph(body, *HELP[key])
            if key == "environment":
                body.addWidget(self.environment, 1)
                self.environment.update_text()
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.pages[key] = page
            if key == "shortcuts":
                self.shortcut_page(body)
            elif key == "about":
                self.about_page(body)
            elif key != "environment":
                form = self.window.form(body)
                for field in LABELS:
                    if field.partition("/")[0] == key or (
                        field == key == "language"
                        or key == "appearance"
                        and field == "theme"
                    ):
                        self.add_field(form, key, field)
                self.page_actions(key, body)
            if key != "environment":
                body.addStretch()

        self.search_results = QListWidget()
        self.search_results.setAccessibleName(t("搜索结果", "Search results"))
        self.stack.addWidget(self.search_results)
        self.nav.currentRowChanged.connect(self.navigate)
        self.search.textChanged.connect(self.find)
        self.search.returnPressed.connect(self.open_first_result)
        self.search_results.itemActivated.connect(self.open_result)
        footer = widget("bottom")
        actions = row(footer, (16, 10, 16, 10))
        self.reset_button = self.window.button(
            t("恢复默认设置…", "Restore defaults…"), self.reset
        )
        actions.addWidget(self.reset_button)
        self.status = label("", "quiet")
        self.status.setWordWrap(True)
        actions.addWidget(self.status, 1)
        self.apply_button = self.window.button(
            t("应用", "Apply"), self.apply, primary=True
        )
        actions.addWidget(self.apply_button)
        actions.addWidget(self.window.button(t("关闭", "Close"), self.close))
        layout.addWidget(footer)
        self.open_page(self.active)

    def paragraph(self, layout, zh, en):
        item = label(self.trs(zh, en), "quiet")
        item.setWordWrap(True)
        item.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(item)

    def add_field(self, form, category, key):
        t = self.trs
        field = FIELDS[key]
        value = self.window.settings.get(key)
        focus = None
        if key in {"appearance/font", "printing/printer"}:
            items = (
                QFontDatabase.families()
                if key == "appearance/font"
                else [printer.printerName() for printer in printing.printers()]
            )
            values = [("", t("系统默认", "System default"))] + [
                (item, item) for item in items
            ]
            if value and value not in items:
                values.append((value, value))
            control = self.window.combo(values, value)
        elif field.choices:
            control = self.window.combo(
                [(v, t(*OPTIONS.get(v, (v, v)))) for v in field.choices], value
            )
        elif isinstance(field.default, bool):
            control = QCheckBox()
            control.setChecked(value)
        elif isinstance(field.default, int):
            control = QSpinBox()
            control.setRange(field.minimum, field.maximum)
            control.setValue(value)
            control.setKeyboardTracking(False)
        else:
            control = QLineEdit(value)
            control.setClearButtonEnabled(True)
            holder = QWidget()
            horizontal = row(holder)
            horizontal.addWidget(control, 1)
            horizontal.addWidget(
                self.window.button(t("浏览…", "Browse…"), lambda: self.browse(control))
            )
            focus = holder
        text = t(*LABELS[key])
        if field.restart:
            text += t("（下次启动）", " (next launch)")
        control.setAccessibleName(text)
        form.addRow(text, focus or control)
        self.fields[key] = control
        words = " ".join(
            [
                key,
                *LABELS[key],
                *(entry for v in field.choices for entry in OPTIONS.get(v, (v,))),
            ]
        )
        self.results.append((LABELS[key], category, control, words))

    def browse(self, control):
        path = QFileDialog.getExistingDirectory(
            self, self.trs("选择目录", "Choose folder"), control.text()
        )
        if path:
            control.setText(path)

    def page_actions(self, key, body):
        t = self.trs
        actions = {
            "general": (
                (("备份设置…", "Back up settings…"), self.window.backup_preferences),
                (("从备份恢复…", "Restore backup…"), self.window.import_preferences),
                (("重置窗口布局", "Reset window layout"), self.window.reset_workspace),
            ),
            "workspace": (
                (("查看最近项目…", "View recent projects…"), self.window.recent),
                (("清除最近项目", "Clear recent projects"), self.clear_recent),
                (("恢复自动保存…", "Recover autosave…"), self.window.recover),
                (("缓存管理…", "Manage cache…"), self.window.cache_dialog),
            ),
            "advanced": (
                (
                    ("打开环境诊断", "Open environment diagnostics"),
                    lambda: self.open_page("environment"),
                ),
            ),
        }
        if key in actions:
            tools = row()
            for name, callback in actions[key]:
                tools.addWidget(self.window.button(t(*name), callback))
            tools.addStretch()
            body.addLayout(tools)

    def clear_recent(self):
        if self.window.confirm(
            self.trs("清除最近项目记录？", "Clear recent project history?")
        ):
            self.window.preferences.remove("recent")
            self.window.preferences.sync()
            self.status.setText(self.trs("已清除最近项目", "Recent projects cleared"))

    def shortcut_page(self, body):
        t = self.trs
        self.paragraph(
            body,
            "选择快捷键输入框后按下组合键。应用后立即生效。",
            "Focus a shortcut field and press the key combination. Apply to activate the new binding.",
        )
        body.addWidget(
            self.window.button(
                t("恢复全部快捷键", "Reset all shortcuts"), self.reset_shortcuts
            ),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )
        group = None
        for spec in self.window.shortcuts.values():
            if spec.group != group:
                group = spec.group
                body.addWidget(label(t(*group), "section"))
                form = self.window.form(body)
            holder = QWidget()
            buttons = row(holder)
            editor = QKeySequenceEdit(sequence(current(self.window.preferences, spec)))
            editor.setAccessibleName(t(*spec.name))
            buttons.addWidget(editor, 1)
            buttons.addWidget(self.window.button(t("清除", "Clear"), editor.clear))
            buttons.addWidget(
                self.window.button(
                    t("默认", "Default"),
                    lambda editor=editor, spec=spec: editor.setKeySequence(
                        sequence(spec.default)
                    ),
                )
            )
            form.addRow(t(*spec.name), holder)
            self.bindings[spec.key] = editor
            self.results.append(
                (
                    spec.name,
                    "shortcuts",
                    editor,
                    " ".join((*group, *spec.name, spec.default)),
                )
            )

    def reset_shortcuts(self):
        if self.window.confirm(
            self.trs("恢复所有默认快捷键？", "Restore all default shortcuts?")
        ):
            for key, spec in self.window.shortcuts.items():
                self.bindings[key].setKeySequence(sequence(spec.default))

    def about_page(self, body):
        t = self.trs
        mark = label("")
        mark.setPixmap(self.window.glyph("logo").pixmap(38, 38))
        body.addWidget(mark)
        body.addWidget(label("Print Studio", "brand"))
        self.paragraph(
            body,
            "Print Studio 是一款面向日常打印、文档处理与数字内容排版的桌面工作站软件。通过统一的工作空间，将图片处理、文档导入、页面排版、矢量内容编辑及打印输出等功能整合在一起，致力于提供高效、灵活且可靠的桌面创作与打印体验。",
            "Print Studio is a desktop workstation for everyday printing, document processing, and digital layout. It brings image processing, document import, page layout, vector editing, and print output into one workspace.",
        )
        form = self.window.form(body)
        release = (
            t("候选版本", "Release Candidate")
            if "rc" in __version__.lower()
            else t("发行版", "Release")
        )
        for name, value in (
            (t("作者", "Author"), "もうせんんんん"),
            (t("版本", "Version"), __version__),
            (t("开发阶段", "Release stage"), release),
            (t("技术架构", "Architecture"), "Python / PySide6"),
            (t("目标平台", "Target platforms"), "macOS / Windows"),
            (t("运行系统", "Running on"), platform.platform()),
            ("Python", platform.python_version()),
            ("Qt / PySide6", f"{qVersion()} / {PySide6.__version__}"),
            (t("源码许可证", "Source license"), "AGPL-3.0-or-later"),
        ):
            field = label(value)
            field.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            form.addRow(name, field)
        self.paragraph(
            body,
            f"Copyright © {date.today().year} もうせんんんん.",
            f"Copyright © {date.today().year} もうせんんんん.",
        )
        body.addWidget(
            self.window.button(
                t("第三方组件与许可证…", "Third-party components and licenses…"),
                self.licenses,
            ),
            alignment=Qt.AlignmentFlag.AlignLeft,
        )

    def licenses(self):
        from .environment import OPTIONAL, REQUIRED
        from packaging.requirements import Requirement

        t = self.trs
        lines = []
        for spec, _, _, _ in (*REQUIRED, *OPTIONAL):
            name = Requirement(spec).name
            try:
                dist = metadata.metadata(name)
            except metadata.PackageNotFoundError:
                continue
            license_name = dist.get("License-Expression") or dist.get("License")
            if not license_name:
                license_name = ", ".join(
                    item.rsplit(" :: ", 1)[-1]
                    for item in dist.get_all("Classifier", ())
                    if item.startswith("License ::")
                )
            lines.append(
                f"{name} {dist['Version']}\n{license_name or t('组件元数据未声明', 'Undeclared in package metadata')}"
            )
        self.window.popup_text(
            t("第三方组件与许可证", "Third-party components and licenses"),
            "\n\n".join(lines),
        )

    def navigate(self, index):
        if index < 0:
            return
        self.active = tuple(CATEGORIES)[index]
        self.stack.setCurrentIndex(index)
        editable = self.active not in {"environment", "about"}
        self.reset_button.setVisible(editable)
        self.apply_button.setVisible(editable)
        if (
            self.active == "environment"
            and self.environment.data is None
            and self.environment.job is None
        ):
            self.environment.scan()

    def open_page(self, key):
        self.search.clear()
        index = tuple(CATEGORIES).index(key)
        self.nav.setCurrentRow(index)
        self.navigate(index)

    def find(self, text):
        terms = text.casefold().split()
        if not terms:
            self.navigate(self.nav.currentRow())
            return
        self.search_results.clear()
        self.matched = []
        seen = set()
        for names, category, control, words in self.results:
            haystack = " ".join((*CATEGORIES[category], *names, words)).casefold()
            if (
                all(term in haystack for term in terms)
                and (category, names) not in seen
            ):
                item = QListWidgetItem(
                    f"{self.trs(*names)}  ·  {self.trs(*CATEGORIES[category])}"
                    if control
                    else self.trs(*names)
                )
                item.setData(Qt.ItemDataRole.UserRole, len(self.matched))
                self.matched.append((category, control))
                self.search_results.addItem(item)
                seen.add((category, names))
        if not self.search_results.count():
            item = QListWidgetItem(self.trs("没有匹配的设置", "No matching settings"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.search_results.addItem(item)
        self.stack.setCurrentWidget(self.search_results)

    def open_first_result(self):
        if self.stack.currentWidget() is self.search_results:
            self.open_result(self.search_results.item(0))

    def open_result(self, item):
        data = item.data(Qt.ItemDataRole.UserRole) if item else None
        if data is not None:
            category, control = self.matched[data]
            self.open_page(category)
            if control:
                self.stack.currentWidget().ensureWidgetVisible(control)
                control.setFocus()

    def reset(self):
        t = self.trs
        if not self.window.confirm(
            t(
                "将设置中心的选项和快捷键恢复为默认值？",
                "Restore settings and shortcuts to defaults?",
            )
        ):
            return
        self.commit(
            {key: entry.default for key, entry in FIELDS.items()},
            {key: spec.default for key, spec in self.window.shortcuts.items()},
        )

    def apply(self):
        values = {}
        for key, control in self.fields.items():
            if isinstance(control, QCheckBox):
                value = control.isChecked()
            elif isinstance(control, QSpinBox):
                value = control.value()
            elif isinstance(control, QLineEdit):
                value = control.text().strip()
            else:
                value = control.currentData()
            values[key] = value
        bindings = {
            key: editor.keySequence().toString(PORTABLE)
            for key, editor in self.bindings.items()
        }
        self.commit(values, bindings)

    def commit(self, values, bindings):
        t = self.trs
        if self.window.task:
            self.status.setText(
                t(
                    "请等待当前项目任务完成",
                    "Wait for the current project task to finish",
                )
            )
            return
        if problem := conflicts(bindings):
            first, second = (t(*self.window.shortcuts[key].name) for key in problem)
            self.open_page("shortcuts")
            self.stack.currentWidget().ensureWidgetVisible(self.bindings[problem[0]])
            self.status.setText(
                t(
                    f"快捷键冲突：{first} 与 {second}",
                    f"Shortcut conflict between {first} and {second}",
                )
            )
            return
        changed = {
            key: value
            for key, value in values.items()
            if value != self.window.settings.get(key)
        }
        try:
            self.window.apply_preferences(changed, bindings)
        except (OSError, ValueError) as error:
            self.status.setText(str(error))
            return
        self.rebuild()
        self.status.setText(
            self.trs(
                "已保存。标记的设置将在下次启动时生效。",
                "Saved. Marked settings take effect on next launch.",
            )
            if any(FIELDS[key].restart for key in changed)
            else self.trs("设置已保存", "Settings saved")
        )
