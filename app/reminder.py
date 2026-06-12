"""提醒服务 - 3小时一次提醒 + 托盘闪烁"""
import sys
import winsound
from datetime import datetime, timedelta
from PySide6.QtCore import QObject, QTimer, Signal

from .models import Task, PENDING, COMPLETED, EARLY, OVERDUE


def play_chime(repeat: int = 1):
    """播放提示音（Windows 平台）"""
    if sys.platform != "win32":
        return
    try:
        for _ in range(repeat):
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except Exception:
        pass


class ReminderService(QObject):
    """
    提醒服务：
      - 任务到期时：弹窗 + 提示音 + 闪烁（一次性）
      - 到期后每 3 小时：再提醒一次（弹窗 + 提示音 + 持续闪烁）
      - 任务完成/删除：取消闪烁
    """

    reminder_popup = Signal(str, str)   # task_id, message
    reminder_tick = Signal(str, str)    # task_id, message (轻量级声音提醒)
    overdue_alert = Signal(str, str)    # task_id, message
    flash_request = Signal(str)         # task_id (空字符串 = 停止)

    CHECK_INTERVAL_MS = 60 * 1000     # 每 60 秒扫描一次
    REPEAT_HOURS = 3                  # 3 小时间隔

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tasks: list[Task] = []
        # 每个任务最近一次弹窗时间
        self._last_alert_at: dict[str, datetime] = {}
        self._flashing_tasks: set[str] = set()
        self._timer = QTimer(self)
        self._timer.setInterval(self.CHECK_INTERVAL_MS)
        self._timer.timeout.connect(self._tick)

    def update_tasks(self, tasks: list[Task]):
        self._tasks = list(tasks)
        # 清理已不存在的任务的弹窗记录
        current_ids = {t.id for t in tasks}
        for tid in list(self._last_alert_at.keys()):
            if tid not in current_ids:
                self._last_alert_at.pop(tid, None)
                self._flashing_tasks.discard(tid)
        # 立即触发一次扫描（不阻塞 UI）
        QTimer.singleShot(0, self._tick)

    def start(self):
        if not self._timer.isActive():
            self._timer.start()

    def stop(self):
        self._timer.stop()

    def _tick(self):
        """V3.0.4:多个过期任务合并成 1 个弹窗(不堆叠多个),闪烁仍全部启动"""
        now = datetime.now()
        overdue_tasks: list = []  # 本轮需要提醒的过期任务

        for t in self._tasks:
            if t.completed_at:
                # 任务已完成 → 停止闪烁
                if t.id in self._flashing_tasks:
                    self._flashing_tasks.discard(t.id)
                    if not self._flashing_tasks:
                        self.flash_request.emit("")
                continue

            due = t.get_due()
            if not due:
                continue

            if now < due:
                # 任务未到期：清除弹窗记录(如果之前有过)
                continue

            # 任务已到期
            last = self._last_alert_at.get(t.id)
            need_alert = False
            if last is None:
                # 第一次到期
                need_alert = True
            else:
                # 距离上次提醒 >= 3 小时
                if (now - last) >= timedelta(hours=self.REPEAT_HOURS):
                    need_alert = True

            if need_alert:
                self._last_alert_at[t.id] = now
                overdue_tasks.append(t)

        if not overdue_tasks:
            return

        # 全部过期任务启动闪烁(让用户看到托盘在闪)
        for t in overdue_tasks:
            if t.id not in self._flashing_tasks:
                self._flashing_tasks.add(t.id)
        # 闪烁提示用最新一个
        newest = overdue_tasks[-1]
        self.flash_request.emit(newest.id)

        # V3.0.4:多个过期 → 合并成 1 个弹窗,不再堆叠 N 个
        if len(overdue_tasks) == 1:
            t = overdue_tasks[0]
            due = t.get_due()
            msg = f"⏰ 任务已超时:{t.title}\n截止时间:{due.strftime('%m-%d %H:%M')}"
        else:
            due = newest.get_due()
            msg = (
                f"⏰ 你有 {len(overdue_tasks)} 个任务已超时\n\n"
                f"最新一个:{newest.title}\n"
                f"截止时间:{due.strftime('%m-%d %H:%M')}\n\n"
                f"💡 打开 DayPlan → 全部计划页查看所有过期任务"
            )
        self.reminder_popup.emit(newest.id, msg)
        self.overdue_alert.emit(newest.id, msg)
        play_chime(2)

    def notify_completed(self, task_id: str):
        """任务被标记为完成时，停止该任务的闪烁 + 清除提醒记录"""
        self._last_alert_at.pop(task_id, None)
        self._flashing_tasks.discard(task_id)
        if not self._flashing_tasks:
            self.flash_request.emit("")

    def notify_deleted(self, task_id: str):
        """任务被删除时，清理状态"""
        self.notify_completed(task_id)
