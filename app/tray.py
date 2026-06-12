"""系统托盘 + 闪烁提醒"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QFont
from PySide6.QtWidgets import QSystemTrayIcon, QMenu

from . import APP_NAME, APP_VERSION


def _make_icon(bg_color: str, letter: str = "D", border_color: str = "") -> QIcon:
    """生成应用图标：彩色圆 + 字母（必须在 QApplication 创建后调用）"""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    try:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor(bg_color))
        pen = p.pen()
        if border_color:
            pen.setColor(QColor(border_color))
            pen.setWidth(4)
        else:
            pen.setStyle(Qt.PenStyle.NoPen)
        p.setPen(pen)
        p.drawEllipse(4, 4, 56, 56)
        p.setPen(QColor("white"))
        font = QFont("Microsoft YaHei", 28, QFont.Weight.Bold)
        p.setFont(font)
        p.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, letter)
    finally:
        p.end()
    return QIcon(pixmap)


# 缓存两个图标 - 延迟到首次访问时创建（避免 import 阶段无 QPainter）
_ICON_NORMAL = None
_ICON_ALERT = None


def _get_icon_normal() -> QIcon:
    global _ICON_NORMAL
    if _ICON_NORMAL is None:
        _ICON_NORMAL = _make_icon("#FF8A65", "D")
    return _ICON_NORMAL


def _get_icon_alert() -> QIcon:
    global _ICON_ALERT
    if _ICON_ALERT is None:
        _ICON_ALERT = _make_icon("#C62828", "!", "#FFEB3B")
    return _ICON_ALERT


def make_app_icon() -> QIcon:
    """对外公开：获取应用主图标"""
    return _get_icon_normal()


class TrayIcon(QSystemTrayIcon):
    """
    系统托盘，支持闪烁：
      - set_flash(True): 开始 500ms 切换图标
      - set_flash(False): 停止闪烁，恢复正常
    """
    def __init__(self, on_show, on_quit, on_quick_add=None, on_export_report=None, parent=None):
        super().__init__(_get_icon_normal(), parent)
        self.setToolTip(f"{APP_NAME} {APP_VERSION}")

        self._flashing = False
        self._flash_state = False
        self._flash_timer = QTimer(self)
        self._flash_timer.setInterval(500)
        self._flash_timer.timeout.connect(self._on_flash_tick)

        menu = QMenu()
        self.menu_widget = menu  # 暴露给测试 / 调试用
        self.act_show = QAction("📂 打开主界面", menu)
        self.act_show.triggered.connect(on_show)
        menu.addAction(self.act_show)
        # V3.2.1 快速添加(全局快捷键 Ctrl+Shift+A 等价项)
        if on_quick_add is not None:
            self.act_quick_add = QAction("➕ 快速添加...  (Ctrl+Shift+A)", menu)
            self.act_quick_add.triggered.connect(on_quick_add)
            menu.addAction(self.act_quick_add)
        menu.addSeparator()
        # V3.2.2 月度回顾报告导出
        if on_export_report is not None:
            self.act_export_report = QAction("📊 导出本月回顾报告...", menu)
            self.act_export_report.triggered.connect(on_export_report)
            menu.addAction(self.act_export_report)
            menu.addSeparator()
        self.act_quit = QAction("❌ 退出", menu)
        self.act_quit.triggered.connect(on_quit)
        menu.addAction(self.act_quit)
        self.setContextMenu(menu)

    def set_flash(self, on: bool, hint: str = ""):
        """开启/关闭托盘闪烁"""
        if on and not self._flashing:
            self._flashing = True
            self._flash_state = False
            self._flash_timer.start()
            self._on_flash_tick()  # 立即切到 alert 图标
            if hint:
                self.setToolTip(f"⚠️ {APP_NAME} - {hint}")
        elif not on and self._flashing:
            self._flashing = False
            self._flash_timer.stop()
            self.setIcon(_get_icon_normal())
            self.setToolTip(f"{APP_NAME} {APP_VERSION}")

    def _on_flash_tick(self):
        self._flash_state = not self._flash_state
        self.setIcon(_get_icon_alert() if self._flash_state else _get_icon_normal())
