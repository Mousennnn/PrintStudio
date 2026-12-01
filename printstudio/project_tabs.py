"""Independent project sessions within the existing three-panel window."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from PySide6.QtWidgets import QTabBar, QWidget

from .model import Project, uid
from .ui_parts import row

_FIELDS = (
    "project",
    "path",
    "index",
    "dirty",
    "recovery_pending",
    "undo_history",
    "redo_history",
    "selected",
    "mode",
    "view_mode",
    "units",
    "snap",
    "recovery",
)


@dataclass
class DocumentTab:
    recovery: object
    id: str = field(default_factory=uid)
    project: Project = field(default_factory=Project)
    path: object = None
    index: int = 0
    dirty: bool = False
    recovery_pending: bool = False
    undo_history: list = field(default_factory=list)
    redo_history: list = field(default_factory=list)
    selected: list = field(default_factory=list)
    mode: str = "edit"
    view_mode: str = "normal"
    units: str = "mm"
    snap: int = 0


class ProjectTabs:
    def initialize_tabs(self):
        self.clipboard_assets = {}
        tab = DocumentTab(
            self.recovery,
            project=self.project,
            undo_history=self.undo_history,
            redo_history=self.redo_history,
        )
        self.tabs = {tab.id: tab}
        self.tab_id = tab.id

    def build_tabs(self, layout):
        self.tab_band = QWidget()
        self.tab_band.setObjectName("projectTabBand")
        strip = row(self.tab_band, (12, 3, 12, 3))
        self.tab_bar = QTabBar()
        self.tab_bar.setObjectName("projectTabs")
        self.tab_bar.setMovable(True)
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setUsesScrollButtons(True)
        strip.addWidget(self.tab_bar, 1)
        strip.addWidget(
            self.button(
                "+", self.new_tab, tip=self.trs("新项目标签", "New project tab")
            )
        )
        layout.addWidget(self.tab_band)
        self.reload_tabs()
        self.tab_bar.currentChanged.connect(self.switch_tab)
        self.tab_bar.tabCloseRequested.connect(self.close_tab)
        self.tab_bar.tabMoved.connect(self.tab_order)

    def tab_title(self, tab):
        name = tab.path.name if tab.path else tab.project.title
        if not tab.path and name == "Print Studio":
            name = self.trs("未命名", "Untitled")
        return name + (" *" if tab.dirty else "")

    def hold_tab(self):
        active = self.tabs[self.tab_id]
        for name in _FIELDS:
            setattr(active, name, getattr(self, name))
        return active

    def reload_tabs(self):
        self.tab_bar.blockSignals(True)
        while self.tab_bar.count():
            self.tab_bar.removeTab(0)
        for key, tab in self.tabs.items():
            index = self.tab_bar.addTab(self.tab_title(tab))
            self.tab_bar.setTabData(index, key)
            if key == self.tab_id:
                self.tab_bar.setCurrentIndex(index)
        self.tab_bar.blockSignals(False)
        self.tab_band.setVisible(self.tab_bar.count() > 1)

    def tab_index(self, key):
        for index in range(self.tab_bar.count()):
            if self.tab_bar.tabData(index) == key:
                return index
        return -1

    def update_tab_title(self):
        tab = self.hold_tab()
        index = self.tab_index(tab.id)
        if index >= 0:
            self.tab_bar.setTabText(index, self.tab_title(tab))

    def new_tab(self):
        if self.task:
            self.message(self.trs("请先完成当前任务", "Finish the current task first"))
            return
        self.hold_tab()
        recovery = self.state_dir / "recoveries" / f"{uid()}.printstudio"
        tab = DocumentTab(recovery, project=self.blank_project())
        self.tabs[tab.id] = tab
        index = self.tab_bar.addTab(self.tab_title(tab))
        self.tab_bar.setTabData(index, tab.id)
        self.tab_band.show()
        self.tab_bar.setCurrentIndex(index)

    def switch_tab(self, index):
        key = self.tab_bar.tabData(index)
        if not key or key == self.tab_id or key not in self.tabs:
            return
        if self.task:
            self.tab_bar.blockSignals(True)
            self.tab_bar.setCurrentIndex(self.tab_index(self.tab_id))
            self.tab_bar.blockSignals(False)
            self.message(
                self.trs(
                    "此任务完成后可切换项目",
                    "You can switch projects when this task finishes",
                )
            )
            return
        self.hold_tab()
        tab = self.tabs[key]
        self.tab_id = key
        for name in _FIELDS:
            setattr(self, name, getattr(tab, name))
        self.preview_serial += 1
        self.nav.setCurrentRow(self.tool_keys().index(self.mode))
        self.tool_properties()
        self.refresh(assets=True, reset=True)

    def close_tab(self, index):
        if self.task:
            return
        key = self.tab_bar.tabData(index)
        if key == self.tab_id:
            self.hold_tab()
        tab = self.tabs[key]
        if tab.dirty and not self.confirm(
            self.trs(
                f"关闭「{self.tab_title(tab)}」并放弃未保存的更改？",
                f"Close {self.tab_title(tab)} and discard unsaved changes?",
            )
        ):
            return
        if self.tab_bar.count() == 1:
            self.set_project(self.blank_project())
            return
        if key == self.tab_id:
            self.tab_bar.setCurrentIndex(
                index + 1 if index + 1 < self.tab_bar.count() else index - 1
            )
        self.tab_bar.removeTab(index)
        del self.tabs[key]
        self.tab_band.setVisible(self.tab_bar.count() > 1)

    def tab_order(self, *_):
        self.tabs = {
            self.tab_bar.tabData(index): self.tabs[self.tab_bar.tabData(index)]
            for index in range(self.tab_bar.count())
        }

    def approve_window_close(self):
        self.hold_tab()
        dirty = [self.tab_title(tab) for tab in self.tabs.values() if tab.dirty]
        return not dirty or self.confirm(
            self.trs(
                "关闭工作台并放弃以下未保存项目？\n",
                "Close the workspace and discard changes to these projects?\n",
            )
            + "\n".join(dirty)
        )

    def autosave_tabs(self):
        if self.task:
            return
        self.hold_tab()
        from .storage import save

        for tab in self.tabs.values():
            if (
                not tab.dirty
                or not tab.recovery_pending
                or getattr(tab, "saving", False)
            ):
                continue
            tab.saving = True
            snapshot = copy.deepcopy(tab.project)
            path = tab.recovery

            def applied(_, tab=tab, snapshot=snapshot):
                tab.saving = False
                if tab.id == self.tab_id:
                    self.hold_tab()
                if snapshot.data() == tab.project.data():
                    tab.recovery_pending = False
                    if tab.id == self.tab_id:
                        self.recovery_pending = False

            def failure(error, tab=tab):
                tab.saving = False
                self.message(str(error))

            tab.save_job = self.run_job(
                lambda check, progress, snapshot=snapshot, path=path: save(
                    snapshot, path, overwrite=True, check=check
                ),
                applied,
                on_error=failure,
            )

    def other_tab_owns(self, path):
        return any(
            tab.id != self.tab_id and tab.path and tab.path.resolve() == path.resolve()
            for tab in self.tabs.values()
        )
