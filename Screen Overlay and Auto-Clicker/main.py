import sys
import math
import time
import json
import random
import ctypes
from ctypes import wintypes

# Use exact pixel coordinates regardless of display scaling (125%, 150%, etc.)
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()

from PyQt6.QtWidgets import (
    QApplication, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QMenu, QColorDialog, QTextEdit, QInputDialog, QFrame, QSpinBox,
    QComboBox, QDialog, QFormLayout, QDialogButtonBox, QCheckBox, QFileDialog
)
from PyQt6.QtCore import Qt, QPoint, QPointF, QRect, QRectF, QTimer
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QBrush, QPainterPath, QAction, QPolygonF, QGuiApplication, QFont
)

# Windows API constants and 64-bit compatible structures
INPUT_MOUSE = 0
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000

VK_LBUTTON = 0x01
VK_ESCAPE = 0x1B

HOTKEY_MAP = {
    "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73,
    "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77,
    "F9": 0x78, "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
}

HIGHLIGHTER_COLORS = [
    ("🟡  Yellow Highlighter", QColor(250, 204, 21, 95)),
    ("🩷  Pink Highlighter", QColor(244, 114, 182, 95)),
    ("🟢  Green Highlighter", QColor(74, 222, 128, 95)),
    ("🔵  Blue Highlighter", QColor(56, 189, 248, 95)),
    ("🟣  Purple Highlighter", QColor(192, 132, 252, 95)),
]

user32 = ctypes.windll.user32
ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _INPUTunion(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", _INPUTunion),
    ]


def set_window_click_through(widget: QWidget, enable: bool):
    """Enable or disable OS-level mouse click-through on Windows"""
    if sys.platform != "win32":
        return
    hwnd = int(widget.winId())
    ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    if enable:
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_TRANSPARENT | WS_EX_LAYERED)
    else:
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style & ~WS_EX_TRANSPARENT)


def _send_single_mouse_action(down_flag: int, up_flag: int, hold_ms: int):
    inp_down = INPUT(type=INPUT_MOUSE, union=_INPUTunion(mi=MOUSEINPUT(0, 0, 0, down_flag, 0, 0)))
    if user32.SendInput(1, ctypes.byref(inp_down), ctypes.sizeof(INPUT)) == 0:
        user32.mouse_event(down_flag, 0, 0, 0, 0)

    if hold_ms > 0:
        time.sleep(min(hold_ms / 1000.0, 2.0))

    inp_up = INPUT(type=INPUT_MOUSE, union=_INPUTunion(mi=MOUSEINPUT(0, 0, 0, up_flag, 0, 0)))
    if user32.SendInput(1, ctypes.byref(inp_up), ctypes.sizeof(INPUT)) == 0:
        user32.mouse_event(up_flag, 0, 0, 0, 0)


def send_standard_autoclick(x: int, y: int, hold_ms: int = 10, click_type: str = "left"):
    """Move cursor and send Left, Right, or Double click"""
    if sys.platform != "win32":
        return

    user32.SetCursorPos(int(x), int(y))

    if click_type == "right":
        _send_single_mouse_action(MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, hold_ms)
    elif click_type == "double":
        _send_single_mouse_action(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, hold_ms)
        time.sleep(0.03)
        _send_single_mouse_action(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, hold_ms)
    else:
        _send_single_mouse_action(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, hold_ms)


# ==========================================
# 1. Screen Color Picker Eyedropper Overlay
# ==========================================
class ScreenColorPicker(QWidget):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        screen = QGuiApplication.primaryScreen()
        virtual_geom = screen.virtualGeometry()
        self.screenshot = screen.grabWindow(
            0, virtual_geom.x(), virtual_geom.y(), virtual_geom.width(), virtual_geom.height()
        )
        self.img = self.screenshot.toImage()
        self.hover_color = QColor(255, 255, 255)
        self.cursor_pos = QPoint(-100, -100)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setGeometry(virtual_geom)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self.screenshot)
        if self.cursor_pos.x() >= 0:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            preview_rect = QRect(self.cursor_pos.x() + 18, self.cursor_pos.y() + 18, 36, 36)
            painter.setBrush(QBrush(self.hover_color))
            painter.setPen(QPen(QColor(255, 255, 255), 2.5))
            painter.drawEllipse(preview_rect)

    def mouseMoveEvent(self, event):
        pos = event.position().toPoint()
        self.cursor_pos = pos
        if 0 <= pos.x() < self.img.width() and 0 <= pos.y() < self.img.height():
            self.hover_color = QColor(self.img.pixel(pos))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            if 0 <= pos.x() < self.img.width() and 0 <= pos.y() < self.img.height():
                picked = QColor(self.img.pixel(pos))
                picked.setAlpha(255)
                self.callback(picked)
            self.close()
        elif event.button() == Qt.MouseButton.RightButton:
            self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()


