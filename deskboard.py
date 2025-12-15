import sys
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtCore import Qt, QPoint, QObject
from PySide6.QtGui import QPainter, QPen, QColor, QIcon, QPixmap, QAction
from PySide6.QtWidgets import QWidget
class DrawingCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.drawing = False
        self.last_point = QPoint()
        self.lines = []
        self.current_line = []
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.showFullScreen()
        self.pen_color = QColor(255, 0, 0, 255)
        self.pen_width = 3
        self.eraser_width = 20
        self.is_eraser_mode = False
        self.click_through = False
        self.setVisible(True)
        self.raise_()
        self.activateWindow()
    def toggle_click_through(self):
        self.click_through = not self.click_through
        base_flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
        if self.click_through:
            self.setWindowFlags(base_flags | Qt.WindowType.WindowTransparentForInput)
        else:
            self.setWindowFlags(base_flags)
        self.show()
        return self.click_through
    def clear_drawing(self):
        self.lines.clear()
        self.current_line.clear()
        self.update()
    def set_pen_color(self, color):
        self.pen_color = color
    def toggle_eraser(self):
        self.is_eraser_mode = not self.is_eraser_mode
        return self.is_eraser_mode
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drawing = True
            self.last_point = event.position().toPoint()
            self.current_line = [self.last_point]
    def mouseMoveEvent(self, event):
        if self.drawing and event.buttons() & Qt.MouseButton.LeftButton:
            current_point = event.position().toPoint()
            self.current_line.append(current_point)
            self.last_point = current_point
            self.update()
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drawing:
            self.drawing = False
            if self.current_line:
                if self.is_eraser_mode:
                    current_color = QColor(0, 0, 0, 1)
                else:
                    current_color = QColor(self.pen_color)
                current_width = self.eraser_width if self.is_eraser_mode else self.pen_width
                self.lines.append((self.current_line.copy(), current_color, current_width))
                self.current_line.clear()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 1))
        for line_data in self.lines:
            line, color, width = line_data
            if color.alpha() == 1 and color.red() == 0 and color.green() == 0 and color.blue() == 0:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
                pen = QPen(QColor(255, 255, 255, 255), width, Qt.PenStyle.SolidLine,
                           Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            else:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                pen = QPen(color, width, Qt.PenStyle.SolidLine,
                           Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            for i in range(len(line) - 1):
                painter.drawLine(line[i], line[i + 1])
        if self.is_eraser_mode:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            pen = QPen(QColor(255, 255, 255, 255), self.eraser_width, Qt.PenStyle.SolidLine,
                       Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        else:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            pen = QPen(self.pen_color, self.pen_width, Qt.PenStyle.SolidLine,
                       Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for i in range(len(self.current_line) - 1):
            painter.drawLine(self.current_line[i], self.current_line[i + 1])
class OverlayApp(QObject):
    def __init__(self):
        super().__init__()
        self.create_tray_icon()
        self.canvas = DrawingCanvas()
    def create_tray_icon(self):
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor(255, 0, 0))
        icon = QIcon(pixmap)
        self.tray_icon = QSystemTrayIcon(icon, self)
        menu = QMenu()
        self.toggle_action = QAction("Click Through: OFF", self)
        self.toggle_action.triggered.connect(self.toggle_click_through)
        menu.addAction(self.toggle_action)
        self.eraser_action = QAction("Eraser: OFF", self)
        self.eraser_action.triggered.connect(self.toggle_eraser)
        menu.addAction(self.eraser_action)
        show_action = QAction("Show/Raise Canvas", self)
        show_action.triggered.connect(self.show_canvas)
        menu.addAction(show_action)
        clear_action = QAction("Clear Drawing", self)
        clear_action.triggered.connect(self.clear_drawing)
        menu.addAction(clear_action)
        color_menu = QMenu("Pen Color", menu)
        colors = {
            "Red": QColor(255, 0, 0, 255),
            "Blue": QColor(0, 0, 255, 255),
            "Green": QColor(0, 255, 0, 255),
            "Yellow": QColor(255, 255, 0, 255),
            "White": QColor(255, 255, 255, 255),
            "Black": QColor(0, 0, 0, 255),
            "Orange": QColor(255, 165, 0, 255),
            "Purple": QColor(128, 0, 128, 255)
        }
        for color_name, color_value in colors.items():
            color_action = QAction(color_name, self)
            color_action.triggered.connect(lambda checked=False, c=color_value: self.change_color(c))
            color_menu.addAction(color_action)
        menu.addMenu(color_menu)
        menu.addSeparator()
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.show()
    def show_canvas(self):
        self.canvas.show()
        self.canvas.raise_()
        self.canvas.activateWindow()
    def clear_drawing(self):
        if hasattr(self, 'canvas'):
            self.canvas.clear_drawing()
    def toggle_click_through(self):
        if hasattr(self, 'canvas'):
            is_click_through = self.canvas.toggle_click_through()
            status = "ON" if is_click_through else "OFF"
            self.toggle_action.setText(f"Click Through: {status}")
    def change_color(self, color):
        if hasattr(self, 'canvas'):
            self.canvas.set_pen_color(color)
    def toggle_eraser(self):
        if hasattr(self, 'canvas'):
            is_eraser = self.canvas.toggle_eraser()
            status = "ON" if is_eraser else "OFF"
            self.eraser_action.setText(f"Eraser: {status}")
    def quit_app(self):
        self.tray_icon.hide()
        if hasattr(self, 'canvas'):
            self.canvas.close()
        QApplication.quit()
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    overlay = OverlayApp()
    sys.exit(app.exec())