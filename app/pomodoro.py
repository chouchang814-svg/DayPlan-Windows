"""
V2.3.0 番茄钟（Pomodoro）逻辑
- 25min 专注 + 5min 短休 + 15min 长休（每 4 个番茄）
- 状态机：IDLE → FOCUS → SHORT_BREAK → FOCUS ... → LONG_BREAK → FOCUS
- 绑定 task：pomodoro_count + pomodoro_total_minutes
- 倒计时基于 QTimer，1 秒一次
"""
from enum import Enum
from typing import Optional, Callable
from PySide6.QtCore import QObject, QTimer, Signal


PHASE_FOCUS = "focus"
PHASE_SHORT = "short_break"
PHASE_LONG = "long_break"
PHASE_IDLE = "idle"


class Pomodoro(QObject):
    """番茄钟 - 状态机 + 倒计时"""

    # 信号
    tick = Signal(int)              # 剩余秒数（每秒）
    phase_changed = Signal(str)     # 阶段变化
    finished = Signal(str, str)     # 阶段结束 (old_phase, new_phase)，new_phase 可以是 idle
    state_changed = Signal()        # 任意状态变化（暂停/继续/重置）

    FOCUS_MIN = 25
    SHORT_MIN = 5
    LONG_MIN = 15
    CYCLES_BEFORE_LONG = 4

    def __init__(self, parent=None):
        super().__init__(parent)
        self._phase: str = PHASE_IDLE
        self._remaining: int = 0           # 秒
        self._task_id: str = ""            # 当前专注的任务
        self._cycle: int = 0               # 完成的番茄数（用于长休判断）
        self._running: bool = False
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

    # ========== 外部 API ==========
    def start_focus(self, task_id: str = ""):
        """开始 25min 专注"""
        self._task_id = task_id
        self._set_phase(PHASE_FOCUS)
        self._remaining = self.FOCUS_MIN * 60
        self._running = True
        self._timer.start()
        self.state_changed.emit()
        self.tick.emit(self._remaining)

    def start_break(self, is_long: bool = False):
        """手动开始休息"""
        if is_long:
            self._set_phase(PHASE_LONG)
            self._remaining = self.LONG_MIN * 60
        else:
            self._set_phase(PHASE_SHORT)
            self._remaining = self.SHORT_MIN * 60
        self._task_id = ""
        self._running = True
        self._timer.start()
        self.state_changed.emit()
        self.tick.emit(self._remaining)

    def pause(self):
        if self._timer.isActive():
            self._timer.stop()
        self._running = False
        self.state_changed.emit()

    def resume(self):
        if self._phase != PHASE_IDLE and self._remaining > 0 and not self._running:
            self._timer.start()
            self._running = True
            self.state_changed.emit()
            self.tick.emit(self._remaining)

    def reset(self):
        """完全重置（停止 + 回到 idle）"""
        self._timer.stop()
        self._phase = PHASE_IDLE
        self._remaining = 0
        self._task_id = ""
        self._running = False
        self.state_changed.emit()
        self.tick.emit(0)
        self.phase_changed.emit(self._phase)

    def toggle(self):
        """开始/暂停切换"""
        if self._phase == PHASE_IDLE:
            self.start_focus()
        elif self._running:
            self.pause()
        else:
            self.resume()

    # ========== 查询 ==========
    @property
    def phase(self) -> str:
        return self._phase

    @property
    def task_id(self) -> str:
        return self._task_id

    @property
    def remaining(self) -> int:
        return self._remaining

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def cycle(self) -> int:
        return self._cycle

    def phase_label(self) -> str:
        if self._phase == PHASE_FOCUS:
            return "🍅 专注"
        if self._phase == PHASE_SHORT:
            return "☕ 短休"
        if self._phase == PHASE_LONG:
            return "🌿 长休"
        return "⏸ 待机"

    def phase_minutes(self) -> int:
        if self._phase == PHASE_FOCUS:
            return self.FOCUS_MIN
        if self._phase == PHASE_SHORT:
            return self.SHORT_MIN
        if self._phase == PHASE_LONG:
            return self.LONG_MIN
        return 0

    def total_seconds_for_phase(self) -> int:
        return self.phase_minutes() * 60

    def progress(self) -> float:
        """0.0 ~ 1.0 当前阶段进度"""
        total = self.total_seconds_for_phase()
        if total <= 0:
            return 0.0
        return 1.0 - self._remaining / total

    def mmss(self) -> str:
        """格式化 mm:ss"""
        m = self._remaining // 60
        s = self._remaining % 60
        return f"{m:02d}:{s:02d}"

    # ========== 内部 ==========
    def _set_phase(self, p: str):
        if self._phase != p:
            old = self._phase
            self._phase = p
            self.phase_changed.emit(p)
            self.finished.emit(old, p)

    def _on_tick(self):
        if self._remaining > 0:
            self._remaining -= 1
            self.tick.emit(self._remaining)
        if self._remaining <= 0:
            self._on_phase_done()

    def _on_phase_done(self):
        """一个阶段结束 → 自动进入下一阶段"""
        self._timer.stop()
        old = self._phase
        if old == PHASE_FOCUS:
            # 完成一个番茄
            self._cycle += 1
            self.finished.emit(old, "task_done")
            # 决定是长休还是短休
            if self._cycle % self.CYCLES_BEFORE_LONG == 0:
                self._set_phase(PHASE_LONG)
                self._remaining = self.LONG_MIN * 60
            else:
                self._set_phase(PHASE_SHORT)
                self._remaining = self.SHORT_MIN * 60
            self._task_id = ""
            self._running = True
            self._timer.start()
            self.state_changed.emit()
            self.tick.emit(self._remaining)
        else:
            # 休息结束 → 回到 idle（用户手动开始下一个番茄）
            self._set_phase(PHASE_IDLE)
            self._remaining = 0
            self._running = False
            self.state_changed.emit()
            self.tick.emit(0)
