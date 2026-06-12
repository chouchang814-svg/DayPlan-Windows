"""V2.12 桌面浮窗小组件 - 位置记忆 + 透明度可调"""
from datetime import datetime
from typing import List, Optional, Tuple
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont, QColor, QPainter, QPen, QBrush
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QFrame, QGraphicsDropShadowEffect
)

from ..models import Task, PENDING, OVERDUE, COMPLETED, EARLY
from .. import theme_mode
from .. import styles


# V2.12 透明度范围(%)
OPACITY_MIN = 50
OPACITY_MAX = 100
OPACITY_DEFAULT = 100


def _alpha_from_opacity(opacity: int) -> int:
    """V2.12 透明度 50-100 → alpha 128-255"""
    opacity = max(OPACITY_MIN, min(OPACITY_MAX, opacity))
    # 50% → 128, 100% → 255
    return int(128 + (opacity - OPACITY_MIN) * (255 - 128) / (OPACITY_MAX - OPACITY_MIN))


class _TaskMiniCard(QFrame):
    """浮窗里的迷你任务卡"""
    clicked = Signal(str)  # task id

    def __init__(self, task: Task, parent=None):
        super().__init__(parent)
        self.task = task
        self._build()

    def _build(self):
        self.setObjectName("FloatingTaskMini")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        # 优先级色点
        dot = QLabel()
        dot.setFixedWidth(8)
        dot.setFixedHeight(8)
        color = self.task.priority_color() if self.task.priority > 0 else "#9E9E9E"
        dot.setStyleSheet(
            f"background: {color}; border-radius: 4px; min-width: 8px; max-width: 8px;"
        )
        layout.addWidget(dot, 0, Qt.AlignmentFlag.AlignVCenter)

        # 标题 + 时间
        text_col = QVBoxLayout()
        text_col.setSpacing(0)
        title = QLabel(self.task.title)
        title.setWordWrap(True)
        title.setStyleSheet(
            "color: #ECEFF4; font-size: 12px; font-weight: 700; "
            "background: transparent;"
        )
        text_col.addWidget(title)

        # 时间
        due = self.task.get_due()
        if due:
            time_lbl = QLabel(f"⏰ {due.strftime('%m-%d %H:%M')}")
            time_lbl.setStyleSheet(
                "color: #B0BEC5; font-size: 10px; font-weight: 500; "
                "background: transparent;"
            )
            text_col.addWidget(time_lbl)
        layout.addLayout(text_col, 1)

        # 状态图标
        st = self.task.get_status()
        if st == OVERDUE:
            icon = "⚠️"
        elif st == PENDING:
            icon = "📌"
        else:
            icon = ""
        if icon:
            icon_lbl = QLabel(icon)
            icon_lbl.setStyleSheet("background: transparent; font-size: 14px;")
            layout.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

        # 鼠标点击事件
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mousePressEvent = lambda ev: self.clicked.emit(self.task.id)


