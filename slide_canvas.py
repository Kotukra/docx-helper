"""Interactive slide layout canvas backed by normalized slide coordinates."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont
from PySide6.QtWidgets import QGraphicsItem, QGraphicsObject, QGraphicsScene, QGraphicsView


CANVAS_WIDTH = 960.0
CANVAS_HEIGHT = 540.0


class LayoutCanvasItem(QGraphicsObject):
    geometryCommitted = Signal(str, object)

    def __init__(self, key: str, label: str, box, parent=None):
        super().__init__(parent)
        self.key = key
        self.label = label
        self._width = max(48.0, float(box[2]))
        self._height = max(32.0, float(box[3]))
        self._resizing = False
        self._resize_origin = QPointF()
        self._start_size = (self._width, self._height)
        self.setPos(float(box[0]), float(box[1]))
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setZValue(2)

    def boundingRect(self):
        return QRectF(0, 0, self._width, self._height)

    def paint(self, painter: QPainter, _option, _widget=None):
        rect = self.boundingRect()
        painter.setRenderHint(QPainter.Antialiasing)
        fill = QColor("#e8efff") if self.isSelected() else QColor("#f4f6fa")
        border = QColor("#3867c8") if self.isSelected() else QColor("#8793a8")
        painter.setBrush(QBrush(fill))
        painter.setPen(QPen(border, 2 if self.isSelected() else 1.4))
        painter.drawRoundedRect(rect, 7, 7)
        painter.setPen(QPen(QColor("#243044")))
        font = QFont("Segoe UI", 10)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect.adjusted(9, 7, -9, -7),
                         Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
                         self.label)
        if self.isSelected():
            painter.setBrush(QBrush(QColor("#3867c8")))
            painter.setPen(Qt.NoPen)
            painter.drawRect(QRectF(self._width - 11, self._height - 11, 11, 11))

    def mousePressEvent(self, event):
        p = event.pos()
        if p.x() >= self._width - 18 and p.y() >= self._height - 18:
            self._resizing = True
            self._resize_origin = event.scenePos()
            self._start_size = (self._width, self._height)
            event.accept()
            return
        self._resizing = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._resizing:
            delta = event.scenePos() - self._resize_origin
            scene_rect = self.scene().sceneRect()
            max_width = max(48.0, scene_rect.right() - self.pos().x())
            max_height = max(32.0, scene_rect.bottom() - self.pos().y())
            self.prepareGeometryChange()
            self._width = min(max_width, max(48.0, self._start_size[0] + delta.x()))
            self._height = min(max_height, max(32.0, self._start_size[1] + delta.y()))
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        was_resizing = self._resizing
        self._resizing = False
        super().mouseReleaseEvent(event)
        if was_resizing or self.isSelected():
            self.geometryCommitted.emit(self.key, self.normalized_box())

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange and self.scene() is not None:
            rect = self.scene().sceneRect()
            x = min(max(rect.left(), value.x()), rect.right() - self._width)
            y = min(max(rect.top(), value.y()), rect.bottom() - self._height)
            return QPointF(x, y)
        return super().itemChange(change, value)

    def normalized_box(self):
        p = self.pos()
        return (
            p.x() / CANVAS_WIDTH,
            p.y() / CANVAS_HEIGHT,
            self._width / CANVAS_WIDTH,
            self._height / CANVAS_HEIGHT,
        )


class SlideCanvasView(QGraphicsView):
    """16:9 canvas; drag objects to move and use the bottom-right handle to resize."""

    def __init__(self, parent=None):
        self.canvas_scene = QGraphicsScene(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT)
        super().__init__(self.canvas_scene, parent)
        self.setMinimumSize(420, 270)
        self.setRenderHint(QPainter.Antialiasing)
        self.setBackgroundBrush(QColor("#dce1e9"))
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setDragMode(QGraphicsView.NoDrag)
        self._items = {}

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.canvas_scene.sceneRect(), Qt.KeepAspectRatio)

    def show_slide(self, slide):
        self.canvas_scene.clear()
        self._items = {}
        self.canvas_scene.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.canvas_scene.addRect(
            self.canvas_scene.sceneRect(),
            QPen(QColor("#b8c0ce"), 1),
            QBrush(QColor("#ffffff")),
        )
        title = (slide.get("title") or "").strip()
        subtitle = (slide.get("subtitle") or "").strip()
        bullets = slide.get("bullets", [])
        images = slide.get("images", [])
        table = slide.get("table")
        chart = slide.get("chart")
        candidates = []
        if title:
            candidates.append(("title", "Заголовок: " + title))
        if subtitle:
            candidates.append(("subtitle", "Подзаголовок: " + subtitle))
        if bullets:
            preview = "\n".join("• " + str(text) for _level, text in bullets[:5])
            candidates.append(("body", "Текстовый блок\n" + preview))
        if images:
            candidates.append(("image_1", "Изображение\n" + str(images[0])[-52:]))
        if table:
            candidates.append(("table", "Таблица\n" + " | ".join(str(x) for x in table[0][:4])))
        if chart:
            candidates.append(("chart", "Диаграмма\n" + str(chart.get("kind", "chart"))))
        defaults = {
            "title": (58, 38, 844, 82),
            "subtitle": (70, 135, 820, 58),
            "body": (70, 205, 470, 275),
            "image_1": (575, 190, 315, 285),
            "table": (75, 190, 810, 285),
            "chart": (75, 190, 810, 285),
        }
        stored = slide.get("positions", {}) or {}
        for key, label in candidates:
            normalized = stored.get(key)
            if normalized and len(normalized) == 4:
                box = (
                    normalized[0] * CANVAS_WIDTH,
                    normalized[1] * CANVAS_HEIGHT,
                    normalized[2] * CANVAS_WIDTH,
                    normalized[3] * CANVAS_HEIGHT,
                )
            else:
                box = defaults[key]
            item = LayoutCanvasItem(key, label, box)
            item.geometryCommitted.connect(self._on_item_committed)
            self.canvas_scene.addItem(item)
            self._items[key] = item
        self.fitInView(self.canvas_scene.sceneRect(), Qt.KeepAspectRatio)

    def _on_item_committed(self, _key, _box):
        # The current geometry is read from the scene when the slide is stored.
        pass

    def positions(self):
        return {key: item.normalized_box() for key, item in self._items.items()}
