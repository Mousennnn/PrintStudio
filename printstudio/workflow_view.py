"""Interactive, typed, local workflow editor."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QInputDialog,
    QLineEdit,
    QPlainTextEdit,
    QSplitter,
    QWidget,
)

from .model import Project, uid
from .storage import atomic_target
from .ui_parts import column, label, row
from .workflow_graph import NODES, graph, portable_graph, read_position, run_graph

CAPTION = {
    "import": ("载入素材", "Import assets"),
    "project": ("打开项目", "Open project"),
    "branch": ("素材分支", "Filter branch"),
    "organize": ("整理素材", "Organize assets"),
    "generate": ("生成纸张", "Generate a sheet"),
    "manifest": ("写入校验清单", "Write checksum list"),
    "effects": ("图像处理", "Image effects"),
    "group": ("素材分组", "Group assets"),
    "layout": ("排版", "Layout"),
    "layout_each": ("逐组排版", "Layout each group"),
    "join": ("合并素材", "Join assets"),
    "append": ("追加排版文档", "Append documents"),
    "variables": ("合并变量", "Merge variables"),
    "export": ("导出文件", "Write output"),
}
PARAMS = {
    "import": {"paths": []},
    "project": {"path": ""},
    "branch": {"types": ["image"], "min_pixels": 0},
    "organize": {"order": "name", "dedupe": False},
    "generate": {"tool": "paper", "options": {}},
    "manifest": {"path": "checksums.json"},
    "effects": {"values": {"gray": True}},
    "group": {"by": "folder"},
    "layout": {"tool": "nup", "options": {}},
    "layout_each": {"tool": "contact", "options": {}},
    "variables": {"records": "", "page": 1, "empty": "error"},
    "export": {"path": "", "dpi": 300},
}


class NodeCard(QGraphicsRectItem):
    def __init__(self, model, title, dark, on_position):
        super().__init__(0, 0, 172, 73)
        self.node = model
        self.moved = on_position
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setBrush(QColor("#303744" if dark else "#ffffff"))
        self.setPen(QPen(QColor("#637491" if dark else "#a8b8cf"), 1))
        ink = QColor("#edf1fa" if dark else "#243750")
        heading = QGraphicsSimpleTextItem(title, self)
        heading.setBrush(ink)
        heading.setPos(12, 9)
        detail = QGraphicsSimpleTextItem(model["id"], self)
        detail.setBrush(ink)
        detail.setPos(12, 39)
        detail.setOpacity(0.72)
        self.setZValue(2)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            self.node["position"] = [round(self.x(), 1), round(self.y(), 1)]
            self.moved()
        return super().itemChange(change, value)


class WorkflowView:
    def workflow_canvas(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.trs("节点工作流", "Workflow graph"))
        dialog.resize(1030, 640)
        container = column(dialog, (16, 14, 16, 14))
        config = {"version": 1, "nodes": [], "base": str(Path.cwd())}
        saved = self.preferences.value("workflow/graph", "")
        if saved:
            config = json.loads(saved)
        controls = row()
        container.addLayout(controls)
        splitter = QSplitter()
        container.addWidget(splitter, 1)
        scene = QGraphicsScene(dialog)
        view = QGraphicsView(scene)
        view.setRenderHint(QPainter.RenderHint.Antialiasing)
        view.setBackgroundBrush(QColor("#232a34" if self.dark else "#ebf0f7"))
        view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        view.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        splitter.addWidget(view)
        panel = QWidget()
        side = column(panel, (12, 0, 0, 0))
        heading = label(self.trs("选择节点", "Select a node"), "title")
        side.addWidget(heading)
        identity = QLineEdit()
        identity.setReadOnly(True)
        side.addWidget(identity)
        settings = QPlainTextEdit()
        side.addWidget(settings, 1)
        ports = label("", "quiet")
        ports.setWordWrap(True)
        side.addWidget(ports)
        error = label("", "quiet")
        error.setWordWrap(True)
        side.addWidget(error)
        splitter.addWidget(panel)
        splitter.setSizes([730, 280])
        cards, lines = {}, []
        choice = []

        def update_edges():
            for item in lines:
                scene.removeItem(item)
            lines.clear()
            for card in cards.values():
                for link in card.node.get("inputs", {}).values():
                    upstream = link.split(".", 1)[0]
                    if upstream not in cards:
                        continue
                    start = cards[upstream].sceneBoundingRect()
                    end = card.sceneBoundingRect()
                    path = QPainterPath()
                    a, b = start.right(), end.left()
                    y1, y2 = start.center().y(), end.center().y()
                    path.moveTo(a, y1)
                    offset = max(35, abs(b - a) / 2)
                    path.cubicTo(a + offset, y1, b - offset, y2, b, y2)
                    lines.append(scene.addPath(path, QPen(QColor("#5c86d1"), 1.6)))

        def selected():
            return next(
                (item for item in scene.selectedItems() if isinstance(item, NodeCard)),
                None,
            )

        def details():
            card = selected()
            identity.setText(card.node["id"] if card else "")
            heading.setText(
                self.trs(*CAPTION[card.node["type"]])
                if card
                else self.trs("选择节点", "Select a node")
            )
            settings.setPlainText(
                json.dumps(card.node.get("params", {}), ensure_ascii=False, indent=2)
                if card
                else ""
            )
            plugs = card.node.get("inputs", {}) if card else {}
            outs = NODES[card.node["type"]][1] if card else {}
            ports.setText(
                "\n".join(
                    [
                        *(f"{key} ← {value}" for key, value in plugs.items()),
                        *(f"{key} → {value}" for key, value in outs.items()),
                    ]
                )
            )
            error.clear()

        scene.selectionChanged.connect(details)

        def rebuild(active=None):
            lines.clear()
            scene.clear()
            cards.clear()
            for i, node in enumerate(config["nodes"]):
                card = NodeCard(
                    node,
                    self.trs(*CAPTION[node["type"]]),
                    self.dark,
                    lambda: QTimer.singleShot(0, update_edges),
                )
                scene.addItem(card)
                coordinate = read_position(node) or [i % 3 * 215, i // 3 * 118]
                card.setPos(*coordinate)
                cards[node["id"]] = card
                if node["id"] == active:
                    card.setSelected(True)
            update_edges()
            scene.setSceneRect(scene.itemsBoundingRect().adjusted(-90, -80, 100, 120))
            details()

        def apply_settings():
            card = selected()
            if not card:
                return True
            try:
                info = json.loads(settings.toPlainText())
                if not isinstance(info, dict):
                    raise TypeError(
                        self.trs("参数应是 JSON 对象", "Enter a JSON object")
                    )
            except (ValueError, TypeError) as problem:
                error.setText(str(problem))
                return False
            card.node["params"] = info
            error.clear()
            return True

        def add():
            values = [self.trs(*CAPTION[key]) for key in NODES]
            value, ok = QInputDialog.getItem(
                dialog, self.trs("添加节点", "Add node"), "", values, editable=False
            )
            if ok:
                kind = list(NODES)[values.index(value)]
                key = f"{kind}-{uid()[:5]}"
                config["nodes"].append(
                    {
                        "id": key,
                        "type": kind,
                        "inputs": {},
                        "params": copy.deepcopy(PARAMS.get(kind, {})),
                    }
                )
                rebuild(key)

        def connect():
            card = selected()
            if card is None or not NODES[card.node["type"]][0]:
                error.setText(
                    self.trs("请选择有输入的节点", "Select a node with inputs")
                )
                return
            inputs = NODES[card.node["type"]][0]
            name, ok = QInputDialog.getItem(
                dialog,
                self.trs("选择输入端口", "Choose input port"),
                "",
                list(inputs),
                editable=False,
            )
            if not ok:
                return
            expected = inputs[name]
            options = [
                f"{node['id']}.{port}"
                for node in config["nodes"]
                if node is not card.node
                for port, kind in NODES[node["type"]][1].items()
                if kind == expected
            ]
            if not options:
                error.setText(
                    self.trs("没有匹配类型的输出", "No output of the required type")
                )
                return
            source, ok = QInputDialog.getItem(
                dialog,
                self.trs("选择上游输出", "Choose upstream output"),
                "",
                options,
                editable=False,
            )
            if ok and apply_settings():
                card.node.setdefault("inputs", {})[name] = source
                update_edges()
                details()

        def remove():
            card = selected()
            if not card:
                return
            key = card.node["id"]
            config["nodes"].remove(card.node)
            for node in config["nodes"]:
                node["inputs"] = {
                    slot: link
                    for slot, link in node.get("inputs", {}).items()
                    if link.split(".")[0] != key
                }
            rebuild()

        def open_graph():
            nonlocal config
            path, _ = QFileDialog.getOpenFileName(dialog, "JSON", "", "JSON (*.json)")
            if not path:
                return
            try:
                from .automation import read_workflow

                candidate = read_workflow(path)
                graph(candidate)
            except (OSError, ValueError, KeyError, TypeError) as problem:
                error.setText(str(problem))
                return
            config = candidate
            rebuild()

        def persist(output=False):
            if not apply_settings():
                return
            self.preferences.setValue(
                "workflow/graph", json.dumps(config, ensure_ascii=False)
            )
            if output:
                path = self.output_path("Workflow", ["JSON (*.json)"])
                if path:
                    overwrite = path.exists()
                    if overwrite and not self.confirm(
                        self.trs("替换 JSON？", "Replace JSON?")
                    ):
                        return
                    with atomic_target(path, overwrite) as staged:
                        staged.write_text(
                            json.dumps(
                                portable_graph(config, path),
                                ensure_ascii=False,
                                indent=2,
                            ),
                            encoding="utf-8",
                        )
            error.setText(self.trs("已保存", "Saved"))

        def start(single=False):
            try:
                if not apply_settings():
                    return
                graph(config)
            except (OSError, ValueError, KeyError, TypeError) as problem:
                error.setText(str(problem))
                return
            card = selected()
            if single and (card is None or card.node["type"] in {"export", "manifest"}):
                error.setText(
                    self.trs(
                        "请选择非导出节点进行预览",
                        "Select a non-export node to preview",
                    )
                )
                return
            choice.append(card.node["id"] if single else None)
            self.preferences.setValue(
                "workflow/graph", json.dumps(config, ensure_ascii=False)
            )
            dialog.accept()

        for zh, en, func in (
            ("添加节点", "Add node", add),
            ("连接端口", "Connect ports", connect),
            ("移除节点", "Remove node", remove),
            ("导入 JSON", "Import JSON", open_graph),
            ("导出 JSON", "Export JSON", lambda: persist(True)),
        ):
            controls.addWidget(self.button(self.trs(zh, en), func))
        controls.addStretch()
        for zh, en, func in (
            ("应用参数", "Apply parameters", apply_settings),
            ("保存", "Save", persist),
            ("预览选中节点", "Preview node", lambda: start(True)),
            ("运行流程", "Run workflow", start),
        ):
            side.addWidget(
                self.button(self.trs(zh, en), func, primary=en == "Run workflow")
            )
        rebuild()
        if dialog.exec() and choice:
            target = choice[0]

            def success(result):
                report, outputs = result
                document = next(
                    (value for value in outputs.values() if isinstance(value, Project)),
                    None,
                )
                if document is not None and self.confirm(
                    self.trs(
                        f"节点生成 {len(document.pages)} 页。打开为新项目？",
                        f"Node produced {len(document.pages)} pages. Open as a new project?",
                    )
                ):
                    self.new_tab()
                    self.set_project(document, modified=True)
                else:
                    self.popup_text(
                        self.trs("执行报告", "Execution report"),
                        json.dumps(report, ensure_ascii=False, indent=2),
                    )

            self.run_job(
                lambda check, progress: run_graph(
                    config, self.cache, target=target, check=check, progress=progress
                ),
                success,
                self.trs("正在运行节点工作流…", "Running workflow graph…"),
            )
