"""
V2.3.0 番茄钟面板 - 内嵌在主窗口右侧
- 标题 + 任务选择
- 大倒计时显示
- 进度环
- 控制按钮（开始/暂停/重置/跳过）
- 番茄计数（🍅 × N）
"""
from datetime import datetime
from typing import List, Optional

from PySide6.QtCore import Qt, Signal, QSize, QRect
from PySide6.QtGui import QFont, QPainter, QColor, QPen, QBrush
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QFrame, QProgressBar, QSizePolicy, QMessageBox
)

from ..models import Task, PENDING, COMPLETED, EARLY, OVERDUE
from ..pomodoro import Pomodoro, PHASE_FOCUS, PHASE_SHORT, PHASE_LONG, PHASE_IDLE


class CircularProgress(QWidget):
    """圆环进度条（自绘）"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(160, 160)
        self.setMaximumSize(200, 200)
        self._progress: float = 0.0
        self._color_bg = QColor("#FFE0B2")
        self._color_fg = QColor("#FF7043")
        self._color_idle = QColor("#CFD8DC")
        self._color_idle_fg = QColor("#607D8B")
        self._text = "25:00"
        self._sub_text = "🍅 专注"
        self._is_idle = True

    def set_progress(self, p: float):
        self._progress = max(0.0, min(1.0, p))
        self.update()

    def set_colors(self, is_idle: bool, phase_color: QColor = None):
        self._is_idle = is_idle
        if is_idle:
            self._color_fg = self._color_idle
        elif phase_color:
            self._color_fg = phase_color
        self.update()

    def set_text(self, text: str, sub: str = ""):
        self._text = text
        if sub:
            self._sub_text = sub
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2
        r = min(w, h) // 2 - 12

        # 背景环
        p.setPen(QPen(self._color_bg, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # 前景进度
        if not self._is_idle and self._progress > 0:
            # Qt 用 1/16 度，画弧度
            angle = int(self._progress * 360 * 16)
            p.setPen(QPen(self._color_fg, 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(cx - r, cy - r, r * 2, r * 2, 90 * 16, -angle)

        # 大字 mm:ss
        p.setPen(QColor("#263238") if self._is_idle else self._color_fg.darker(120))
        p.setFont(QFont("Microsoft YaHei", 28, QFont.Weight.Bold))
        p.drawText(QRect(0, cy - 24, w, 48),
                   Qt.AlignmentFlag.AlignCenter, self._text)

        # 副标题
        p.setPen(QColor("#607D8B"))
        p.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        p.drawText(QRect(0, cy + 22, w, 24),
                   Qt.AlignmentFlag.AlignCenter, self._sub_text)


class PomodoroPanel(QFrame):
    """V2.3.0 番茄钟面板"""

    # 信号
    pomodoro_finished = Signal(str)        # 完成一个番茄（task_id）
    request_pop_out = Signal()              # 请求弹窗
    request_add_task = Signal()             # 请求新建任务

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PomodoroPanel")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setMinimumWidth(220)
        self.setMaximumWidth(280)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        self._tasks: List[Task] = []
        self._pomodoro = Pomodoro(self)
        self._build()
        self._wire()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 14, 12, 14)
        root.setSpacing(8)

        # 标题
        title_row = QHBoxLayout()
        title = QLabel("🍅 番茄钟")
        title.setFont(QFont("Microsoft YaHei", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #BF360C; background: transparent;")
        title_row.addWidget(title)
        title_row.addStretch(1)
        self.btn_pop = QPushButton("↗")
        self.btn_pop.setObjectName("PopOutBtn")
        self.btn_pop.setFixedSize(24, 24)
        self.btn_pop.setToolTip("弹出小窗")
        self.btn_pop.setCursor(Qt.CursorShape.PointingHandCursor)
        title_row.addWidget(self.btn_pop)
        root.addLayout(title_row)

        # 圆环
        self.circle = CircularProgress()
        ring_row = QHBoxLayout()
        ring_row.addStretch(1)
        ring_row.addWidget(self.circle)
        ring_row.addStretch(1)
        root.addLayout(ring_row)

        # 任务选择
        task_lbl = QLabel("当前任务")
        task_lbl.setStyleSheet("color: #455A64; font-size: 11px; font-weight: 700; background: transparent;")
        root.addWidget(task_lbl)

        self.cmb_task = QComboBox()
        self.cmb_task.setObjectName("PomoTaskCombo")
        self.cmb_task.setMinimumHeight(28)
        root.addWidget(self.cmb_task)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_start = QPushButton("▶ 开始")
        self.btn_start.setObjectName("PrimaryBtn")
        self.btn_start.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_start.setMinimumHeight(32)
        btn_row.addWidget(self.btn_start)

        self.btn_reset = QPushButton("⟲")
        self.btn_reset.setObjectName("ResetBtn")
        self.btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_reset.setFixedSize(32, 32)
        self.btn_reset.setToolTip("重置")
        btn_row.addWidget(self.btn_reset)
        root.addLayout(btn_row)

        # 短休 / 长休 手动按钮
        brk_row = QHBoxLayout()
        brk_row.setSpacing(6)
        self.btn_short = QPushButton("☕ 短休")
        self.btn_short.setObjectName("BreakBtn")
        self.btn_short.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_short.setMinimumHeight(28)
        brk_row.addWidget(self.btn_short)
        self.btn_long = QPushButton("🌿 长休")
        self.btn_long.setObjectName("BreakBtn")
        self.btn_long.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_long.setMinimumHeight(28)
        brk_row.addWidget(self.btn_long)
        root.addLayout(brk_row)

        # 番茄计数
        self.lbl_cycle = QLabel("🍅 × 0")
        self.lbl_cycle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_cycle.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        self.lbl_cycle.setStyleSheet(
            "color: #D84315; padding: 8px 4px; background: rgba(255, 224, 178, 0.3); "
            "border-radius: 6px;"
        )
        root.addWidget(self.lbl_cycle)

        root.addStretch(1)

        # 进度条（线性）
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("PomoProgress")
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        root.addWidget(self.progress_bar)

    def _wire(self):
        self._pomodoro.tick.connect(self._on_tick)
        self._pomodoro.phase_changed.connect(self._on_phase_changed)
        self._pomodoro.state_changed.connect(self._refresh_state)
        self._pomodoro.finished.connect(self._on_phase_finished)

        self.btn_start.clicked.connect(self._on_start)
        self.btn_reset.clicked.connect(self._on_reset)
        self.btn_short.clicked.connect(lambda: self._pomodoro.start_break(False))
        self.btn_long.clicked.connect(lambda: self._pomodoro.start_break(True))
        self.btn_pop.clicked.connect(self.request_pop_out.emit)
        self.cmb_task.currentIndexChanged.connect(self._on_task_changed)

    # ========== 外部 API ==========
    def set_tasks(self, tasks: List[Task]):
        """更新可专注的任务列表（未完成）"""
        self._tasks = [t for t in tasks if t.get_status() in (PENDING, OVERDUE)]
        cur = self._pomodoro.task_id
        self.cmb_task.blockSignals(True)
        self.cmb_task.clear()
        self.cmb_task.addItem("（不绑定任务）", "")
        for t in self._tasks:
            # 拼上🍅计数
            label = f"{t.title}"
            if t.pomodoro_count > 0:
                label += f"  🍅×{t.pomodoro_count}"
            self.cmb_task.addItem(label, t.id)
        # 恢复选中
        if cur:
            for i in range(self.cmb_task.count()):
                if self.cmb_task.itemData(i) == cur:
                    self.cmb_task.setCurrentIndex(i)
                    break
        self.cmb_task.blockSignals(False)
        self._refresh_state()

    def set_pomodoro_count(self, task_id: str, count: int, total_min: int):
        """由 main_window 调用：番茄完成时更新任务的番茄数"""
        for t in self._tasks:
            if t.id == task_id:
                t.pomodoro_count = count
                t.pomodoro_total_minutes = total_min
                self.set_tasks(self._tasks)  # 刷新下拉
                self._refresh_state()
                return

    def get_state(self) -> dict:
        """返回当前状态（用于弹窗）"""
        return {
            "phase": self._pomodoro.phase,
            "remaining": self._pomodoro.remaining,
            "task_id": self._pomodoro.task_id,
            "running": self._pomodoro.is_running,
            "cycle": self._pomodoro.cycle,
        }

    def apply_state(self, state: dict):
        """弹窗关闭后恢复状态"""
        # 简化处理：只恢复 task_id，计时器已经独立
        if state.get("task_id"):
            for i in range(self.cmb_task.count()):
                if self.cmb_task.itemData(i) == state["task_id"]:
                    self.cmb_task.blockSignals(True)
                    self.cmb_task.setCurrentIndex(i)
                    self.cmb_task.blockSignals(False)
                    return

    # ========== 内部 ==========
    def _on_start(self):
        if self._pomodoro.phase == PHASE_IDLE:
            task_id = self.cmb_task.currentData() or ""
            self._pomodoro.start_focus(task_id)
        elif self._pomodoro.is_running:
            self._pomodoro.pause()
        else:
            self._pomodoro.resume()

    def _on_reset(self):
        self._pomodoro.reset()

    def _on_task_changed(self, idx: int):
        # 切换任务仅在 idle 时生效
        if self._pomodoro.phase == PHASE_IDLE:
            self._pomodoro._task_id = self.cmb_task.itemData(idx) or ""

    def _on_tick(self, sec: int):
        self.circle.set_text(self._pomodoro.mmss(), self._pomodoro.phase_label())
        self.circle.set_progress(self._pomodoro.progress())
        self.progress_bar.setValue(int(self._pomodoro.progress() * 100))

    def _on_phase_changed(self, phase: str):
        # 改色
        if phase == PHASE_FOCUS:
            color = QColor("#FF7043")
        elif phase == PHASE_SHORT:
            color = QColor("#66BB6A")
        elif phase == PHASE_LONG:
            color = QColor("#26A69A")
        else:
            color = QColor("#CFD8DC")
        is_idle = phase == PHASE_IDLE
        self.circle.set_colors(is_idle, color)
        self.circle.set_text(self._pomodoro.mmss(), self._pomodoro.phase_label())
        self._refresh_state()

    def _on_phase_finished(self, old: str, new: str):
        # 旧阶段是 FOCUS → 一个番茄完成
        if old == PHASE_FOCUS:
            self.pomodoro_finished.emit(self._pomodoro.task_id)
            # 通知用户
            QMessageBox.information(
                self, "🍅 番茄完成",
                f"已专注 25 分钟！\n接下来开始 {('长休' if self._pomodoro.cycle % Pomodoro.CYCLES_BEFORE_LONG == 0 else '短休')}。"
            )
        self._refresh_state()

    def _refresh_state(self):
        phase = self._pomodoro.phase
        running = self._pomodoro.is_running

        # 按钮
        if phase == PHASE_IDLE:
            self.btn_start.setText("▶ 开始")
            self.btn_short.setEnabled(True)
            self.btn_long.setEnabled(True)
            self.cmb_task.setEnabled(True)
        else:
            self.btn_short.setEnabled(phase != PHASE_SHORT)
            self.btn_long.setEnabled(phase != PHASE_LONG)
            self.cmb_task.setEnabled(phase != PHASE_FOCUS)  # 专注时锁定
            self.btn_start.setText("⏸ 暂停" if running else "▶ 继续")

        # 番茄计数
        self.lbl_cycle.setText(f"🍅 × {self._pomodoro.cycle}")
