from __future__ import annotations

import math

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
)

from .geometry import snap_offset


class Handle(QGraphicsRectItem):
    def __init__(self, element, snap, canvas):
        super().__init__(0, 0, element.w, element.h)
        self.element = element
        self.snap = snap
        self.canvas = canvas
        self.setPen(QPen(Qt.PenStyle.NoPen))
        self.setPos(element.x, element.y)
        self.setTransformOriginPoint(
            element.w * element.pivot[0], element.h * element.pivot[1]
        )
        self.setRotation(element.rotation)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, not element.locked)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)

    def itemChange(self, change, value):
        if (
            change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and self.scene()
            and self.canvas.drag_adjust
        ):
            if self.canvas.snap_disabled:
                return value
            if self.snap:
                value = QPointF(
                    round(value.x() / self.snap) * self.snap,
                    round(value.y() / self.snap) * self.snap,
                )
            if self.canvas.smart_snap and len(self.canvas.scene().selectedItems()) == 1:
                return self.canvas.snap_position(self, value)
            return value
        return super().itemChange(change, value)

    def paint(self, painter, option, widget=None):
        if self.canvas.interacting and (
            proxy := self.canvas.proxies.get(self.element.id)
        ):
            painter.drawPixmap(self.rect(), proxy, QRectF(proxy.rect()))
        if self.isSelected():
            pen = QPen(QColor("#3567eb"))
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QColor(62, 111, 245, 28))
            painter.drawRect(self.rect())