class FloatingWidget(QWidget):
    """V2.12 桌面浮窗 - 显示今日 3 个最高优先级任务 + 位置记忆 + 透明度可调"""
    jump_to_task = Signal(str)  # 任务 id
    closed = Signal()
    toggle_pomodoro = Signal()  # 切换番茄钟
    position_changed = Signal(int, int)  # V2.12 拖动结束发新位置
    opacity_changed = Signal(int)  # V2.12 透明度改了

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FloatingWidget")
        # 无边框 + 置顶 + 工具窗口(不出现在任务栏)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        # 半透明支持
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        # 拖动
        self._drag_pos: QPoint = None
        self._drag_offset: QPoint = None
        # 任务列表
        self._tasks: List[Task] = []
        # V2.12 当前透明度(50-100)
        self._opacity = OPACITY_DEFAULT
        # 默认尺寸
        self.setFixedSize(280, 260)
        self._build()
        # 位置由 main_window 调用 restore_position() 设置
        # 没设置过则 _position_at_corner 兜底
        self._position_at_corner()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # 主容器
        self.container = QFrame(self)
        self.container.setObjectName("FloatingContainer")
        self._refresh_container_style()  # V2.12 圆角 + alpha 动态

        # 容器内布局
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # ===== 标题栏 =====
        title_row = QHBoxLayout()
        title_row.setSpacing(4)
        title_label = QLabel("📌 今日优先")
        title_label.setStyleSheet(
            "color: #FFAB91; font-size: 13px; font-weight: 800; "
            "background: transparent; letter-spacing: 1px;"
        )
        title_row.addWidget(title_label)
        title_row.addStretch(1)

        # 番茄钟小按钮
        self.btn_pomo = QPushButton("🍅")
        self.btn_pomo.setFixedSize(22, 22)
        self.btn_pomo.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pomo.setStyleSheet(
            "QPushButton { background: transparent; border: none; "
            "color: white; font-size: 14px; }"
            "QPushButton:hover { background: rgba(255, 255, 255, 25); border-radius: 11px; }"
        )
        self.btn_pomo.setToolTip("启动番茄钟")
        self.btn_pomo.clicked.connect(self.toggle_pomodoro.emit)
        title_row.addWidget(self.btn_pomo)

        # 关闭按钮
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setStyleSheet(
            "QPushButton { background: transparent; border: none; "
            "color: #B0BEC5; font-size: 14px; font-weight: 700; }"
            "QPushButton:hover { background: #C62828; color: white; border-radius: 11px; }"
        )
        self.btn_close.setToolTip("关闭浮窗")
        self.btn_close.clicked.connect(self._on_close)
        title_row.addWidget(self.btn_close)

        layout.addLayout(title_row)

        # ===== 任务列表 =====
        self.tasks_host = QWidget()
        self.tasks_layout = QVBoxLayout(self.tasks_host)
        self.tasks_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_layout.setSpacing(4)
        layout.addWidget(self.tasks_host, 1)

        # 底部:展开主程序按钮
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(4)
        bottom_row.addStretch(1)
        self.btn_open = QPushButton("打开 DayPlan  ↗")
        self.btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open.setStyleSheet(
            "QPushButton { background: rgba(255, 138, 101, 180); color: white; "
            "border: none; border-radius: 8px; padding: 4px 10px; "
            "font-size: 11px; font-weight: 700; }"
            "QPushButton:hover { background: rgba(255, 138, 101, 230); }"
        )
        self.btn_open.clicked.connect(self._on_open_main)
        bottom_row.addWidget(self.btn_open)
        layout.addLayout(bottom_row)

        outer.addWidget(self.container)

    def _refresh_container_style(self):
        """V2.12 根据 _opacity 刷新容器背景 alpha"""
        a = _alpha_from_opacity(self._opacity)
        self.container.setStyleSheet(f"""
            QFrame#FloatingContainer {{
                background: rgba(30, 30, 46, {a});
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 14px;
            }}
            QFrame#FloatingTaskMini {{
                background: rgba(255, 255, 255, 12);
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 8px;
                margin: 2px 0;
            }}
            QFrame#FloatingTaskMini:hover {{
                background: rgba(255, 255, 255, 25);
                border: 1px solid rgba(255, 255, 255, 40);
            }}
        """)
        # 阴影
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.container.setGraphicsEffect(shadow)

    def _position_at_corner(self):
        """放在屏幕右下角(默认位置)"""
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            x = geo.right() - self.width() - 30
            y = geo.bottom() - self.height() - 60
            self.move(x, y)

    def restore_position(self, x: int, y: int) -> None:
        """V2.12 恢复保存的位置(校验是否在屏幕内,防止拖到看不见的地方)"""
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.availableGeometry()
        # 至少留 50x50 露在屏幕内
        min_x = geo.left() - self.width() + 50
        max_x = geo.right() - 50
        min_y = geo.top() - 20
        max_y = geo.bottom() - 50
        x = max(min_x, min(max_x, int(x)))
        y = max(min_y, min(max_y, int(y)))
        self.move(x, y)

    def current_position(self) -> Tuple[int, int]:
        """V2.12 读当前 (x, y)"""
        p = self.pos()
        return (p.x(), p.y())

    def set_opacity(self, opacity: int) -> None:
        """V2.12 设置透明度(50-100,夹紧)"""
        opacity = max(OPACITY_MIN, min(OPACITY_MAX, int(opacity)))
        if opacity == self._opacity:
            return
        self._opacity = opacity
        self._refresh_container_style()
        self.opacity_changed.emit(opacity)

    def get_opacity(self) -> int:
        return self._opacity

    def set_tasks(self, tasks: List[Task]):
        """更新任务列表"""
        self._tasks = list(tasks)
        # 清空旧
        while self.tasks_layout.count():
            it = self.tasks_layout.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        if not self._tasks:
            empty = QLabel("🎉 今日清空,休息一下!")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet(
                "color: #B0BEC5; font-size: 12px; font-weight: 600; "
                "background: transparent; padding: 18px 0;"
            )
            self.tasks_layout.addWidget(empty)
        else:
            for t in self._tasks[:5]:  # 最多显示 5 个
                card = _TaskMiniCard(t)
                card.clicked.connect(self._on_task_click)
                self.tasks_layout.addWidget(card)

        self.tasks_layout.addStretch(1)

    def _on_task_click(self, task_id: str):
        self.jump_to_task.emit(task_id)

    def _on_open_main(self):
        # 发送一个"打开主程序"信号,让 main_window show + raise
        # 浮窗本身保留,用户可在主程序编辑
        self.closed_signal_for_open = True
        self.jump_to_task.emit("__OPEN_MAIN__")

    def _on_close(self):
        self.closed.emit()
        self.hide()

    # ===== 拖动支持 =====
    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = ev.globalPosition().toPoint()
            self._drag_offset = ev.position().toPoint()
            ev.accept()

    def mouseMoveEvent(self, ev):
        if self._drag_pos is not None and self._drag_offset is not None:
            cur = ev.globalPosition().toPoint()
            self.move(cur - self._drag_offset)
            ev.accept()

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = None
            self._drag_offset = None
            # V2.12 拖动结束,emit 新位置让 main_window 保存
            x, y = self.current_position()
            self.position_changed.emit(x, y)
            ev.accept()

    def mouseDoubleClickEvent(self, ev):
        # 双击空白 = 打开主程序
        if ev.button() == Qt.MouseButton.LeftButton:
            self.jump_to_task.emit("__OPEN_MAIN__")