# ==========================================
# 2. Screen Cover Shape & Highlighter Class
# ==========================================
class CoverShape(QWidget):
    def __init__(
        self,
        shape_type="rect",
        color=QColor(28, 28, 30, 255),
        on_select_callback=None,
        on_delete_callback=None,
        on_duplicate_callback=None,
        is_highlighter=False
    ):
        super().__init__()
        self.shape_type = shape_type
        self.bg_color = QColor(color)
        self.text_color = QColor(255, 255, 255)
        self.font_size = 16
        self.border_color = QColor(59, 130, 246)
        self.is_selected = True
        self.is_locked = False
        self.is_highlighter = is_highlighter

        self.on_select_callback = on_select_callback
        self.on_delete_callback = on_delete_callback
        self.on_duplicate_callback = on_duplicate_callback

        self.handle_size = 10
        self.drag_mode = None
        self.drag_start_pos = QPoint()
        self.drag_start_geom = QRect()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setMouseTracking(True)

        self.resize(260, 160)
        screen_center = QApplication.primaryScreen().availableGeometry().center()
        self.move(screen_center.x() - 130, screen_center.y() - 80)

        self.text_edit = QTextEdit(self)
        self.update_text_style()
        self.text_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text_edit.hide()
        self.update_text_geometry()

    def set_locked(self, locked: bool):
        self.is_locked = locked
        if locked:
            self.deselect()
        set_window_click_through(self, locked)
        self.update()

    def set_color(self, color: QColor, preserve_highlighter_alpha: bool = False):
        new_color = QColor(color)
        if preserve_highlighter_alpha and self.is_highlighter:
            new_color.setAlpha(self.bg_color.alpha())
        self.bg_color = new_color
        self.update()

    def update_text_style(self):
        c = self.text_color
        self.text_edit.setStyleSheet(f"""
            QTextEdit {{
                background: transparent;
                border: none;
                color: rgb({c.red()}, {c.green()}, {c.blue()});
                font-size: {self.font_size}px;
                font-weight: bold;
                font-family: 'Segoe UI', Arial, sans-serif;
            }}
        """)

    def update_text_geometry(self):
        margin_x = max(20, int(self.width() * 0.18))
        margin_y = max(20, int(self.height() * 0.18))
        self.text_edit.setGeometry(
            margin_x, margin_y,
            max(10, self.width() - margin_x * 2),
            max(10, self.height() - margin_y * 2)
        )

    def deselect(self):
        if self.is_selected or self.text_edit.hasFocus():
            self.is_selected = False
            self.text_edit.clearFocus()
            if not self.text_edit.toPlainText().strip():
                self.text_edit.hide()
            self.update()

    def delete_cover(self):
        if self.on_delete_callback:
            self.on_delete_callback(self)
        self.close()

    def duplicate_self(self):
        if self.on_duplicate_callback:
            self.on_duplicate_callback(self)

    def to_dict(self) -> dict:
        g = self.geometry()
        return {
            "shape_type": self.shape_type,
            "is_highlighter": self.is_highlighter,
            "x": g.x(), "y": g.y(), "w": g.width(), "h": g.height(),
            "bg_rgba": [self.bg_color.red(), self.bg_color.green(), self.bg_color.blue(), self.bg_color.alpha()],
            "text_rgb": [self.text_color.red(), self.text_color.green(), self.text_color.blue()],
            "font_size": self.font_size,
            "text": self.text_edit.toPlainText(),
        }

    def get_handles(self):
        w, h = self.width(), self.height()
        hs = self.handle_size
        half = hs // 2
        return {
            "tl": QRect(0, 0, hs, hs),
            "t":  QRect(w // 2 - half, 0, hs, hs),
            "tr": QRect(w - hs, 0, hs, hs),
            "r":  QRect(w - hs, h // 2 - half, hs, hs),
            "br": QRect(w - hs, h - hs, hs, hs),
            "b":  QRect(w // 2 - half, h - hs, hs, hs),
            "bl": QRect(0, h - hs, hs, hs),
            "l":  QRect(0, h // 2 - half, hs, hs),
        }

    def create_shape_path(self, rect: QRectF) -> QPainterPath:
        path = QPainterPath()
        x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()

        if self.shape_type == "rect":
            path.addRect(rect)
        elif self.shape_type == "round_rect":
            radius = min(24.0, w / 4, h / 4)
            path.addRoundedRect(rect, radius, radius)
        elif self.shape_type == "ellipse":
            path.addEllipse(rect)
        elif self.shape_type == "triangle":
            path.addPolygon(QPolygonF([QPointF(x + w / 2, y), QPointF(x + w, y + h), QPointF(x, y + h)]))
            path.closeSubpath()
        elif self.shape_type == "diamond":
            path.addPolygon(QPolygonF([
                QPointF(x + w / 2, y), QPointF(x + w, y + h / 2),
                QPointF(x + w / 2, y + h), QPointF(x, y + h / 2)
            ]))
            path.closeSubpath()
        elif self.shape_type == "star":
            cx, cy = x + w / 2, y + h / 2
            rx_out, ry_out = w / 2, h / 2
            rx_in, ry_in = w * 0.22, h * 0.22
            points = []
            for i in range(10):
                angle = math.radians(i * 36 - 90)
                rx = rx_out if i % 2 == 0 else rx_in
                ry = ry_out if i % 2 == 0 else ry_in
                points.append(QPointF(cx + rx * math.cos(angle), cy + ry * math.sin(angle)))
            path.addPolygon(QPolygonF(points))
            path.closeSubpath()
        elif self.shape_type == "bubble":
            body_h = h * 0.82
            body_rect = QRectF(x, y, w, body_h)
            radius = min(18.0, w / 5, body_h / 4)
            path.addRoundedRect(body_rect, radius, radius)
            tail = QPainterPath()
            tail.moveTo(x + w * 0.25, y + body_h - 2)
            tail.lineTo(x + w * 0.18, y + h)
            tail.lineTo(x + w * 0.40, y + body_h - 2)
            tail.closeSubpath()
            path = path.united(tail)
        return path

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pad = self.handle_size // 2
        draw_rect = QRectF(self.rect().adjusted(pad, pad, -pad, -pad))

        shape_path = self.create_shape_path(draw_rect)
        painter.setBrush(QBrush(self.bg_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(shape_path)

        if self.is_selected and not self.is_locked:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(self.border_color, 1.5))
            painter.drawRect(draw_rect)

            painter.setBrush(QBrush(QColor(255, 255, 255)))
            painter.setPen(QPen(self.border_color, 1.5))
            for rect in self.get_handles().values():
                painter.drawEllipse(rect)

    def mousePressEvent(self, event):
        if self.is_locked:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            if self.on_select_callback:
                self.on_select_callback(self)
            self.is_selected = True
            self.text_edit.clearFocus()
            if not self.text_edit.toPlainText().strip():
                self.text_edit.hide()
            self.update()

            pos = event.position().toPoint()
            self.drag_start_pos = event.globalPosition().toPoint()
            self.drag_start_geom = self.geometry()

            self.drag_mode = "move"
            for name, rect in self.get_handles().items():
                if rect.adjusted(-4, -4, 4, 4).contains(pos):
                    self.drag_mode = name
                    break

    def mouseMoveEvent(self, event):
        if self.is_locked:
            return
        pos = event.position().toPoint()
        if not event.buttons():
            cursor = Qt.CursorShape.SizeAllCursor
            if self.is_selected:
                for name, rect in self.get_handles().items():
                    if rect.adjusted(-4, -4, 4, 4).contains(pos):
                        if name in ("tl", "br"):
                            cursor = Qt.CursorShape.SizeFDiagCursor
                        elif name in ("tr", "bl"):
                            cursor = Qt.CursorShape.SizeBDiagCursor
                        elif name in ("t", "b"):
                            cursor = Qt.CursorShape.SizeVerCursor
                        elif name in ("l", "r"):
                            cursor = Qt.CursorShape.SizeHorCursor
                        break
            self.setCursor(cursor)
            return

        if self.drag_mode:
            diff = event.globalPosition().toPoint() - self.drag_start_pos
            geom = QRect(self.drag_start_geom)
            min_size = 24
            if self.drag_mode == "move":
                geom.moveTopLeft(self.drag_start_geom.topLeft() + diff)
            else:
                if "l" in self.drag_mode:
                    geom.setLeft(min(geom.right() - min_size, geom.left() + diff.x()))
                if "r" in self.drag_mode:
                    geom.setRight(max(geom.left() + min_size, geom.right() + diff.x()))
                if "t" in self.drag_mode:
                    geom.setTop(min(geom.bottom() - min_size, geom.top() + diff.y()))
                if "b" in self.drag_mode:
                    geom.setBottom(max(geom.top() + min_size, geom.bottom() + diff.y()))
            self.setGeometry(geom)
            self.update_text_geometry()

    def mouseReleaseEvent(self, event):
        self.drag_mode = None

    def mouseDoubleClickEvent(self, event):
        if not self.is_locked and event.button() == Qt.MouseButton.LeftButton:
            self.text_edit.show()
            self.text_edit.setFocus()

    def keyPressEvent(self, event):
        if self.is_locked:
            return
        if not self.text_edit.hasFocus():
            if event.key() == Qt.Key.Key_Delete:
                self.delete_cover()
            elif event.key() == Qt.Key.Key_D and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
                self.duplicate_self()

    def contextMenuEvent(self, event):
        if self.is_locked:
            return
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #1c1c20; color: #f3f4f6; border: 1px solid #383842; border-radius: 8px; padding: 6px; }
            QMenu::item { padding: 6px 16px; border-radius: 5px; }
            QMenu::item:selected { background-color: #3b82f6; color: white; }
        """)

        if self.is_highlighter:
            hl_sub = menu.addMenu("🖍️  Quick Highlighter Color")
            hl_sub.setStyleSheet(menu.styleSheet())
            for label, qcol in HIGHLIGHTER_COLORS:
                act_hl = QAction(label, self)
                act_hl.triggered.connect(lambda checked, c=qcol: self.set_color(c))
                hl_sub.addAction(act_hl)
            menu.addSeparator()

        act_text = QAction("✏️  Add / Edit Text", self)
        act_text_color = QAction("🅰️  Text Color", self)
        act_font_size = QAction("🔠  Font Size", self)
        act_bg_color = QAction("🎨  Color & Opacity", self)
        act_dup = QAction("📋  Duplicate (Ctrl+D)", self)
        act_delete = QAction("🗑️  Delete (Delete)", self)

        act_text.triggered.connect(lambda: (self.text_edit.show(), self.text_edit.setFocus()))
        act_text_color.triggered.connect(self.change_text_color)
        act_font_size.triggered.connect(self.change_font_size)
        act_bg_color.triggered.connect(self.change_bg_color)
        act_dup.triggered.connect(self.duplicate_self)
        act_delete.triggered.connect(self.delete_cover)

        menu.addAction(act_text)
        menu.addAction(act_text_color)
        menu.addAction(act_font_size)
        menu.addSeparator()
        menu.addAction(act_bg_color)
        menu.addAction(act_dup)
        menu.addSeparator()
        menu.addAction(act_delete)
        menu.exec(event.globalPos())

    def change_bg_color(self):
        dialog = QColorDialog(self.bg_color, self)
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        if dialog.exec() and dialog.selectedColor().isValid():
            self.set_color(dialog.selectedColor(), preserve_highlighter_alpha=False)

    def change_text_color(self):
        dialog = QColorDialog(self.text_color, self)
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        if dialog.exec() and dialog.selectedColor().isValid():
            self.text_color = dialog.selectedColor()
            self.update_text_style()

    def change_font_size(self):
        size, ok = QInputDialog.getInt(self, "Font Size", "Font size (pt):", self.font_size, 8, 72)
        if ok:
            self.font_size = size
            self.update_text_style()


# ==========================================
# 3. Auto-Click Point Individual Edit Dialog
# ==========================================
class PointEditDialog(QDialog):
    def __init__(self, point_widget, parent=None):
        super().__init__(parent)
        self.point = point_widget
        self.setWindowTitle(f"Point #{self.point.index} Settings")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("""
            QDialog { background-color: #1e1e24; color: #f3f4f6; font-family: 'Segoe UI', Arial; }
            QLabel { color: #e5e7eb; font-size: 13px; }
            QSpinBox, QComboBox { background-color: #2b2b33; color: white; border: 1px solid #4b5563; border-radius: 5px; padding: 4px; }
            QCheckBox { color: #93c5fd; font-weight: bold; }
            QPushButton { background-color: #3b82f6; color: white; border: none; border-radius: 6px; padding: 6px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #2563eb; }
        """)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.click_type_combo = QComboBox()
        self.click_type_combo.addItems(["Left Click", "Right Click", "Double Click"])
        type_idx = {"left": 0, "right": 1, "double": 2}.get(self.point.click_type, 0)
        self.click_type_combo.setCurrentIndex(type_idx)
        form.addRow("Click Type:", self.click_type_combo)

        self.use_custom_cb = QCheckBox("Use custom speed & repeat count for this point")
        self.use_custom_cb.setChecked(self.point.use_custom)
        layout.addLayout(form)
        layout.addWidget(self.use_custom_cb)

        custom_form = QFormLayout()
        self.hold_spin = QSpinBox()
        self.hold_spin.setRange(0, 10000)
        self.hold_spin.setSingleStep(5)
        self.hold_spin.setSuffix(" ms")
        self.hold_spin.setValue(self.point.custom_hold_ms)

        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(1, 60000)
        self.delay_spin.setSingleStep(10)
        self.delay_spin.setSuffix(" ms")
        self.delay_spin.setValue(self.point.custom_delay_ms)

        self.repeat_spin = QSpinBox()
        self.repeat_spin.setRange(1, 100)
        self.repeat_spin.setSuffix(" clicks")
        self.repeat_spin.setValue(self.point.custom_click_count)

        custom_form.addRow("Hold Duration:", self.hold_spin)
        custom_form.addRow("Delay to Next:", self.delay_spin)
        custom_form.addRow("Click Count:", self.repeat_spin)
        layout.addLayout(custom_form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply_changes(self):
        idx = self.click_type_combo.currentIndex()
        self.point.click_type = ["left", "right", "double"][idx]
        self.point.use_custom = self.use_custom_cb.isChecked()
        self.point.custom_hold_ms = self.hold_spin.value()
        self.point.custom_delay_ms = self.delay_spin.value()
        self.point.custom_click_count = self.repeat_spin.value()
        self.point.update()


# ==========================================
# 4. Circular Auto-Click Point Class
# ==========================================
class AutoClickPoint(QWidget):
    def __init__(self, index: int, on_delete_callback=None):
        super().__init__()
        self.index = index
        self.on_delete_callback = on_delete_callback
        self.drag_pos = None

        self.click_type = "left"
        self.use_custom = False
        self.custom_hold_ms = 10
        self.custom_delay_ms = 100
        self.custom_click_count = 1

        self.setFixedSize(46, 46)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

        center = QApplication.primaryScreen().availableGeometry().center()
        offset = ((index - 1) % 6) * 35
        self.move(center.x() - 23 + offset, center.y() - 23 + offset)

    def get_target_screen_pos(self) -> tuple[int, int]:
        pt = self.mapToGlobal(QPoint(self.width() // 2, self.height() // 2))
        return pt.x(), pt.y()

    def to_dict(self) -> dict:
        return {
            "x": self.x(),
            "y": self.y(),
            "click_type": self.click_type,
            "use_custom": self.use_custom,
            "custom_hold_ms": self.custom_hold_ms,
            "custom_delay_ms": self.custom_delay_ms,
            "custom_click_count": self.custom_click_count,
        }

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(3, 3, -3, -3)

        if self.click_type == "right":
            fill_color = QColor(249, 115, 22, 145)
            border_color = QColor(194, 65, 12, 245)
            suffix = "R"
        elif self.click_type == "double":
            fill_color = QColor(56, 189, 248, 145)
            border_color = QColor(3, 105, 161, 245)
            suffix = "D"
        else:
            fill_color = QColor(34, 197, 94, 130)
            border_color = QColor(21, 128, 61, 245)
            suffix = ""

        painter.setBrush(QBrush(fill_color))
        painter.setPen(QPen(border_color, 3.0))
        painter.drawEllipse(rect)

        painter.setPen(QPen(QColor(10, 10, 10)))
        font = QFont("Segoe UI", 12, QFont.Weight.Bold)
        painter.setFont(font)
        star = "*" if self.use_custom else ""
        label = f"{self.index}{suffix}{star}"
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.drag_pos and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        self.drag_pos = None

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #1c1c20; color: #f3f4f6; border: 1px solid #383842; border-radius: 8px; padding: 6px; }
            QMenu::item { padding: 6px 16px; border-radius: 5px; }
            QMenu::item:selected { background-color: #22c55e; color: #052e16; font-weight: bold; }
        """)
        act_edit = QAction("⚙️  Edit (Click Type & Speed)", self)
        act_del = QAction("🗑️  Delete Point", self)

        act_edit.triggered.connect(self.open_edit_dialog)
        act_del.triggered.connect(self.delete_self)

        menu.addAction(act_edit)
        menu.addSeparator()
        menu.addAction(act_del)
        menu.exec(event.globalPos())

    def open_edit_dialog(self):
        dlg = PointEditDialog(self, self)
        if dlg.exec():
            dlg.apply_changes()

    def delete_self(self):
        if self.on_delete_callback:
            self.on_delete_callback(self)
        self.close()


# ==========================================
# 5. Main Floating Bar + Settings Popups
# ==========================================
class MainController(QWidget):
    def __init__(self):
        super().__init__()
        self.active_mode = None
        self.current_shape = "rect"
        self.current_color = QColor(28, 28, 30, 255)
        self.current_hl_color = QColor(250, 204, 21, 95)
        self.covers = []
        self.covers_hidden = False
        self.covers_locked = False

        self.click_points = []
        self.is_running = False
        self.current_step_idx = 0
        self.completed_cycles = 0
        self.total_clicks_sent = 0
        self.drag_pos = None

        self.hotkey_name = "F6"
        self.hotkey_vk = HOTKEY_MAP["F6"]

        self.run_timer = QTimer(self)
        self.run_timer.setSingleShot(True)
        self.run_timer.timeout.connect(self.execute_click_step)

        self.prev_mouse_down = False
        self.prev_hotkey_down = False
        self.prev_esc_down = False
        self.last_outside_click_time = 0
        self.global_poll = QTimer(self)
        self.global_poll.timeout.connect(self.poll_global_inputs)
        self.global_poll.start(20)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.init_ui()

    def init_ui(self):
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(6, 6, 6, 6)
        self.root_layout.setSpacing(8)
        self.root_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        # ------------------------------------------
        # [Top Bar] Shapes + AutoClick + Presets + Quit
        # ------------------------------------------
        self.top_bar = QFrame()
        self.top_bar.setObjectName("TopBar")
        self.top_bar.setStyleSheet("""
            QFrame#TopBar {
                background-color: rgba(20, 20, 24, 245);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 22px;
            }
        """)
        bar_layout = QHBoxLayout(self.top_bar)
        bar_layout.setContentsMargins(10, 6, 10, 6)
        bar_layout.setSpacing(6)

        self.grip = QLabel("⋮⋮")
        self.grip.setCursor(Qt.CursorShape.SizeAllCursor)
        self.grip.setStyleSheet("color: rgba(255,255,255,100); font-weight: bold; padding: 0 4px;")

        self.mode_shape_btn = QPushButton("■  Shapes")
        self.mode_shape_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_shape_btn.setFixedHeight(32)
        self.mode_shape_btn.clicked.connect(lambda: self.toggle_popup("shape"))

        self.mode_auto_btn = QPushButton("⚡ AutoClick")
        self.mode_auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mode_auto_btn.setFixedHeight(32)
        self.mode_auto_btn.clicked.connect(lambda: self.toggle_popup("autoclick"))

        self.preset_btn = QPushButton("💾 Presets")
        self.preset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preset_btn.setFixedHeight(32)
        self.preset_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255,255,255,15);
                color: #e5e7eb;
                border: none;
                border-radius: 15px;
                padding: 0 12px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: rgba(255,255,255,28); }
        """)
        self.preset_btn.clicked.connect(self.show_preset_menu)

        self.quit_btn = QPushButton("✕")
        self.quit_btn.setFixedSize(26, 26)
        self.quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.quit_btn.setStyleSheet("""
            QPushButton { background: transparent; color: #9ca3af; border: none; border-radius: 13px; font-size: 13px; }
            QPushButton:hover { background: rgba(239, 68, 68, 0.25); color: #f87171; }
        """)
        self.quit_btn.clicked.connect(QApplication.quit)

        bar_layout.addWidget(self.grip)
        bar_layout.addWidget(self.mode_shape_btn)
        bar_layout.addWidget(self.mode_auto_btn)
        bar_layout.addWidget(self.preset_btn)
        bar_layout.addWidget(self.quit_btn)

        # ------------------------------------------
        # [Popup Panel 1] Shapes & Highlighter Settings
        # ------------------------------------------
        self.shape_popup = QFrame()
        self.shape_popup.setObjectName("PopupPanel")
        self.shape_popup.setStyleSheet(self.popup_stylesheet())
        sp_layout = QVBoxLayout(self.shape_popup)
        sp_layout.setContentsMargins(14, 12, 14, 12)
        sp_layout.setSpacing(10)

        sp_row1 = QHBoxLayout()
        self.add_shape_btn = QPushButton("+ Add Shape")
        self.add_shape_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_shape_btn.setStyleSheet("""
            QPushButton { background-color: #3b82f6; color: white; border: none; border-radius: 8px; padding: 6px 12px; font-weight: bold; }
            QPushButton:hover { background-color: #2563eb; }
        """)
        self.add_shape_btn.clicked.connect(self.create_cover)

        self.highlighter_btn = QPushButton("🖍️ Highlighter ∨")
        self.highlighter_btn.setToolTip("Create a translucent highlighter bar")
        self.highlighter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.highlighter_btn.setStyleSheet(self.sub_btn_style())
        self.highlighter_btn.clicked.connect(self.show_highlighter_menu)

        self.shape_select_btn = QPushButton("Style ∨")
        self.shape_select_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shape_select_btn.setStyleSheet(self.sub_btn_style())
        self.shape_select_btn.clicked.connect(self.show_shape_menu)

        self.palette_btn = QPushButton()
        self.palette_btn.setFixedSize(28, 28)
        self.palette_btn.setToolTip("Choose Color from Palette")
        self.palette_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.update_palette_icon()
        self.palette_btn.clicked.connect(self.pick_color)

        self.eyedropper_btn = QPushButton("✎")
        self.eyedropper_btn.setFixedSize(28, 28)
        self.eyedropper_btn.setToolTip("Pick Color from Screen")
        self.eyedropper_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.eyedropper_btn.setStyleSheet(self.sub_btn_style())
        self.eyedropper_btn.clicked.connect(self.start_screen_color_pick)

        sp_row1.addWidget(self.add_shape_btn)
        sp_row1.addWidget(self.highlighter_btn)
        sp_row1.addWidget(self.shape_select_btn)
        sp_row1.addWidget(self.palette_btn)
        sp_row1.addWidget(self.eyedropper_btn)

        sp_row2 = QHBoxLayout()
        self.hide_covers_btn = QPushButton("👁️ Hide All")
        self.hide_covers_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hide_covers_btn.setStyleSheet(self.sub_btn_style())
        self.hide_covers_btn.clicked.connect(self.toggle_hide_covers)

        self.lock_covers_btn = QPushButton("🔓 Unlocked")
        self.lock_covers_btn.setToolTip("Lock shapes in place and enable click-through")
        self.lock_covers_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lock_covers_btn.setStyleSheet(self.sub_btn_style())
        self.lock_covers_btn.clicked.connect(self.toggle_lock_covers)

        self.close_sp_btn = QPushButton("Close")
        self.close_sp_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_sp_btn.setStyleSheet(self.close_panel_btn_style())
        self.close_sp_btn.clicked.connect(lambda: self.toggle_popup(None))

        sp_row2.addWidget(self.hide_covers_btn)
        sp_row2.addWidget(self.lock_covers_btn)
        sp_row2.addStretch()
        sp_row2.addWidget(self.close_sp_btn)

        sp_layout.addLayout(sp_row1)
        sp_layout.addLayout(sp_row2)
        self.shape_popup.hide()

        # ------------------------------------------
        # [Popup Panel 2] AutoClick Settings
        # ------------------------------------------
        self.auto_popup = QFrame()
        self.auto_popup.setObjectName("PopupPanel")
        self.auto_popup.setStyleSheet(self.popup_stylesheet())
        ap_layout = QVBoxLayout(self.auto_popup)
        ap_layout.setContentsMargins(14, 12, 14, 12)
        ap_layout.setSpacing(10)

        ap_row1 = QHBoxLayout()
        self.add_point_btn = QPushButton("+ Add Point")
        self.add_point_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_point_btn.setStyleSheet("""
            QPushButton { background-color: #22c55e; color: #052e16; border: none; border-radius: 8px; padding: 6px 12px; font-weight: bold; }
            QPushButton:hover { background-color: #4ade80; }
        """)
        self.add_point_btn.clicked.connect(self.add_click_point)

        self.clear_points_btn = QPushButton("Clear All")
        self.clear_points_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_points_btn.setStyleSheet(self.sub_btn_style())
        self.clear_points_btn.clicked.connect(self.clear_all_points)

        ap_row1.addWidget(self.add_point_btn)
        ap_row1.addWidget(self.clear_points_btn)

        form_layout = QFormLayout()
        form_layout.setSpacing(8)

        self.click_mode_combo = QComboBox()
        self.click_mode_combo.addItems(["Sequential (1 → 2 → 3)", "Synchronized (Simultaneous)"])
        self.click_mode_combo.setStyleSheet(self.input_style())

        self.hold_speed_spin = QSpinBox()
        self.hold_speed_spin.setRange(0, 5000)
        self.hold_speed_spin.setSingleStep(5)
        self.hold_speed_spin.setValue(10)
        self.hold_speed_spin.setSuffix(" ms")
        self.hold_speed_spin.setStyleSheet(self.input_style())

        self.next_speed_spin = QSpinBox()
        self.next_speed_spin.setRange(1, 60000)
        self.next_speed_spin.setSingleStep(10)
        self.next_speed_spin.setValue(100)
        self.next_speed_spin.setSuffix(" ms")
        self.next_speed_spin.setStyleSheet(self.input_style())

        self.jitter_spin = QSpinBox()
        self.jitter_spin.setRange(0, 5000)
        self.jitter_spin.setSingleStep(5)
        self.jitter_spin.setValue(0)
        self.jitter_spin.setPrefix("± ")
        self.jitter_spin.setSuffix(" ms")
        self.jitter_spin.setToolTip("Add random variance to click intervals")
        self.jitter_spin.setStyleSheet(self.input_style())

        self.loop_count_spin = QSpinBox()
        self.loop_count_spin.setRange(0, 9999)
        self.loop_count_spin.setValue(0)
        self.loop_count_spin.setSpecialValueText("Infinite")
        self.loop_count_spin.setSuffix(" cycles")
        self.loop_count_spin.setStyleSheet(self.input_style())

        self.hotkey_combo = QComboBox()
        self.hotkey_combo.addItems(list(HOTKEY_MAP.keys()))
        self.hotkey_combo.setCurrentText("F6")
        self.hotkey_combo.setStyleSheet(self.input_style())
        self.hotkey_combo.currentTextChanged.connect(self.change_hotkey)

        lbl_style = "color: #d1d5db; font-size: 12px;"
        labels = [
            QLabel("Click Mode:"), QLabel("Hold Duration:"), QLabel("Interval Delay:"),
            QLabel("Random Jitter:"), QLabel("Repeat Cycles:"), QLabel("Start/Stop Key:")
        ]
        for l in labels:
            l.setStyleSheet(lbl_style)

        form_layout.addRow(labels[0], self.click_mode_combo)
        form_layout.addRow(labels[1], self.hold_speed_spin)
        form_layout.addRow(labels[2], self.next_speed_spin)
        form_layout.addRow(labels[3], self.jitter_spin)
        form_layout.addRow(labels[4], self.loop_count_spin)
        form_layout.addRow(labels[5], self.hotkey_combo)

        self.status_label = QLabel("Ready (F6 Start / ESC Emergency Stop)")
        self.status_label.setStyleSheet("color: #86efac; font-size: 11px;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ap_row3 = QHBoxLayout()
        self.start_auto_btn = QPushButton("▶ Start (F6)")
        self.start_auto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.start_auto_btn.setStyleSheet("""
            QPushButton { background-color: #3b82f6; color: white; border: none; border-radius: 8px; padding: 7px 14px; font-weight: bold; }
            QPushButton:hover { background-color: #2563eb; }
        """)
        self.start_auto_btn.clicked.connect(self.toggle_auto_click)

        self.close_ap_btn = QPushButton("Close")
        self.close_ap_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_ap_btn.setStyleSheet(self.close_panel_btn_style())
        self.close_ap_btn.clicked.connect(lambda: self.toggle_popup(None))

        ap_row3.addWidget(self.start_auto_btn)
        ap_row3.addStretch()
        ap_row3.addWidget(self.close_ap_btn)

        ap_layout.addLayout(ap_row1)
        ap_layout.addLayout(form_layout)
        ap_layout.addWidget(self.status_label)
        ap_layout.addLayout(ap_row3)
        self.auto_popup.hide()

        self.root_layout.addWidget(self.top_bar, 0, Qt.AlignmentFlag.AlignHCenter)
        self.root_layout.addWidget(self.shape_popup, 0, Qt.AlignmentFlag.AlignHCenter)
        self.root_layout.addWidget(self.auto_popup, 0, Qt.AlignmentFlag.AlignHCenter)

        self.update_mode_buttons()
        self.adjustSize()
        screen_geom = QApplication.primaryScreen().availableGeometry()
        self.move((screen_geom.width() - self.width()) // 2, 30)

    def popup_stylesheet(self):
        return """
            QFrame#PopupPanel {
                background-color: rgba(24, 24, 29, 248);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 16px;
            }
        """

    def sub_btn_style(self):
        return """
            QPushButton {
                background-color: rgba(255, 255, 255, 18);
                color: #e5e7eb;
                border: 1px solid rgba(255, 255, 255, 25);
                border-radius: 8px;
                padding: 5px 10px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 35); color: white; }
        """

    def close_panel_btn_style(self):
        return """
            QPushButton {
                background-color: rgba(255, 255, 255, 12);
                color: #9ca3af;
                border: none;
                border-radius: 8px;
                padding: 5px 12px;
                font-size: 12px;
            }
            QPushButton:hover { background-color: rgba(255, 255, 255, 28); color: white; }
        """

    def input_style(self):
        return """
            QSpinBox, QComboBox {
                background-color: #2b2b33;
                color: white;
                border: 1px solid #3f3f46;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
            }
            QComboBox QAbstractItemView {
                background-color: #2b2b33;
                color: white;
                selection-background-color: #3b82f6;
            }
        """

    def update_mode_buttons(self):
        base = """
            QPushButton {
                border-radius: 15px;
                padding: 0 14px;
                font-size: 13px;
                font-weight: bold;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
        """
        if self.active_mode == "shape":
            self.mode_shape_btn.setStyleSheet(base + "QPushButton { background-color: #3b82f6; color: white; border: none; }")
        else:
            self.mode_shape_btn.setStyleSheet(base + "QPushButton { background-color: rgba(255,255,255,15); color: #e5e7eb; border: none; } QPushButton:hover { background-color: rgba(255,255,255,28); }")

        if self.active_mode == "autoclick":
            self.mode_auto_btn.setStyleSheet(base + "QPushButton { background-color: #22c55e; color: #052e16; border: none; }")
        else:
            self.mode_auto_btn.setStyleSheet(base + "QPushButton { background-color: rgba(255,255,255,15); color: #e5e7eb; border: none; } QPushButton:hover { background-color: rgba(255,255,255,28); }")

    def toggle_popup(self, mode):
        if self.active_mode == mode:
            self.active_mode = None
        else:
            self.active_mode = mode

        self.shape_popup.setVisible(self.active_mode == "shape")
        self.auto_popup.setVisible(self.active_mode == "autoclick")
        self.update_mode_buttons()
        self.adjustSize()

    def change_hotkey(self, key_name: str):
        self.hotkey_name = key_name
        self.hotkey_vk = HOTKEY_MAP.get(key_name, 0x75)
        if not self.is_running:
            self.start_auto_btn.setText(f"▶ Start ({self.hotkey_name})")
            self.status_label.setText(f"Ready ({self.hotkey_name} Start / ESC Emergency Stop)")

    # ==========================================
    # Save / Load Presets
    # ==========================================
    def show_preset_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #1c1c20; color: #f3f4f6; border: 1px solid #3f3f46; border-radius: 8px; padding: 5px; }
            QMenu::item { padding: 6px 18px; border-radius: 5px; }
            QMenu::item:selected { background-color: #3b82f6; color: white; }
        """)
        act_save = QAction("💾  Save Current Preset...", self)
        act_load = QAction("📂  Load Preset File...", self)
        act_save.triggered.connect(self.save_preset)
        act_load.triggered.connect(self.load_preset)
        menu.addAction(act_save)
        menu.addAction(act_load)
        menu.exec(self.preset_btn.mapToGlobal(QPoint(0, self.preset_btn.height() + 4)))

    def save_preset(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Preset", "preset.json", "JSON Files (*.json)")
        if not path:
            return
        data = {
            "covers": [c.to_dict() for c in self.covers],
            "points": [p.to_dict() for p in self.click_points],
            "autoclick": {
                "mode_idx": self.click_mode_combo.currentIndex(),
                "hold_ms": self.hold_speed_spin.value(),
                "next_ms": self.next_speed_spin.value(),
                "jitter_ms": self.jitter_spin.value(),
                "loop_count": self.loop_count_spin.value(),
                "hotkey": self.hotkey_name,
            }
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_preset(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Preset", "", "JSON Files (*.json)")
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for c in list(self.covers):
            c.delete_cover()
        self.clear_all_points()

        for item in data.get("covers", []):
            rgba = item.get("bg_rgba", [28, 28, 30, 255])
            cover = CoverShape(
                item.get("shape_type", "rect"),
                QColor(*rgba),
                on_select_callback=self.on_cover_selected,
                on_delete_callback=self.remove_cover,
                on_duplicate_callback=self.duplicate_cover,
                is_highlighter=item.get("is_highlighter", False)
            )
            cover.setGeometry(item["x"], item["y"], item["w"], item["h"])
            rgb = item.get("text_rgb", [255, 255, 255])
            cover.text_color = QColor(*rgb)
            cover.font_size = item.get("font_size", 16)
            cover.update_text_style()
            cover.update_text_geometry()
            txt = item.get("text", "")
            if txt:
                cover.text_edit.setPlainText(txt)
                cover.text_edit.show()
            cover.deselect()
            cover.show()
            self.covers.append(cover)

        ac = data.get("autoclick", {})
        self.click_mode_combo.setCurrentIndex(ac.get("mode_idx", 0))
        self.hold_speed_spin.setValue(ac.get("hold_ms", 10))
        self.next_speed_spin.setValue(ac.get("next_ms", 100))
        self.jitter_spin.setValue(ac.get("jitter_ms", 0))
        self.loop_count_spin.setValue(ac.get("loop_count", 0))
        if ac.get("hotkey") in HOTKEY_MAP:
            self.hotkey_combo.setCurrentText(ac["hotkey"])

        for idx, p_item in enumerate(data.get("points", []), start=1):
            pt = AutoClickPoint(idx, on_delete_callback=self.remove_click_point)
            pt.move(p_item["x"], p_item["y"])
            pt.click_type = p_item.get("click_type", "left")
            pt.use_custom = p_item.get("use_custom", False)
            pt.custom_hold_ms = p_item.get("custom_hold_ms", 10)
            pt.custom_delay_ms = p_item.get("custom_delay_ms", 100)
            pt.custom_click_count = p_item.get("custom_click_count", 1)
            pt.show()
            self.click_points.append(pt)

    # ==========================================
    # Shapes & Highlighter Features
    # ==========================================
    def update_palette_icon(self):
        c = self.current_color
        self.palette_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba({c.red()}, {c.green()}, {c.blue()}, {c.alpha()});
                border: 2px solid white;
                border-radius: 14px;
            }}
        """)

    def apply_color_to_covers(self, color: QColor):
        self.current_color = QColor(color)
        self.update_palette_icon()
        visible = [c for c in self.covers if c.isVisible()]
        selected = [c for c in visible if c.is_selected]
        if selected:
            for c in selected:
                c.set_color(color, preserve_highlighter_alpha=True)
        elif visible:
            visible[-1].set_color(color, preserve_highlighter_alpha=True)

    def show_highlighter_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #1c1c20; color: #f3f4f6; border: 1px solid #3f3f46; border-radius: 8px; padding: 5px; }
            QMenu::item { padding: 6px 18px; border-radius: 5px; }
            QMenu::item:selected { background-color: #3b82f6; color: white; }
        """)
        for label, qcol in HIGHLIGHTER_COLORS:
            act = QAction(label, self)
            act.triggered.connect(lambda checked, c=qcol: self.create_highlighter(c))
            menu.addAction(act)

        menu.addSeparator()
        act_custom = QAction("🎨  Custom Color...", self)
        act_custom.triggered.connect(self.create_custom_highlighter)
        menu.addAction(act_custom)

        menu.exec(self.highlighter_btn.mapToGlobal(QPoint(0, self.highlighter_btn.height() + 4)))

    def create_custom_highlighter(self):
        dialog = QColorDialog(self.current_hl_color, self)
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        if dialog.exec() and dialog.selectedColor().isValid():
            picked = dialog.selectedColor()
            picked.setAlpha(95)
            self.create_highlighter(picked)

    def show_shape_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #1c1c20; color: #f3f4f6; border: 1px solid #3f3f46; border-radius: 8px; padding: 5px; }
            QMenu::item { padding: 6px 18px; border-radius: 5px; }
            QMenu::item:selected { background-color: #3b82f6; color: white; }
        """)
        shapes = [
            ("■  Rectangle", "rect"), ("▢  Rounded Rect", "round_rect"), ("●  Ellipse", "ellipse"),
            ("▲  Triangle", "triangle"), ("◆  Diamond", "diamond"), ("★  Star", "star"), ("💬 Speech Bubble", "bubble"),
        ]
        for label, key in shapes:
            act = QAction(label, self)
            act.triggered.connect(lambda checked, s=key: self.set_shape(s))
            menu.addAction(act)
        menu.exec(self.shape_select_btn.mapToGlobal(QPoint(0, self.shape_select_btn.height() + 4)))

    def set_shape(self, shape_type):
        self.current_shape = shape_type
        self.create_cover()

    def pick_color(self):
        dialog = QColorDialog(self.current_color, self)
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
        dialog.setWindowFlags(dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        if dialog.exec() and dialog.selectedColor().isValid():
            self.apply_color_to_covers(dialog.selectedColor())

    def start_screen_color_pick(self):
        self.hide()
        QTimer.singleShot(80, self._open_picker_overlay)

    def _open_picker_overlay(self):
        def on_picked(color: QColor):
            self.show()
            self.apply_color_to_covers(color)

        self.picker = ScreenColorPicker(on_picked)
        self.picker.destroyed.connect(self.show)
        self.picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.picker.showFullScreen()

    def on_cover_selected(self, selected_cover):
        for c in self.covers:
            if c is not selected_cover:
                c.deselect()

    def remove_cover(self, target_cover):
        if target_cover in self.covers:
            self.covers.remove(target_cover)

    def duplicate_cover(self, source_cover: CoverShape):
        for c in self.covers:
            c.deselect()
        dup = CoverShape(
            source_cover.shape_type,
            source_cover.bg_color,
            on_select_callback=self.on_cover_selected,
            on_delete_callback=self.remove_cover,
            on_duplicate_callback=self.duplicate_cover,
            is_highlighter=source_cover.is_highlighter
        )
        g = source_cover.geometry()
        dup.setGeometry(g.x() + 25, g.y() + 25, g.width(), g.height())
        dup.text_color = QColor(source_cover.text_color)
        dup.font_size = source_cover.font_size
        dup.update_text_style()
        dup.update_text_geometry()
        txt = source_cover.text_edit.toPlainText()
        if txt:
            dup.text_edit.setPlainText(txt)
            dup.text_edit.show()
        dup.show()
        self.covers.append(dup)

    def create_cover(self):
        for c in self.covers:
            c.deselect()
        cover = CoverShape(
            self.current_shape,
            self.current_color,
            on_select_callback=self.on_cover_selected,
            on_delete_callback=self.remove_cover,
            on_duplicate_callback=self.duplicate_cover,
            is_highlighter=False
        )
        cover.show()
        self.covers.append(cover)
        self.covers_hidden = False
        self.hide_covers_btn.setText("👁️ Hide All")
        if self.covers_locked:
            cover.set_locked(True)

    def create_highlighter(self, color: QColor = None):
        """Create a translucent highlighter bar with the selected color"""
        if color is not None:
            self.current_hl_color = QColor(color)
        for c in self.covers:
            c.deselect()
        hl = CoverShape(
            "round_rect",
            self.current_hl_color,
            on_select_callback=self.on_cover_selected,
            on_delete_callback=self.remove_cover,
            on_duplicate_callback=self.duplicate_cover,
            is_highlighter=True
        )
        hl.resize(320, 42)
        hl.show()
        self.covers.append(hl)
        self.covers_hidden = False
        self.hide_covers_btn.setText("👁️ Hide All")
        if self.covers_locked:
            hl.set_locked(True)

    def toggle_hide_covers(self):
        if not self.covers:
            return
        self.covers_hidden = not self.covers_hidden
        for c in self.covers:
            c.setVisible(not self.covers_hidden)
        self.hide_covers_btn.setText("👁️ Show All" if self.covers_hidden else "👁️ Hide All")

    def toggle_lock_covers(self):
        self.covers_locked = not self.covers_locked
        for c in self.covers:
            c.set_locked(self.covers_locked)
        if self.covers_locked:
            self.lock_covers_btn.setText("🔒 Locked")
            self.lock_covers_btn.setStyleSheet("""
                QPushButton { background-color: #f59e0b; color: #1c1917; border: none; border-radius: 8px; padding: 5px 10px; font-size: 12px; font-weight: bold; }
            """)
        else:
            self.lock_covers_btn.setText("🔓 Unlocked")
            self.lock_covers_btn.setStyleSheet(self.sub_btn_style())

    # ==========================================
    # Auto-Click Point Management & Execution
    # ==========================================
    def add_click_point(self):
        idx = len(self.click_points) + 1
        pt = AutoClickPoint(idx, on_delete_callback=self.remove_click_point)
        pt.show()
        self.click_points.append(pt)

    def remove_click_point(self, pt):
        if pt in self.click_points:
            self.click_points.remove(pt)
        for i, p in enumerate(self.click_points, start=1):
            p.index = i
            p.update()

    def clear_all_points(self):
        if self.is_running:
            self.stop_auto_click()
        for pt in self.click_points:
            pt.close()
        self.click_points.clear()

    def start_auto_click(self):
        if self.is_running:
            return
        if not self.click_points:
            self.add_click_point()
        self.is_running = True
        self.current_step_idx = 0
        self.completed_cycles = 0
        self.total_clicks_sent = 0

        for pt in self.click_points:
            set_window_click_through(pt, True)

        self.start_auto_btn.setText(f"⏹ Stop ({self.hotkey_name})")
        self.start_auto_btn.setStyleSheet("""
            QPushButton { background-color: #ef4444; color: white; border: none; border-radius: 8px; padding: 7px 14px; font-weight: bold; }
        """)
        self.execute_click_step()

    def stop_auto_click(self):
        if not self.is_running:
            return
        self.is_running = False
        self.run_timer.stop()

        for pt in self.click_points:
            set_window_click_through(pt, False)

        self.status_label.setText(f"Stopped · Total Clicks: {self.total_clicks_sent}")
        self.start_auto_btn.setText(f"▶ Start ({self.hotkey_name})")
        self.start_auto_btn.setStyleSheet("""
            QPushButton { background-color: #3b82f6; color: white; border: none; border-radius: 8px; padding: 7px 14px; font-weight: bold; }
        """)

    def toggle_auto_click(self):
        if self.is_running:
            self.stop_auto_click()
        else:
            self.start_auto_click()

    def click_point_safely(self, pt_widget: AutoClickPoint, hold_ms: int):
        tx, ty = pt_widget.get_target_screen_pos()
        send_standard_autoclick(tx, ty, hold_ms, pt_widget.click_type)
        self.total_clicks_sent += 1
        self.status_label.setText(f"Running ({self.hotkey_name} / ESC Stop) · Clicks: {self.total_clicks_sent}")

    def apply_jitter(self, base_ms: int) -> int:
        jitter = self.jitter_spin.value()
        if jitter <= 0:
            return max(1, base_ms)
        delta = random.randint(-jitter, jitter)
        return max(1, base_ms + delta)

    def execute_click_step(self):
        if not self.is_running or not self.click_points:
            return

        is_sync_mode = (self.click_mode_combo.currentIndex() == 1)
        default_hold = self.hold_speed_spin.value()
        default_next_delay = self.next_speed_spin.value()
        max_loops = self.loop_count_spin.value()

        if is_sync_mode:
            for pt in self.click_points:
                hold = pt.custom_hold_ms if pt.use_custom else default_hold
                count = pt.custom_click_count if pt.use_custom else 1
                for _ in range(count):
                    self.click_point_safely(pt, hold)

            self.completed_cycles += 1
            next_wait = self.apply_jitter(default_next_delay)
        else:
            if self.current_step_idx >= len(self.click_points):
                self.current_step_idx = 0

            pt = self.click_points[self.current_step_idx]
            hold = pt.custom_hold_ms if pt.use_custom else default_hold
            raw_wait = pt.custom_delay_ms if pt.use_custom else default_next_delay
            next_wait = self.apply_jitter(raw_wait)
            count = pt.custom_click_count if pt.use_custom else 1

            for c_idx in range(count):
                self.click_point_safely(pt, hold)
                if c_idx < count - 1:
                    time.sleep(0.005)

            self.current_step_idx += 1
            if self.current_step_idx >= len(self.click_points):
                self.current_step_idx = 0
                self.completed_cycles += 1

        if max_loops > 0 and self.completed_cycles >= max_loops:
            self.stop_auto_click()
            return

        self.run_timer.start(next_wait)

    # ==========================================
    # Global Input Polling (Outside Double-Click & Hotkeys)
    # ==========================================
    def poll_global_inputs(self):
        if sys.platform != "win32":
            return

        hk_down = bool(user32.GetAsyncKeyState(self.hotkey_vk) & 0x8000)
        if hk_down and not self.prev_hotkey_down:
            self.toggle_auto_click()
        self.prev_hotkey_down = hk_down

        esc_down = bool(user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000)
        if esc_down and not self.prev_esc_down and self.is_running:
            self.stop_auto_click()
        self.prev_esc_down = esc_down

        if self.is_running or self.covers_locked:
            return

        is_down = bool(user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)
        if is_down and not self.prev_mouse_down:
            cursor_pos = self.cursor().pos()
            clicked_inside = self.geometry().contains(cursor_pos)
            if not clicked_inside:
                for cover in self.covers:
                    if cover.isVisible() and cover.geometry().contains(cursor_pos):
                        clicked_inside = True
                        break

            if not clicked_inside:
                now = time.time() * 1000
                if now - self.last_outside_click_time < 450:
                    for cover in self.covers:
                        if cover.isVisible():
                            cover.deselect()
                    self.last_outside_click_time = 0
                else:
                    self.last_outside_click_time = now

        self.prev_mouse_down = is_down

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.drag_pos and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)

    def mouseReleaseEvent(self, event):
        self.drag_pos = None


if __name__ == "__main__":
    app = QApplication(sys.argv)
    controller = MainController()
    controller.show()
    sys.exit(app.exec())