class Canvas(QGraphicsView):
    selection = Signal(list)
    moved = Signal(list)
    transformed = Signal(str, object)
    ruler_changed = Signal(str, float, object)
    zoomed = Signal(float)
    dropped = Signal(list)
    edit_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("canvas")
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setFrameShape(self.Shape.NoFrame)
        self.setDragMode(self.DragMode.RubberBandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setAcceptDrops(True)
        self.scene().selectionChanged.connect(self.notify_selection)
        self.handles = {}
        self.paper = QRectF()
        self.margins = (0, 0, 0, 0)
        self.raster = None
        self.panning = False
        self.gesture = None
        self.show_margins = True
        self.dark = False
        self.smart_snap = False
        self.snap_disabled = False
        self.drag_adjust = False
        self.snap_lines = (None, None)
        self.interacting = False
        self.underlay = None
        self.proxies = {}
        self.rulers = []
        self.ruler_drag = None
        self.rulers_locked = False
        self.rulers_visible = True
        self.used = []
        self.boxes = {}

    def notify_selection(self):
        self.selection.emit(
            [
                item.element.id
                for item in self.scene().selectedItems()
                if isinstance(item, Handle)
            ]
        )

    def load_page(self, page, snap, selected=(), reset=False):
        same = self.paper == QRectF(0, 0, page.width, page.height)
        self.scene().blockSignals(True)
        self.scene().clear()
        self.raster = None
        self.proxies = {}
        self.underlay = None
        self.interacting = False
        self.snap_lines = (None, None)
        self.rulers = page.rulers
        self.rulers_locked = page.rulers_locked
        self.rulers_visible = page.rulers_visible
        self.boxes = page.boxes
        self.paper = QRectF(0, 0, page.width, page.height)
        self.margins = page.margins
        self.setSceneRect(self.paper.adjusted(-24, -24, 24, 24))
        self.handles.clear()
        self.gesture = None
        for element in page.elements:
            if element.hidden:
                continue
            handle = Handle(element, snap, self)
            self.scene().addItem(handle)
            self.handles[element.id] = handle
            handle.setSelected(element.id in selected)
        self.scene().blockSignals(False)
        if reset or not same:
            self.fit_paper()
        self.viewport().update()
        self.notify_selection()

    def set_preview(self, data):
        pixmap = QPixmap()
        if pixmap.loadFromData(data, "PNG"):
            self.raster = pixmap
            self.viewport().update()

    def set_layers(self, data):
        if not data:
            return
        background, layers = data
        base = QPixmap()
        if not base.loadFromData(background):
            return
        self.underlay = base
        self.proxies = {}
        for key, png in layers.items():
            sprite = QPixmap()
            if sprite.loadFromData(png):
                self.proxies[key] = sprite

    def snap_position(self, handle, desired):
        real = handle.mapRectToScene(handle.rect()).translated(desired - handle.pos())
        l, t, r, b = self.margins
        targets_x = [
            self.paper.left(),
            l,
            self.paper.center().x(),
            self.paper.right() - r,
            self.paper.right(),
        ]
        targets_y = [
            self.paper.top(),
            t,
            self.paper.center().y(),
            self.paper.bottom() - b,
            self.paper.bottom(),
        ]
        for axis, value in self.rulers if self.rulers_visible else ():
            (targets_x if axis == "x" else targets_y).append(value)
        for kind in ("trim", "bleed"):
            if kind in self.boxes:
                a, b, c, d = self.boxes[kind]
                targets_x.extend((a, self.paper.width() - c))
                targets_y.extend((b, self.paper.height() - d))
        if len(self.handles) < 350:
            for other in self.handles.values():
                if other is not handle and not other.isSelected():
                    bounds = other.mapRectToScene(other.rect())
                    targets_x.extend(
                        (bounds.left(), bounds.center().x(), bounds.right())
                    )
                    targets_y.extend(
                        (bounds.top(), bounds.center().y(), bounds.bottom())
                    )
        tolerance = 5 / self.transform().m11()
        dx, tx = snap_offset(
            (real.left(), real.center().x(), real.right()), targets_x, tolerance
        )
        dy, ty = snap_offset(
            (real.top(), real.center().y(), real.bottom()), targets_y, tolerance
        )
        self.snap_lines = tx, ty
        return desired + QPointF(dx, dy)

    def keyPressEvent(self, event):
        keys = {
            Qt.Key.Key_Left: (-1, 0),
            Qt.Key.Key_Right: (1, 0),
            Qt.Key.Key_Up: (0, -1),
            Qt.Key.Key_Down: (0, 1),
        }
        if event.key() in keys:
            items = [
                item
                for item in self.scene().selectedItems()
                if isinstance(item, Handle) and not item.element.locked
            ]
            if items:
                step = (
                    1
                    if event.modifiers() & Qt.KeyboardModifier.ShiftModifier
                    else 0.05
                    if event.modifiers() & Qt.KeyboardModifier.AltModifier
                    else 0.25
                )
                dx, dy = keys[event.key()]
                self.moved.emit(
                    [
                        (
                            item.element.id,
                            item.pos().x() + dx * step,
                            item.pos().y() + dy * step,
                        )
                        for item in items
                    ]
                )
                event.accept()
                return
        super().keyPressEvent(event)

    def fit_paper(self, width=False):
        if self.paper.isEmpty() or self.viewport().height() < 80:
            return
        if width:
            ratio = (self.viewport().width() - 70) / self.paper.width()
            self.resetTransform()
            self.scale(ratio, ratio)
            self.centerOn(self.paper.center())
        else:
            self.fitInView(
                self.paper.adjusted(-16, -16, 16, 16),
                Qt.AspectRatioMode.KeepAspectRatio,
            )
        self.zoomed.emit(self.transform().m11())

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor("#262b35" if self.dark else "#e9edf4"))
        if self.paper.isEmpty():
            return
        for offset in range(5, 0, -1):
            painter.fillRect(
                self.paper.translated(offset / 2, offset / 2), QColor(27, 44, 69, 15)
            )
        painter.fillRect(self.paper, Qt.GlobalColor.white)
        layer = self.underlay if self.interacting and self.underlay else self.raster
        if layer:
            painter.drawPixmap(self.paper, layer, QRectF(layer.rect()))

    def drawForeground(self, painter, rect):
        if self.paper.isEmpty():
            return
        scale = self.transform().m11()
        pen = QPen(QColor("#8591a4"))
        pen.setCosmetic(True)
        painter.setPen(pen)
        if self.show_margins and sum(self.margins):
            pen.setColor(QColor("#91a1bb"))
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            l, t, r, b = self.margins
            painter.drawRect(self.paper.adjusted(l, t, -r, -b))
            pen.setStyle(Qt.PenStyle.SolidLine)
            painter.setPen(pen)
        for bounds in self.used:
            painter.fillRect(QRectF(*bounds), QColor(245, 153, 50, 55))
        pen.setColor(QColor("#7b9db8"))
        pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(pen)
        rulers = list(self.rulers) if self.rulers_visible else []
        if self.ruler_drag:
            axis, original, value = self.ruler_drag
            rulers = [r for r in rulers if r != (axis, original)]
            rulers.append((axis, value))
        for axis, value in rulers:
            edge = (
                QLineF(value, 0, value, self.paper.height())
                if axis == "x"
                else QLineF(0, value, self.paper.width(), value)
            )
            painter.drawLine(edge)
        if self.show_margins:
            for kind, values in self.boxes.items():
                if kind in {"trim", "bleed"}:
                    pen.setColor(QColor("#bf6572" if kind == "trim" else "#3eaa99"))
                    painter.setPen(pen)
                    l, t, r, b = values
                    painter.drawRect(self.paper.adjusted(l, t, -r, -b))
        if self.interacting:
            x, y = self.snap_lines
            pen.setColor(QColor("#1d99c5"))
            painter.setPen(pen)
            if x is not None:
                painter.drawLine(QLineF(x, 0, x, self.paper.height()))
            if y is not None:
                painter.drawLine(QLineF(0, y, self.paper.width(), y))
        pen.setStyle(Qt.PenStyle.SolidLine)
        pen.setColor(QColor("#8591a4"))
        painter.setPen(pen)
        step = next(
            (n for n in (5, 10, 20, 50, 100, 250, 500) if n * scale >= 32), 1000
        )
        font = painter.font()
        font.setPixelSize(max(1, round(10 / scale)))
        painter.setFont(font)
        for axis, limit in ((0, self.paper.width()), (1, self.paper.height())):
            for value in range(0, int(limit) + 1, step):
                if axis == 0:
                    painter.drawLine(QLineF(value, -4 / scale, value, -9 / scale))
                    painter.drawText(
                        QPointF(value + 2 / scale, -13 / scale), str(value)
                    )
                else:
                    painter.drawLine(QLineF(-4 / scale, value, -9 / scale, value))
                    painter.drawText(
                        QPointF(-29 / scale, value + 4 / scale), str(value)
                    )

        handle = self.active_handle()
        if handle is not None:
            for position, rotate in self.grips(handle):
                radius = 4 / scale
                pen.setColor(QColor("#315fdc"))
                painter.setPen(pen)
                painter.setBrush(Qt.GlobalColor.white)
                area = QRectF(
                    position.x() - radius, position.y() - radius, 2 * radius, 2 * radius
                )
                if rotate:
                    painter.drawEllipse(area)
                else:
                    painter.drawRect(area)

    def active_handle(self):
        chosen = self.scene().selectedItems()
        if (
            len(chosen) == 1
            and isinstance(chosen[0], Handle)
            and not chosen[0].element.locked
        ):
            return chosen[0]
        return None

    def grips(self, handle):
        box = handle.rect()
        distance = 19 / self.transform().m11()
        return [
            (handle.mapToScene(box.bottomRight()), False),
            (handle.mapToScene(QPointF(box.center().x(), -distance)), True),
        ]

    def wheelEvent(self, event):
        current = self.transform().m11()
        factor = 1.16 if event.angleDelta().y() > 0 else 1 / 1.16
        if 0.08 < current * factor < 40:
            self.scale(factor, factor)
            self.zoomed.emit(self.transform().m11())
        event.accept()

    def mouseDoubleClickEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        if (
            event.button() == Qt.MouseButton.LeftButton
            and isinstance(item, Handle)
            and item.element.kind in {"rich", "table"}
            and not item.element.locked
        ):
            self.edit_requested.emit(item.element.id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if not self.rulers_locked and self.rulers_visible:
                scale = self.transform().m11()
                start = self.mapToScene(event.position().toPoint())
                state = None
                if (
                    0 <= start.x() <= self.paper.width()
                    and -25 / scale <= start.y() < -1 / scale
                ):
                    state = ("x", None, start.x())
                elif (
                    0 <= start.y() <= self.paper.height()
                    and -32 / scale <= start.x() < -1 / scale
                ):
                    state = ("y", None, start.y())
                elif event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    for axis, value in self.rulers:
                        position = start.x() if axis == "x" else start.y()
                        if abs(value - position) <= 5 / scale:
                            state = (axis, value, position)
                            break
                if state:
                    self.ruler_drag = state
                    event.accept()
                    return
            handle = self.active_handle()
            if handle is not None:
                position = event.position()
                for point, rotate in self.grips(handle):
                    distance = QPointF(self.mapFromScene(point)) - position
                    if math.hypot(distance.x(), distance.y()) <= 10:
                        self.gesture = (
                            handle,
                            rotate,
                            self.mapToScene(position.toPoint()),
                        )
                        event.accept()
                        return
        if event.button() == Qt.MouseButton.MiddleButton:
            self.panning = True
            self.anchor = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.ruler_drag:
            axis, original, _ = self.ruler_drag
            point = self.mapToScene(event.position().toPoint())
            self.ruler_drag = axis, original, point.x() if axis == "x" else point.y()
            self.viewport().update()
            event.accept()
            return
        if self.gesture:
            self.interacting = self.underlay is not None
            handle, rotating, start = self.gesture
            model = handle.element
            point = self.mapToScene(event.position().toPoint())
            if rotating:
                center = QPointF(
                    model.x + model.w * model.pivot[0],
                    model.y + model.h * model.pivot[1],
                )
                a, b = start - center, point - center
                angle = model.rotation + math.degrees(
                    math.atan2(b.y(), b.x()) - math.atan2(a.y(), a.x())
                )
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    angle = round(angle / 15) * 15
                handle.setRotation(angle % 360)
            else:
                fx, fy = model.pivot
                original_origin = QPointF(
                    model.x + model.w * fx, model.y + model.h * fy
                )
                theta = math.radians(model.rotation)
                cosine, sine = math.cos(theta), math.sin(theta)

                def rotate(x, y):
                    return QPointF(x * cosine - y * sine, x * sine + y * cosine)

                anchored = original_origin + rotate(-model.w * fx, -model.h * fy)
                diff = point - anchored
                width = max(1, diff.x() * cosine + diff.y() * sine)
                height = max(1, -diff.x() * sine + diff.y() * cosine)
                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
                    height = model.h * width / model.w
                new_origin = anchored + rotate(width * fx, height * fy)
                handle.setRect(0, 0, width, height)
                handle.setTransformOriginPoint(width * fx, height * fy)
                snap, handle.snap = handle.snap, 0
                handle.setPos(new_origin - QPointF(width * fx, height * fy))
                handle.snap = snap
            self.viewport().update()
            event.accept()
            return
        if self.panning:
            delta = event.position() - self.anchor
            self.anchor = event.position()
            for scrollbar, amount in (
                (self.horizontalScrollBar(), delta.x()),
                (self.verticalScrollBar(), delta.y()),
            ):
                scrollbar.setValue(round(scrollbar.value() - amount))
        else:
            self.snap_disabled = bool(
                event.modifiers() & Qt.KeyboardModifier.AltModifier
            )
            self.drag_adjust = True
            super().mouseMoveEvent(event)
            self.drag_adjust = False
            if (
                event.buttons() & Qt.MouseButton.LeftButton
                and self.scene().mouseGrabberItem()
            ):
                self.interacting = self.underlay is not None
                self.viewport().update()

    def mouseReleaseEvent(self, event):
        if self.ruler_drag:
            axis, original, _ = self.ruler_drag
            self.ruler_drag = None
            point = self.mapToScene(event.position().toPoint())
            value = point.x() if axis == "x" else point.y()
            self.ruler_changed.emit(axis, value, original)
            self.viewport().update()
            event.accept()
            return
        self.interacting = False
        self.snap_lines = (None, None)
        self.viewport().update()
        if self.gesture:
            handle, rotating, _ = self.gesture
            self.gesture = None
            changes = (
                {"rotation": handle.rotation()}
                if rotating
                else {
                    "x": handle.pos().x(),
                    "y": handle.pos().y(),
                    "w": handle.rect().width(),
                    "h": handle.rect().height(),
                }
            )
            self.transformed.emit(handle.element.id, changes)
            event.accept()
            return
        if self.panning:
            self.panning = False
            self.unsetCursor()
            return
        super().mouseReleaseEvent(event)
        changes = [
            (item.element.id, item.pos().x(), item.pos().y())
            for item in self.handles.values()
            if abs(item.pos().x() - item.element.x) > 1e-5
            or abs(item.pos().y() - item.element.y) > 1e-5
        ]
        if changes:
            self.moved.emit(changes)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            self.dropped.emit(
                [
                    url.toLocalFile()
                    for url in event.mimeData().urls()
                    if url.isLocalFile()
                ]
            )
            event.acceptProposedAction()
        else:
            super().dropEvent(event)
