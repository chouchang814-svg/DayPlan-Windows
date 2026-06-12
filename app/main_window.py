"""DayPlan 主窗口 - 5 视图 + 连续完成计数"""
import os
import sys
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple

from PySide6.QtCore import Qt, Signal, QTimer, QObject
from PySide6.QtGui import QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QMessageBox, QLabel, QFrame, QSizePolicy, QProgressBar, QApplication
)

from . import APP_NAME, APP_VERSION, load_shortcuts, save_shortcuts, reset_shortcuts
from . import (
    load_floating_position, save_floating_position,
    load_floating_opacity, save_floating_opacity, reset_floating,
)
from .shortcuts_config import (
    SHORTCUTS_CONFIG, get_default_dict, get_action_label, get_action_category,
    check_conflicts as check_shortcut_conflicts,
)
from .models import Task, COMPLETED, EARLY, OVERDUE, PENDING
from .storage import load_tasks, save_tasks
from .styles import main_qss, theme_for
from .repeat_generator import (
    generate_instances, propagate_template_change, delete_template_and_instances
)
from . import backup, sync as webdav_sync
from .views.day_view import DayView
from .views.week_view import WeekView
from .views.month_view import MonthView
from .views.done_view import DoneView
from .views.all_view import AllView
from .views.calendar_view import CalendarView
from .views.stats_view import StatsView
from .views.templates_view import TemplatesView  # V3.2.3
from .widgets.nav_sidebar import NavSidebar
from .widgets.task_editor import TaskEditor
from .widgets.floating_widget import FloatingWidget  # V2.9
from .widgets.settings_dialog import SettingsDialog
from .widgets.pomodoro_panel import PomodoroPanel
from .widgets.template_dialog import TemplateDialog
from .widgets.lock_overlay import LockOverlay  # V3.1 锁屏遮罩
from .templates import apply_template as apply_tpl, get_template as get_tpl
from .pomodoro import PHASE_FOCUS
from .reminder import ReminderService
from .tray import TrayIcon
from .quick_add import QuickAddDialog, _GlobalHotkey  # V3.2.1
from . import responsive


def calc_streak(tasks: List[Task]) -> Tuple[int, int]:
    """
    计算 (连续打卡天数, 累计计划内完成项数)
    中断规则：有过期未完成的任务 → 两项都清零，重新开始记
    """
    done_dates = set()
    plan_done_count = 0
    for t in tasks:
        if t.completed_at:
            try:
                d = datetime.fromisoformat(t.completed_at).date()
                done_dates.add(d)
                plan_done_count += 1
            except Exception:
                pass

    # 中断检测：有过期未完成的任务
    has_overdue = any(t.get_status() == OVERDUE for t in tasks)
    if has_overdue:
        # 两项都清零
        return (0, 0)

    # 连续打卡天数：从今天往回，今天必须完成
    today = date.today()
    streak = 0
    cur = today
    while cur in done_dates:
        streak += 1
        cur = cur - timedelta(days=1)
    return (streak, plan_done_count)


def _dedupe_repeat_for_month_view(tasks: List[Task]) -> List[Task]:
    """
    V2.6 月视图去重:
    - 对每个重复模板(parent_id 不为空),只保留"最早出现的那一条"
    - 普通任务不受影响
    - 重复模板本身也保留(它是源头)
    目的:每天 8 点喝水这种"每天都一样"的重复任务,在月计划里只显示一次
    """
    seen_parents: set = set()
    deduped: List[Task] = []
    # 模板先(没 parent_id 的)
    for t in tasks:
        if t.is_repeat_template() and t.repeat_rule:
            # 同一模板的多个 template(理论上只有一个)都保留
            deduped.append(t)
            seen_parents.add(t.id)
    # 实例按 parent_id 去重
    for t in tasks:
        if t.is_repeat_instance() and t.parent_id:
            if t.parent_id in seen_parents:
                continue
            seen_parents.add(t.parent_id)
            deduped.append(t)
    # 普通任务
    for t in tasks:
        if not t.repeat_rule and not t.parent_id:
            deduped.append(t)
    return deduped


class StreakBox(QFrame):
    """左下角连续打卡计数框 - V2.6 加未完成项计数 + 可点击跳全部项"""

    # V2.6:点击"未完成项"时发出,让 main_window 切到"全部项"视图
    jump_to_all = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("StreakBox")
        self.setMinimumHeight(180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        # 标题
        title = QLabel("🔥 连续打卡")
        title.setStyleSheet(
            "color: #BF360C; font-size: 14px; font-weight: 800; "
            "background: transparent; letter-spacing: 1px;"
        )
        layout.addWidget(title)

        # 第一行：连续打卡 X 天
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        row1.setContentsMargins(0, 0, 0, 0)
        icon1 = QLabel("📅")
        icon1.setStyleSheet("font-size: 16px; background: transparent;")
        row1.addWidget(icon1)
        self.streak_label = QLabel("连续打卡 0 天")
        self.streak_label.setStyleSheet(
            "color: #E64A19; font-size: 13px; font-weight: 700; "
            "background: transparent;"
        )
        row1.addWidget(self.streak_label, 1)
        layout.addLayout(row1)

        # 第二行：累计计划内完成 X 项
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        row2.setContentsMargins(0, 0, 0, 0)
        icon2 = QLabel("📦")
        icon2.setStyleSheet("font-size: 16px; background: transparent;")
        row2.addWidget(icon2)
        self.count_label = QLabel("累计计划内完成 0 项")
        self.count_label.setStyleSheet(
            "color: #1565C0; font-size: 13px; font-weight: 700; "
            "background: transparent;"
        )
        row2.addWidget(self.count_label, 1)
        layout.addLayout(row2)

        # V2.6 第三行:⚠️ 未完成 N 项(可点击)
        row3 = QHBoxLayout()
        row3.setSpacing(6)
        row3.setContentsMargins(0, 0, 0, 0)
        icon3 = QLabel("⚠️")
        icon3.setStyleSheet("font-size: 16px; background: transparent;")
        row3.addWidget(icon3)
        self.pending_label = QLabel("未完成 0 项")
        self.pending_label.setObjectName("PendingLink")
        self.pending_label.setStyleSheet(
            "color: #B71C1C; font-size: 13px; font-weight: 700; "
            "background: rgba(255,255,255,150); padding: 2px 6px; "
            "border-radius: 4px;"
        )
        self.pending_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pending_label.setToolTip("点击查看所有未完成项(包括已过期)")
        # 鼠标点击 → 发 signal
        self.pending_label.mousePressEvent = self._on_pending_click
        self.pending_label.enterEvent = self._on_pending_hover_in
        self.pending_label.leaveEvent = self._on_pending_hover_out
        row3.addWidget(self.pending_label, 1)
        layout.addLayout(row3)

        # 进度条（连续天数，0~7）
        self.progress = QProgressBar()
        self.progress.setObjectName("StreakProgress")
        self.progress.setMaximum(7)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet("""
            QProgressBar#StreakProgress {
                background: rgba(255, 183, 77, 0.3);
                border: none;
                border-radius: 3px;
            }
            QProgressBar#StreakProgress::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FFB74D, stop:1 #FF7043);
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress)

        # 鼓励语
        self.label_praise = QLabel("💪 从今天开始！")
        self.label_praise.setObjectName("StreakPraise")
        self.label_praise.setWordWrap(True)
        self.label_praise.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_praise.setStyleSheet(
            "color: #5D4037; font-size: 11px; font-weight: 600; "
            "background: rgba(255, 255, 255, 180); padding: 5px 8px; "
            "border-radius: 6px;"
        )
        layout.addWidget(self.label_praise)

        self.setStyleSheet("""
            QFrame#StreakBox {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #FFF8E1, stop:1 #FFE0B2);
                border: 2px solid #FFB74D;
                border-radius: 14px;
            }
        """)

    def _on_pending_click(self, ev):
        if ev.button() == Qt.MouseButton.LeftButton:
            self.jump_to_all.emit()

    def _on_pending_hover_in(self, ev):
        self.pending_label.setStyleSheet(
            "color: #B71C1C; font-size: 13px; font-weight: 700; "
            "background: rgba(255, 200, 200, 220); padding: 2px 6px; "
            "border-radius: 4px; text-decoration: underline;"
        )

    def _on_pending_hover_out(self, ev):
        self.pending_label.setStyleSheet(
            "color: #B71C1C; font-size: 13px; font-weight: 700; "
            "background: rgba(255,255,255,150); padding: 2px 6px; "
            "border-radius: 4px;"
        )

    def refresh(self, tasks: List[Task]):
        streak, plan_done = calc_streak(tasks)
        # V2.6:未完成 = 所有非 COMPLETED/EARLY(含过期)
        pending_count = sum(1 for t in tasks
                            if t.get_status() not in (COMPLETED, EARLY))
        self.streak_label.setText(f"连续打卡 {streak} 天")
        self.count_label.setText(f"累计计划内完成 {plan_done} 项")
        # V2.6:有未完成时显示数字 + 红色高亮,无未完成时显示绿色"全清"
        if pending_count == 0:
            self.pending_label.setText("✅ 全部完成 0 项")
            self.pending_label.setStyleSheet(
                "color: #1B5E20; font-size: 13px; font-weight: 700; "
                "background: rgba(200, 230, 201, 200); padding: 2px 6px; "
                "border-radius: 4px;"
            )
        else:
            self.pending_label.setText(f"⚠️ 未完成 {pending_count} 项")
            self.pending_label.setStyleSheet(
                "color: #B71C1C; font-size: 13px; font-weight: 700; "
                "background: rgba(255,255,255,150); padding: 2px 6px; "
                "border-radius: 4px;"
            )
        self.progress.setValue(min(streak, 7))
        if streak >= 7 and plan_done > 0:
            self.label_praise.setText(f"🌟 已坚持 {streak} 天，你真棒！")
        elif streak >= 3 and plan_done > 0:
            self.label_praise.setText(f"💪 连续 {streak} 天，再接再厉！")
        elif streak >= 1 and plan_done > 0:
            self.label_praise.setText("✨ 今天已完成一个任务，继续！")
        elif plan_done == 0:
            self.label_praise.setText("💪 从今天开始！")


# ============ V3.1 用户活动监听器 ============
class _ActivityFilter(QObject):
    """V3.1 全局活动监听:用户键盘/鼠标活动 → 触发 callback 重启锁屏 timer"""
    def __init__(self, on_activity, parent=None):
        super().__init__(parent)
        self._on_activity = on_activity
    def eventFilter(self, obj, ev):
        from PySide6.QtCore import QEvent
        if ev.type() in (
            QEvent.Type.KeyPress,
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseMove,
            QEvent.Type.Wheel,
        ):
            try:
                self._on_activity()
            except Exception:
                pass
        return False  # 不拦截


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(
            f"{APP_NAME} {APP_VERSION} - 虽然计划赶不上变化，但是没有计划就没有目标，做个懂规划的人，事事必定胸有成竹"
        )
        # V3.0.1 少爷要求:默认窗口 1333x921,作为最小尺寸不可缩
        self.setMinimumSize(1333, 921)
        self.resize(1333, 921)

        # V2.5 初始化缩放因子
        responsive.update_scale(self.width())

        self._tasks: List[Task] = load_tasks()
        # V2.0 启动时先同步一次重复实例
        self._sync_repeat_tasks()
        # V2.2.0 启动时自动备份
        backup.auto_backup()

        # V3.1 启动密码验证已移到 main.py(在 MainWindow 构造之前)
        # 这里只构造 lock_overlay 用于自动锁屏

        # V3.0.6 首启检测:如果 tasks.json 全是 seed_* 任务 → 自动切到 stats 让用户看到 9 饼图
        from .storage import load_tasks as _load_tasks_for_firstrun
        _first_run = False
        _initial_tasks = _load_tasks_for_firstrun()
        if _initial_tasks and all(t.id.startswith("seed_") for t in _initial_tasks):
            _first_run = True

        self._current_view = "day"
        self._explicit_quit = False

        self._build_ui()
        self._build_tray()
        self._build_reminder()
        self._build_quick_add()  # V3.2.1 全局快捷键
        self._wire()

        # V2.8 从 user_prefs 读主题(要在 _apply_theme 之前)
        from . import load_user_prefs, set_theme_mode, on_theme_change
        prefs = load_user_prefs()
        if prefs.get("theme_mode") in ("light", "dark"):
            set_theme_mode(prefs["theme_mode"])
        # 注册主题切换监听
        on_theme_change(self._on_theme_mode_changed)

        self._apply_theme()
        # V3.0.6 首启切到 stats 让用户看到 9 饼图
        # V3.1.3:_switch_view 不再调 _apply_theme(580ms 浪费),所以必须先 apply
        self._switch_view("stats" if _first_run else "day")
        self._refresh_all_views()
        self._refresh_streak()
        # V3.0.6 首启提示(2.5 秒后自动消失)
        if _first_run:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(2500, self._show_firstrun_toast)
        # V3.1 锁屏遮罩(在浮窗之前构造,确保覆盖在所有 widget 之上)
        self._build_lock_overlay()
        # V2.9 浮窗
        self._build_floating()
        from . import load_user_prefs
        prefs = load_user_prefs()
        if prefs.get("auto_open_floating", True):
            self.floating_widget.show()

    def _sync_repeat_tasks(self):
        """根据现有模板生成未来 60 天的重复实例，并保存"""
        new_instances = generate_instances(self._tasks, look_ahead_days=60)
        if new_instances:
            self._tasks.extend(new_instances)
            save_tasks(self._tasks)

    # ========== UI 构建 ==========
    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 左侧：导航 + streak box（用 QVBoxLayout 装）
        left_panel = QWidget()
        left_panel.setObjectName("LeftPanel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.nav = NavSidebar()
        left_layout.addWidget(self.nav, 1)

        # 左下角：连续完成计数
        self.streak_box = StreakBox()
        # V2.6:点击"未完成 N 项" → 切到全部项视图
        self.streak_box.jump_to_all.connect(lambda: self._switch_view("all"))
        # StreakBox 加 3D 阴影
        from PySide6.QtWidgets import QGraphicsDropShadowEffect
        from PySide6.QtGui import QColor
        streak_shadow = QGraphicsDropShadowEffect(self.streak_box)
        streak_shadow.setBlurRadius(18)
        streak_shadow.setOffset(0, 4)
        streak_shadow.setColor(QColor(0, 0, 0, 40))
        self.streak_box.setGraphicsEffect(streak_shadow)
        streak_container = QWidget()
        sc_layout = QVBoxLayout(streak_container)
        sc_layout.setContentsMargins(10, 4, 10, 14)
        sc_layout.setSpacing(0)
        sc_layout.addWidget(self.streak_box)
        left_layout.addWidget(streak_container, 0)

        root.addWidget(left_panel)

        # 右侧：8 视图堆叠
        self.stack = QStackedWidget()
        self.day_view = DayView()
        self.week_view = WeekView()
        self.month_view = MonthView()
        self.calendar_view = CalendarView()  # V2.0
        self.all_view = AllView()
        self.done_view = DoneView()
        self.stats_view = StatsView()  # V2.3
        self.templates_view = TemplatesView()  # V3.2.3
        for v in (self.day_view, self.week_view, self.month_view,
                  self.calendar_view, self.all_view, self.done_view, self.stats_view,
                  self.templates_view):
            self.stack.addWidget(v)
        root.addWidget(self.stack, 1)

        # 番茄钟面板（右侧固定列，叠在 stack 右边）
        self.pomodoro_panel = PomodoroPanel(self)
        from PySide6.QtWidgets import QGraphicsDropShadowEffect
        pomo_shadow = QGraphicsDropShadowEffect(self.pomodoro_panel)
        pomo_shadow.setBlurRadius(20)
        pomo_shadow.setOffset(-2, 0)
        pomo_shadow.setColor(QColor(0, 0, 0, 50))
        self.pomodoro_panel.setGraphicsEffect(pomo_shadow)
        root.addWidget(self.pomodoro_panel, 0)

    def _build_tray(self):
        self.tray = TrayIcon(
            on_show=self._show_from_tray,
            on_quit=self._quit_app,
            on_quick_add=self._on_quick_add_from_tray,  # V3.2.1
            on_export_report=self._on_export_report,    # V3.2.2
            parent=self,
        )
        self.tray.show()
        self.tray.activated.connect(self._on_tray_activated)

    def _build_reminder(self):
        self.reminder = ReminderService(self)
        self.reminder.reminder_popup.connect(self._on_reminder_popup)
        self.reminder.reminder_tick.connect(self._on_reminder_tick)
        self.reminder.overdue_alert.connect(self._on_reminder_popup)
        self.reminder.flash_request.connect(self._on_flash_request)
        self.reminder.update_tasks(self._tasks)
        self.reminder.start()
        # 每分钟刷新 streak box（因为有任务过期会导致 streak 重置）
        self._streak_timer = QTimer(self)
        self._streak_timer.setInterval(60000)
        self._streak_timer.timeout.connect(self._refresh_streak)
        self._streak_timer.start()

    def _build_quick_add(self):
        """V3.2.1 全局快捷键快速添加:启动 pynput 监听 Ctrl+Shift+A"""
        self._quick_add_dialog = None  # 当前打开的弹窗(单例)
        self._quick_add_hotkey = _GlobalHotkey("<ctrl>+<shift>+a", parent=self)
        ok = self._quick_add_hotkey.start()
        if ok:
            self._quick_add_hotkey.triggered.connect(self._on_quick_add_hotkey)
        # 启动失败也不影响主流程(只是没有全局快捷键,用户仍能用托盘菜单)

    def _wire(self):
        self.nav.view_changed.connect(self._switch_view)
        # V2.2.0 底部操作信号
        self.nav.backup_requested.connect(self._on_backup)
        self.nav.sync_requested.connect(self._on_sync)
        self.nav.settings_requested.connect(self._on_settings)
        # V2.4 模板库信号
        self.nav.templates_requested.connect(self._on_templates)
        # V2.9 浮窗
        self.nav.floating_requested.connect(self._on_floating_toggle)
        # V3.2.3 用户模板视图 - 应用模板后入列
        self.templates_view.tasks_applied.connect(self._on_templates_applied)
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.add_requested.connect(self._on_add)
            v.edit_requested.connect(self._on_edit)
            v.completed.connect(self._on_complete)
            v.deleted.connect(self._on_delete)
            v.reschedule.connect(self._on_reschedule)
            v.duplicate.connect(self._on_duplicate)  # V2.15
            v.move_up.connect(self._on_move_up)       # V2.16
            v.move_down.connect(self._on_move_down)   # V2.16
            # V3.0 批量操作信号
            v.batch_complete.connect(self._on_batch_complete)
            v.batch_delete.connect(self._on_batch_delete)
            v.batch_add_tag.connect(self._on_batch_add_tag)
            v.batch_set_priority.connect(self._on_batch_set_priority)
            v.batch_duplicate.connect(self._on_batch_duplicate)
        # 快捷键(V2.11 从配置读,支持用户自定义)
        self._shortcuts = {}  # action_id -> QShortcut
        self._install_shortcuts()
        # V3.0 固定快捷键(Esc 退出多选, Delete 批量删除) — 不进用户配置
        self._install_v30_shortcuts()
        # V2.3 番茄钟
        self.pomodoro_panel.pomodoro_finished.connect(self._on_pomodoro_finished)
        self.pomodoro_panel.set_tasks(self._tasks)

    # ========== 主题 ==========
    def _apply_theme(self):
        from . import theme_mode
        mode = theme_mode()
        theme = theme_for(self._current_view, mode)
        self.setStyleSheet(main_qss(theme, mode))
        # V2.8 通知所有视图重画(适配 mode)
        for v in [self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view, self.calendar_view,
                  self.stats_view]:
            try:
                # 触发 set_tasks 重新 setStyleSheet
                v._rebuild() if hasattr(v, "_rebuild") else None
                # 视图的 _rebuild 只重画卡片,QSS 需要 apply_theme
                if hasattr(v, "_apply_theme"):
                    v._apply_theme()
            except Exception:
                pass

    def _on_theme_mode_changed(self, mode: str):
        """V2.8 主题切换回调"""
        self._apply_theme()
        # 重画所有视图
        self._refresh_all_views()

    # ========== 视图切换 ==========
    def _switch_view(self, key: str):
        # V3.0 切视图时强制退出多选模式(避免不同视图间选中状态混乱)
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            try:
                v.exit_multi_mode()
            except Exception:
                pass
        self._current_view = key
        self.nav.set_view(key)
        # V3.1.3 优化:切视图不调 _apply_theme
        # _apply_theme 会重建所有 view 的 card(60+ task card)+ 重新 setStyleSheet
        # 单次 580ms!但切视图根本不需要重画:theme 没变、cards 也没变
        # _apply_theme 只在首启(line 350)和用户切 dark/light(_on_theme_mode_changed)时调
        idx = {"day": 0, "week": 1, "month": 2, "calendar": 3, "all": 4, "done": 5, "stats": 6, "templates": 7}[key]
        self.stack.setCurrentIndex(idx)
        # 番茄钟面板在统计视图时隐藏
        self.pomodoro_panel.setVisible(key != "stats")
        # V3.2.3 切到模板视图时刷新一下(可能有 import 操作)
        if key == "templates":
            try:
                self.templates_view.refresh()
            except Exception:
                pass
        # 切视图 ≠ 数据变化,没必要重建所有 task card(原来要等好几秒)
        # 数据真变了(增删改)时,其它地方单独调 _refresh_all_views / _refresh_target_view

    def _refresh_all_views(self):
        """V2.6 改动:
        - 日/周/月视图:排除已完成 + 提前完成 + 已过期(过期放'完成情况')
        - 月视图:对重复任务的派生实例去重(每个 parent_id 当月只显示一次)
        - '全部项':含过期(用户看未做完的)
        - '完成情况':含已完成 + 提前完成 + 已过期
        """
        # V2.6:日/周/月视图排除 OVERDUE(过期移去"完成情况")
        excluded = (COMPLETED, EARLY, OVERDUE)
        # 月视图用去重版
        month_raw = [t for t in self._tasks
                     if t.is_this_month() and t.get_status() not in excluded]
        month_tasks = _dedupe_repeat_for_month_view(month_raw)
        # 日/周/全部项:不去重,正常显示
        day_tasks = [t for t in self._tasks
                     if t.is_today() and t.get_status() not in excluded]
        week_tasks = [t for t in self._tasks
                      if t.is_this_week() and t.get_status() not in excluded]
        # V2.6:完成情况 = 已完成 + 提前完成 + 已过期(三种)
        done_tasks = [t for t in self._tasks
                      if t.get_status() in (COMPLETED, EARLY, OVERDUE)]
        # 全部项 = 所有非完成
        all_pending = [t for t in self._tasks
                       if t.get_status() not in (COMPLETED, EARLY)]
        self.day_view.set_tasks(day_tasks)
        self.week_view.set_tasks(week_tasks)
        self.month_view.set_tasks(month_tasks)
        self.done_view.set_tasks(done_tasks)
        self.all_view.set_tasks(all_pending)
        # V2.0 日历视图:显示所有任务(按 due_at 排)
        self.calendar_view.set_tasks(self._tasks)
        self.calendar_view.set_view_theme(self._current_view)
        # V2.3 统计视图
        self.stats_view.set_tasks(self._tasks)
        # V2.3 番茄钟面板
        self.pomodoro_panel.set_tasks(self._tasks)
        self.reminder.update_tasks(self._tasks)

    def _refresh_streak(self):
        self.streak_box.refresh(self._tasks)
        # V2.9 浮窗数据同步
        if hasattr(self, "floating_widget"):
            self._refresh_floating()

    # ========== 任务操作 ==========
    def _on_add(self):
        dlg = TaskEditor(parent=self)
        # V2.0 日历视图：预填选中日期
        if self._current_view == "calendar":
            from datetime import datetime, timedelta
            sel = self.calendar_view.get_selected_date()
            dlg.dt_due.setDateTime(
                datetime.combine(sel, datetime.min.time()) + timedelta(hours=9)
            )
        if dlg.exec() == dlg.DialogCode.Accepted:
            task = dlg.get_task()
            self._tasks.append(task)
            # V2.0：如果是重复模板，立刻生成未来 60 天的实例
            self._sync_repeat_tasks()
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()

    def _on_edit(self, task_id: str):
        t = self._find(task_id)
        if not t:
            return
        dlg = TaskEditor(t, parent=self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            new_t = dlg.get_task()
            new_t.id = t.id
            new_t.created_at = t.created_at
            idx = self._tasks.index(t)
            self._tasks[idx] = new_t
            # V2.0：模板改了 → 清理该模板派生的未完成实例，重新生成
            if not t.is_repeat_instance() and t.is_repeat_template():
                self._tasks = propagate_template_change(self._tasks, t.id)
            self._sync_repeat_tasks()
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()

    def _on_reschedule(self, task_id: str):
        """超期任务：打开编辑器让用户重设时间"""
        t = self._find(task_id)
        if not t:
            return
        dlg = TaskEditor(t, parent=self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            new_t = dlg.get_task()
            new_t.id = t.id
            new_t.created_at = t.created_at
            idx = self._tasks.index(t)
            self._tasks[idx] = new_t
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()
            QMessageBox.information(
                self, "已重设",
                f"任务 “{new_t.title}” 的完成时间已更新到 {new_t.get_due().strftime('%m-%d %H:%M')}",
            )

    def _on_duplicate(self, task_id: str):
        """V2.15 复制任务:新建一个副本(新 id, title 加 " (副本)"),加到 _tasks 末尾"""
        src = self._find(task_id)
        if src is None:
            return
        from .models import Task
        new = Task(
            title=src.title + " (副本)" if not src.title.endswith("(副本)") else src.title,
            description=src.description,
            category=src.category,
            due_at=src.due_at,
            reminder_minutes=src.reminder_minutes,
            priority=src.priority,
            tags=list(src.tags) if src.tags else [],
        )
        self._tasks.append(new)
        self._persist()
        self._refresh_all_views()
        self._refresh_streak()
        # 简短提示(不阻塞)
        from PySide6.QtWidgets import QToolTip
        QToolTip.showText(
            self.mapToGlobal(self.rect().center()),
            f"📋 已复制: {new.title}",
            self, self.rect(), 2000,
        )

    def _on_move_up(self, task_id: str):
        """V2.16 上移一格(在 all_view 的当前排序里)"""
        self._reorder_task(task_id, -1)

    def _on_move_down(self, task_id: str):
        """V2.16 下移一格"""
        self._reorder_task(task_id, +1)

    # ========== V3.0 批量操作 ==========
    def _current_active_view(self):
        """V3.0 拿当前正在显示的任务列表视图(用于退出多选等)"""
        try:
            stack_idx = self.stack.currentIndex()
            views = [self.day_view, self.week_view, self.month_view,
                     self.calendar_view, self.all_view, self.done_view]
            if 0 <= stack_idx < len(views):
                return views[stack_idx]
        except Exception:
            pass
        return None

    def _on_batch_complete(self, task_ids: list):
        """V3.0 批量标记完成(对所有视图的同 id 任务都生效)"""
        from datetime import datetime as _dt
        now_iso = _dt.now().isoformat(timespec="seconds")
        n = 0
        for tid in task_ids:
            t = self._find(tid)
            if t and not t.completed_at:
                t.completed_at = now_iso
                t.notified = True
                n += 1
        if n:
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()
            self._show_toast(f"✔ 已批量完成 {n} 个任务")
        # 退出多选
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.exit_multi_mode()

    def _on_batch_delete(self, task_ids: list):
        """V3.0 批量删除(已经在 base_view 弹过确认,这里直接删)"""
        n_before = len(self._tasks)
        self._tasks = [t for t in self._tasks if t.id not in set(task_ids)]
        n_after = len(self._tasks)
        deleted = n_before - n_after
        if deleted:
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()
            self._show_toast(f"🗑 已删除 {deleted} 个任务")
        # 退出多选
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.exit_multi_mode()

    def _on_batch_add_tag(self, task_ids: list, tag_text: str):
        """V3.0 批量加标签(支持多个,空格/逗号/井号分隔,自动加 #)"""
        from .models import Task as _T
        new_tags = _T().parse_tags_input(tag_text)
        if not new_tags:
            return
        n = 0
        for tid in task_ids:
            t = self._find(tid)
            if t is None:
                continue
            existing = set(t.tags or [])
            added = False
            for tg in new_tags:
                if tg not in existing:
                    t.tags.append(tg)
                    existing.add(tg)
                    added = True
            if added:
                n += 1
        if n:
            self._persist()
            self._refresh_all_views()
            self._show_toast(f"🏷 已为 {n} 个任务添加标签")
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.exit_multi_mode()

    def _on_batch_set_priority(self, task_ids: list, priority: int):
        """V3.0 批量改优先级(0=无 / 1=低 / 2=中 / 3=高)"""
        n = 0
        for tid in task_ids:
            t = self._find(tid)
            if t is None:
                continue
            if t.priority != priority:
                t.priority = int(priority)
                n += 1
        if n:
            self._persist()
            self._refresh_all_views()
            prio_name = {0: "无", 1: "低", 2: "中", 3: "高"}.get(int(priority), "")
            self._show_toast(f"🎯 已将 {n} 个任务优先级改为「{prio_name}」")
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.exit_multi_mode()

    def _on_batch_duplicate(self, task_ids: list):
        """V3.0 批量复制任务"""
        from .models import Task as _T
        new_tasks = []
        for tid in task_ids:
            src = self._find(tid)
            if src is None:
                continue
            new = _T(
                title=src.title + " (副本)" if not src.title.endswith("(副本)") else src.title,
                description=src.description,
                category=src.category,
                due_at=src.due_at,
                reminder_minutes=src.reminder_minutes,
                priority=src.priority,
                tags=list(src.tags) if src.tags else [],
            )
            new_tasks.append(new)
        if new_tasks:
            self._tasks.extend(new_tasks)
            self._persist()
            self._refresh_all_views()
            self._show_toast(f"📋 已复制 {len(new_tasks)} 个任务")
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            v.exit_multi_mode()

    def _on_exit_multi(self):
        """V3.0 退出多选模式(快捷键 Esc)"""
        for v in (self.day_view, self.week_view, self.month_view,
                  self.all_view, self.done_view):
            try:
                v.exit_multi_mode()
            except Exception:
                pass

    def _on_delete_pressed(self):
        """V3.0 Delete 键 — 多选模式下批量删除(沿用 _on_batch_delete 的弹确认逻辑)"""
        v = self._current_active_view()
        if v is None or not v.is_multi_mode():
            return
        ids = v.selected_ids()
        if not ids:
            return
        # 直接调 base_view 的删除处理器(会弹确认)
        v._on_batch_delete()

    def _show_toast(self, msg: str):
        """V3.0 简短提示(复用 V2.15 QToolTip)"""
        try:
            from PySide6.QtWidgets import QToolTip
            QToolTip.showText(
                self.mapToGlobal(self.rect().center()),
                msg,
                self, self.rect(), 1800,
            )
        except Exception:
            pass

    def _show_firstrun_toast(self):
        """V3.0.6 首启 toast: 提示用户当前在数据统计页,展示 9 饼图"""
        self._show_toast(
            "🎉 欢迎使用 DayPlan!\n"
            "当前页面就是 📊 数据统计 · 9 维科技感扇形图\n"
            "已为你准备好 12 个示例任务,试试切换左边的视图看饼图变化"
        )

    def _install_v30_shortcuts(self):
        """V3.0 固定快捷键(Esc 退出多选, Delete 批量删除) — 不进用户配置"""
        try:
            # Esc 退出多选
            sc_esc = QShortcut(QKeySequence("Esc"), self, activated=self._on_exit_multi)
            sc_esc.setContext(Qt.ShortcutContext.ApplicationShortcut)
            # Delete 批量删除
            sc_del = QShortcut(QKeySequence("Delete"), self, activated=self._on_delete_pressed)
            sc_del.setContext(Qt.ShortcutContext.ApplicationShortcut)
        except Exception:
            pass

    def _reorder_task(self, task_id: str, delta: int):
        """V2.16 通用重排:在 all_view._tasks 里移动 task_id,持久化 manual_order"""
        tasks = self.all_view._tasks
        idx = next((i for i, t in enumerate(tasks) if t.id == task_id), -1)
        if idx < 0:
            return
        new_idx = idx + delta
        if new_idx < 0 or new_idx >= len(tasks):
            return  # 边界不动
        # 交换
        tasks[idx], tasks[new_idx] = tasks[new_idx], tasks[idx]
        # 持久化
        from . import save_task_order
        save_task_order("all", [t.id for t in tasks])
        # 重建(不调 _refresh_all_views 因为它会用 cache + 默认顺序覆盖)
        self.all_view.refresh()
        self._refresh_streak()

    def _on_complete(self, task_id: str):
        t = self._find(task_id)
        if not t:
            return
        was_completed = bool(t.completed_at)
        if was_completed:
            t.completed_at = None
            t.notified = False
        else:
            t.completed_at = datetime.now().isoformat(timespec="seconds")
            self.reminder.notify_completed(task_id)
            # V2.18 任务完成提示:声音 + 标题闪
            self._play_complete_notify()
        self._persist()
        self._refresh_all_views()
        self._refresh_streak()

    def _play_complete_notify(self):
        """V2.18 任务完成提示:按 prefs 触发声音 + 标题闪"""
        from . import load_notify_pref, NOTIFY_SOUND_DEFAULT, NOTIFY_FLASH_DEFAULT, NOTIFY_SOUND_FREQ_DEFAULT
        if load_notify_pref("sound", NOTIFY_SOUND_DEFAULT):
            try:
                freq = int(load_notify_pref("sound_freq", NOTIFY_SOUND_FREQ_DEFAULT) or 1200)
                # Windows: 用 winsound.MessageBeep(freq); 其他平台: QApplication.beep()
                import sys
                if sys.platform == "win32":
                    import winsound
                    winsound.MessageBeep(freq)
                else:
                    from PySide6.QtWidgets import QApplication
                    QApplication.beep()
            except Exception:
                pass
        if load_notify_pref("flash", NOTIFY_FLASH_DEFAULT):
            self._flash_title()

    def _flash_title(self):
        """V2.18 标题闪: 绿色高亮 200ms 后还原"""
        original = self.windowTitle()
        self.setWindowTitle(f"✅ 已完成 · {original}")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(200, lambda: self.setWindowTitle(original))

    def _on_delete(self, task_id: str):
        t = self._find(task_id)
        if not t:
            return
        # V2.0：如果删的是重复模板，提示会一并删实例
        if t.is_repeat_template():
            extra = "\n（此操作将同时删除其所有重复实例）"
        else:
            extra = ""
        ans = QMessageBox.question(
            self, "确认删除", f"确定要删除任务 “{t.title}” 吗？{extra}"
        )
        if ans == QMessageBox.StandardButton.Yes:
            # V2.0：删除模板时连同实例一起删
            if t.is_repeat_template():
                self._tasks = delete_template_and_instances(self._tasks, t.id)
            else:
                self._tasks.remove(t)
            self.reminder.notify_deleted(task_id)
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()

    # ========== 提醒回调 ==========
    def _on_reminder_popup(self, task_id: str, msg: str):
        t = self._find(task_id)
        title = t.title if t else "任务"
        self.tray.showMessage(
            "DayPlan 提醒", msg, self.tray.MessageIcon.Warning, 6000,
        )
        if self.isVisible():
            QMessageBox.warning(self, "⏰ 任务提醒", msg)

    def _on_reminder_tick(self, task_id: str, msg: str):
        pass

    def _on_flash_request(self, task_id: str):
        if not task_id:
            self.tray.set_flash(False)
        else:
            t = self._find(task_id)
            hint = f"{t.title} 即将到期" if t else "有任务即将到期"
            self.tray.set_flash(True, hint)

    # ========== V2.2.0 备份/同步/设置 ==========
    def _on_backup(self):
        """备份/恢复对话框"""
        from PySide6.QtWidgets import QFileDialog
        from pathlib import Path
        from datetime import datetime
        dlg = QMessageBox(self)
        dlg.setWindowTitle("💾 备份与恢复")
        dlg.setText("选择操作：")
        btn_export = dlg.addButton("📤 导出备份", QMessageBox.ButtonRole.AcceptRole)
        btn_import = dlg.addButton("📥 导入备份", QMessageBox.ButtonRole.AcceptRole)
        btn_auto = dlg.addButton("📂 查看自动备份", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = dlg.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        dlg.exec()
        clicked = dlg.clickedButton()

        if clicked is btn_export:
            default_name = f"DayPlan_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            path, _ = QFileDialog.getSaveFileName(
                self, "导出备份", default_name, "JSON 文件 (*.json)"
            )
            if path:
                ok, msg = backup.export_to_file(self._tasks, Path(path))
                if ok:
                    QMessageBox.information(self, "导出成功", msg)
                else:
                    QMessageBox.critical(self, "导出失败", msg)

        elif clicked is btn_import:
            path, _ = QFileDialog.getOpenFileName(
                self, "选择备份文件", "", "JSON 文件 (*.json)"
            )
            if path:
                ok, msg, imported = backup.import_from_file(Path(path))
                if not ok:
                    QMessageBox.critical(self, "导入失败", msg)
                    return
                # 询问合并/替换
                choose = QMessageBox(self)
                choose.setWindowTitle("导入方式")
                choose.setText(f"成功解析 {len(imported)} 条任务。\n如何处理？")
                btn_merge = choose.addButton("🔀 合并（推荐）", QMessageBox.ButtonRole.AcceptRole)
                btn_replace = choose.addButton("⚠️ 全部替换", QMessageBox.ButtonRole.DestructiveRole)
                choose.addButton("取消", QMessageBox.ButtonRole.RejectRole)
                choose.exec()
                c = choose.clickedButton()
                if c is btn_merge:
                    self._tasks, added, updated = backup.merge_tasks(self._tasks, imported)
                    self._sync_repeat_tasks()
                    self._persist()
                    self._refresh_all_views()
                    self._refresh_streak()
                    QMessageBox.information(
                        self, "合并完成",
                        f"+{added} 新增 / ~{updated} 更新 / 共 {len(self._tasks)} 条"
                    )
                elif c is btn_replace:
                    self._tasks = imported
                    self._sync_repeat_tasks()
                    self._persist()
                    self._refresh_all_views()
                    self._refresh_streak()
                    QMessageBox.information(
                        self, "替换完成", f"已替换为 {len(self._tasks)} 条任务"
                    )

        elif clicked is btn_auto:
            backups = backup.list_backups()
            if not backups:
                QMessageBox.information(self, "自动备份", "暂无自动备份")
                return
            msg = "自动备份列表（按日期倒序）：\n\n"
            for p in backups[:10]:
                size_kb = p.stat().st_size / 1024
                msg += f"• {p.name}  ({size_kb:.1f} KB)\n"
            QMessageBox.information(self, "自动备份", msg)

    def _on_sync(self):
        """云同步（WebDAV）"""
        s = load_settings()
        url = s.get("webdav_url", "")
        user = s.get("webdav_user", "")
        pwd = s.get("webdav_pwd", "")
        if not url:
            QMessageBox.warning(
                self, "未配置", "请先在 ⚙️ 设置 中配置 WebDAV 信息。"
            )
            return
        # 询问策略
        choose = QMessageBox(self)
        choose.setWindowTitle("🔄 云同步")
        choose.setText("选择同步方式：")
        btn_merge = choose.addButton("🔀 双向合并（推荐）", QMessageBox.ButtonRole.AcceptRole)
        btn_local = choose.addButton("📤 仅推送本地", QMessageBox.ButtonRole.AcceptRole)
        btn_remote = choose.addButton("📥 仅拉取云端", QMessageBox.ButtonRole.AcceptRole)
        choose.addButton("取消", QMessageBox.ButtonRole.RejectRole)
        choose.exec()
        c = choose.clickedButton()
        if c is btn_merge:
            strategy = "merge"
        elif c is btn_local:
            strategy = "local"
        elif c is btn_remote:
            strategy = "remote"
        else:
            return

        # 进度提示
        progress = QMessageBox(self)
        progress.setWindowTitle("🔄 同步中")
        progress.setText("正在连接 WebDAV 服务器…")
        progress.setStandardButtons(QMessageBox.StandardButton.NoButton)
        progress.show()
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()

        try:
            ok, msg, merged = webdav_sync.sync_now(
                self._tasks, url, user, pwd, strategy=strategy
            )
        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "同步失败", f"异常：{e}")
            return
        progress.close()

        if ok and merged is not self._tasks:
            self._tasks = merged
            self._persist()
            self._refresh_all_views()
            self._refresh_streak()
        if ok:
            QMessageBox.information(self, "同步成功", msg)
        else:
            QMessageBox.warning(self, "同步失败", msg)

    def _on_settings(self):
        """打开设置对话框"""
        dlg = SettingsDialog(self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            # V2.8 主题切换已通过监听器自动重画
            pass

    # ========== V2.12 浮窗 ==========
    def _build_lock_overlay(self):
        """V3.1 构造锁屏遮罩 + 自动锁屏 timer"""
        # 锁屏遮罩
        self.lock_overlay = LockOverlay(self)
        self.lock_overlay.setGeometry(self.rect())
        self.lock_overlay.hide()
        # 跟随窗口 resize
        self.lock_overlay_lower = lambda: None  # placeholder

        # 自动锁屏 timer
        from . import security
        self._auto_lock_minutes = security.get_auto_lock_minutes()
        self._auto_lock_timer = QTimer(self)
        self._auto_lock_timer.setSingleShot(True)
        self._auto_lock_timer.timeout.connect(self._on_auto_lock)

        # 用户活动监听(键盘/鼠标)→ 重启 timer
        from PySide6.QtCore import QObject, QEvent
        if not hasattr(self, "_activity_filter") or self._activity_filter is None:
            self._activity_filter = _ActivityFilter(self._on_user_activity, self)
            QApplication.instance().installEventFilter(self._activity_filter)

        # 启动 timer
        if security.is_password_enabled() and self._auto_lock_minutes > 0:
            self._auto_lock_timer.start(self._auto_lock_minutes * 60 * 1000)

    def _on_user_activity(self):
        """用户有操作 → 重启锁屏 timer"""
        if not self.lock_overlay.isVisible() and self._auto_lock_minutes > 0:
            self._auto_lock_timer.start(self._auto_lock_minutes * 60 * 1000)

    def _on_auto_lock(self):
        """5 分钟无操作 → 弹锁屏"""
        from . import security
        if not security.is_password_enabled():
            return
        if self.lock_overlay.isVisible():
            return
        self.lock_overlay.show_lock()
        self.lock_overlay.setGeometry(0, 0, self.width(), self.height())

    def resizeEvent(self, ev):
        """主窗口 resize → 锁屏遮罩跟随"""
        super().resizeEvent(ev)
        if hasattr(self, "lock_overlay") and self.lock_overlay is not None:
            self.lock_overlay.setGeometry(0, 0, self.width(), self.height())

    def _build_floating(self):
        """实例化浮窗,根据 user_prefs 决定是否显示"""
        self.floating_widget = FloatingWidget()
        self.floating_widget.jump_to_task.connect(self._on_floating_jump)
        self.floating_widget.closed.connect(self._on_floating_closed)
        self.floating_widget.toggle_pomodoro.connect(self._on_floating_pomodoro)
        # V2.12 接位置/透明度信号
        self.floating_widget.position_changed.connect(self._on_floating_position_changed)
        self.floating_widget.opacity_changed.connect(self._on_floating_opacity_changed)
        # V2.12 恢复上次位置 + 透明度
        saved_pos = load_floating_position()
        if saved_pos is not None:
            self.floating_widget.restore_position(*saved_pos)
        saved_op = load_floating_opacity()
        if saved_op != 100:
            self.floating_widget.set_opacity(saved_op)
        # 初次填充数据
        self._refresh_floating()

    def _on_floating_position_changed(self, x: int, y: int) -> None:
        """V2.12 浮窗拖动结束 → 保存位置"""
        try:
            save_floating_position(x, y)
        except Exception:
            pass

    def _on_floating_opacity_changed(self, opacity: int) -> None:
        """V2.12 透明度变了 → 保存"""
        try:
            save_floating_opacity(opacity)
        except Exception:
            pass

    def _refresh_floating(self):
        """刷新浮窗的任务列表:今日最高优先级 5 个"""
        if not hasattr(self, "floating_widget"):
            return
        from app.models import OVERDUE
        from datetime import date
        today = date.today()
        # 今日未完成:截止日是今天,或已过期未完成
        candidates = [t for t in self._tasks
                     if (t.get_due() and t.get_due().date() == today
                         and t.get_status() not in ("completed", "early"))
                     or t.get_status() == OVERDUE]
        # 排序:优先级高 > 紧急 > 时间
        def key(t):
            st = t.get_status()
            urg = 2 if st == OVERDUE else 1
            return (-(t.priority or 0), -urg, t.get_due() or datetime.max)
        candidates.sort(key=key)
        self.floating_widget.set_tasks(candidates[:5])

    def _on_floating_toggle(self):
        """从 nav 点浮窗 → 显示/隐藏"""
        if self.floating_widget.isVisible():
            self.floating_widget.hide()
        else:
            self._refresh_floating()
            self.floating_widget.show()
            self.floating_widget.raise_()
            self.floating_widget.activateWindow()

    def _on_floating_jump(self, task_id: str):
        """V2.13 浮窗任务被点击 → 切到主程序 + 切到全部项 + 滚动 + 3 秒高亮"""
        self.show()
        self.raise_()
        self.activateWindow()
        if task_id == "__OPEN_MAIN__":
            return
        # 切到全部项
        self._switch_view("all")
        # V2.13 滚动 + 3 秒高亮
        self.all_view.highlight_task(task_id, duration_ms=3000)

    def _on_floating_closed(self):
        """用户关浮窗 → 写 prefs,下次不自动开"""
        from . import load_user_prefs, save_user_prefs
        prefs = load_user_prefs()
        prefs["auto_open_floating"] = False
        save_user_prefs(prefs)

    def _on_floating_pomodoro(self):
        """浮窗 🍅 按钮 → 切到日视图"""
        self.show()
        self._switch_view("day")

    # ========== V2.10 搜索 / 帮助 ==========
    def _on_search(self):
        """V2.10 Ctrl+F 打开搜索"""
        from .widgets.search_dialog import SearchDialog
        dlg = SearchDialog(self._tasks, self)
        dlg.task_selected.connect(self._on_search_selected)
        dlg.add_requested.connect(lambda: (dlg.accept(), self._on_add()))
        dlg.exec()

    def _on_search_selected(self, task_id: str):
        """搜索结果被选中 → 切到全部项 + 滚动定位"""
        self._switch_view("all")
        # 找到该任务并滚动
        for i, t in enumerate(self.all_view._tasks):
            if t.id == task_id:
                if i < self.all_view.cards_layout.count():
                    card_item = self.all_view.cards_layout.itemAt(i)
                    if card_item and card_item.widget():
                        self.all_view.scroll.ensureWidgetVisible(card_item.widget(), 50, 50)
                break

    def _on_help(self):
        """V2.10 F1 / ? 打开快捷键帮助"""
        from .widgets.help_dialog import HelpDialog
        dlg = HelpDialog(self)
        dlg.exec()
    # ========== V2.11 快捷键管理 ==========
    def _action_handler(self, action_id: str):
        """V2.11 action_id -> 对应处理函数(可被 QShortcut 调) — V2.7 baseline 只 4 个"""
        handlers = {
            "new_task":      self._on_add,
            "search":        self._on_search,
            "view_done":     lambda: self._switch_view("done"),
            "view_calendar": lambda: self._switch_view("calendar"),
        }
        return handlers.get(action_id)

    def _install_shortcuts(self):
        """V2.11 从配置读 + 创建 QShortcut(已存在则先清掉)"""
        # 先清掉旧的
        for sc in list(self._shortcuts.values()):
            try:
                sc.setParent(None)
                sc.deleteLater()
            except Exception:
                pass
        self._shortcuts.clear()

        config = load_shortcuts()  # 已合并默认值
        for action_id, key in config.items():
            if not key:
                continue
            handler = self._action_handler(action_id)
            if handler is None:
                continue
            try:
                sc = QShortcut(QKeySequence(key), self, activated=handler)
                self._shortcuts[action_id] = sc
            except Exception:
                pass

    def reinstall_shortcuts(self):
        """V2.11 用户改完配置后重新创建(由设置对话框调)"""
        self._install_shortcuts()
    def _on_templates(self):
        """打开模板选择对话框,选好后批量导入任务"""
        dlg = TemplateDialog(self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            return
        tpl = dlg.selected_template()
        if not tpl:
            return

        new_tasks = apply_tpl(tpl)
        if not new_tasks:
            QMessageBox.warning(self, "模板为空", "该模板没有可导入的任务。")
            return

        # 二次确认(显示要导入的内容,避免误点)
        preview_lines = [
            f"模板: {tpl.emoji} {tpl.name}",
            f"分类: {tpl.category}  ·  {tpl.repeat_summary()}",
            f"包含 {len(new_tasks)} 个任务,自动重复 {tpl.repeat_until_days} 天",
            "",
            "任务清单:",
        ]
        for i, it in enumerate(tpl.items, 1):
            time_str = f"{it.hour:02d}:{it.minute:02d}"
            preview_lines.append(f"  {i}. {it.title}  [{time_str}]")
        preview_lines.append("")
        preview_lines.append("确定要导入吗?")

        ans = QMessageBox.question(
            self,
            "📋 确认导入模板",
            "\n".join(preview_lines),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return

        # 真的导入
        self._tasks.extend(new_tasks)
        # 同步生成未来 60 天的重复实例
        self._sync_repeat_tasks()
        self._persist()
        self._refresh_all_views()
        self._refresh_streak()

        QMessageBox.information(
            self,
            "✅ 导入成功",
            f"已导入 {len(new_tasks)} 个任务\n"
            f"分类:{tpl.category}  ·  {tpl.repeat_summary()}\n\n"
            f"💡 切换到日/周/月视图即可看到今天的任务",
        )

    # ========== V2.3 番茄钟 ==========
    def _on_pomodoro_finished(self, task_id: str):
        """完成一个番茄 → 更新任务的番茄计数(V3.2.4:同时累加 focused_minutes)"""
        t = self._find(task_id)
        if not t:
            return
        t.pomodoro_count += 1
        t.pomodoro_total_minutes += 25
        t.focused_minutes += 25  # V3.2.4 显式累加(对外字段)
        self.pomodoro_panel.set_pomodoro_count(t.id, t.pomodoro_count, t.pomodoro_total_minutes)
        self._persist()
        # 任务卡片可能需要刷新(显示 🎯×N)
        self._refresh_all_views()

    def _find(self, task_id: str) -> Optional[Task]:
        for t in self._tasks:
            if t.id == task_id:
                return t
        return None

    def _persist(self):
        save_tasks(self._tasks)

    # ========== 托盘 ==========
    def _on_tray_activated(self, reason):
        if reason == self.tray.ActivationReason.Trigger:
            self._show_from_tray()

    def _show_from_tray(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _quit_app(self):
        self._explicit_quit = True
        self.close()
        from PySide6.QtWidgets import QApplication
        QApplication.quit()

    # ========== V3.2.1 全局快捷键快速添加 ==========
    def _on_quick_add_hotkey(self):
        """Ctrl+Shift+A 触发(从任何应用)"""
        # 锁屏时:不弹快速添加,改为聚焦主窗口(让锁屏浮起来)
        try:
            from .security import is_locked
            if is_locked():
                self._show_from_tray()
                return
        except Exception:
            pass
        # 单例:已有弹窗 → 关掉
        if self._quick_add_dialog is not None and self._quick_add_dialog.isVisible():
            self._quick_add_dialog.close()
            self._quick_add_dialog = None
            return
        # 收集现有分类
        cats = sorted({t.category for t in self._tasks if t.category})
        # 弹出
        dlg = QuickAddDialog(categories=cats, parent=None)
        dlg.submitted.connect(self.add_quick_task)
        self._quick_add_dialog = dlg
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def add_quick_task(self, title: str, priority: int = 0, category: str = "默认"):
        """公开方法:供快速添加弹窗/托盘菜单/快捷键/将来 API 共用"""
        title = (title or "").strip()
        if not title:
            return
        from .models import Task
        t = Task(
            title=title,
            priority=int(priority or 0),
            category=(category or "默认").strip() or "默认",
        )
        self._tasks.append(t)
        self._persist()
        # 通知 reminder 服务新任务(避免遗漏提醒)
        if hasattr(self, "reminder") and self.reminder is not None:
            self.reminder.update_tasks(self._tasks)
        self._refresh_all_views()
        self._refresh_streak()
        # 用托盘气泡提示(更稳)
        if hasattr(self, "tray") and self.tray is not None:
            try:
                self.tray.showMessage(
                    "DayPlan 快速添加",
                    f"已添加: {title}",
                    self.tray.MessageIcon.Information,
                    1500,
                )
            except Exception:
                pass

    def _on_quick_add_from_tray(self):
        """托盘菜单'快速添加'项"""
        self._on_quick_add_hotkey()

    # ========== V3.2.3 用户模板应用 ==========
    def _on_templates_applied(self, tasks: list):
        """V3.2.3 用户模板视图发送的"应用到今天"信号"""
        if not tasks:
            return
        self._tasks.extend(tasks)
        self._persist()
        # 通知 reminder
        if hasattr(self, "reminder") and self.reminder is not None:
            self.reminder.update_tasks(self._tasks)
        # 刷新所有视图
        self._refresh_all_views()
        self._refresh_streak()
        # 托盘提示
        if hasattr(self, "tray") and self.tray is not None:
            try:
                self.tray.showMessage(
                    "DayPlan 模板已应用",
                    f"已添加 {len(tasks)} 个任务到今天",
                    self.tray.MessageIcon.Information,
                    1500,
                )
            except Exception:
                pass

    # ========== V3.2.2 月度回顾报告 ==========
    def _on_export_report(self):
        """V3.2.2 导出本月(或上月)月度回顾报告为单文件 HTML"""
        from datetime import date
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from .report import ReportGenerator

        # 默认导出"上个月"(月初看上个月报告更自然)
        today = date.today()
        if today.month == 1:
            year, month = today.year - 1, 12
        else:
            year, month = today.year, today.month - 1
        default_name = f"dayplan-{year}-{month:02d}.html"

        # 默认目录:用户文档/DayPlan 报告
        from .storage import data_dir
        default_dir = str(data_dir() / "reports")
        os.makedirs(default_dir, exist_ok=True)
        default_path = os.path.join(default_dir, default_name)

        # 弹保存对话框
        path, _ = QFileDialog.getSaveFileName(
            self,
            "导出月度回顾报告",
            default_path,
            "HTML 文件 (*.html);;所有文件 (*.*)",
        )
        if not path:
            return  # 用户取消

        try:
            gen = ReportGenerator(self._tasks, year, month)
            html = gen.generate_html()
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
            # 成功提示
            QMessageBox.information(
                self,
                "导出成功",
                f"已导出 {year} 年 {month} 月回顾报告:\n{path}\n\n"
                f"共 {gen._stats()['total']} 个任务 / "
                f"完成 {gen._stats()['completed']} 个 / "
                f"完成率 {gen._stats()['rate']:.1f}%",
            )
            # 用默认浏览器打开
            try:
                import webbrowser
                webbrowser.open(path)
            except Exception:
                pass
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"导出报告时出错:\n{e}")

    # ========== 关闭事件 ==========
    def closeEvent(self, event: QCloseEvent):
        if self._explicit_quit:
            self.reminder.stop()
            self._streak_timer.stop()
            # V3.2.1 停掉全局热键监听(避免孤儿线程)
            if hasattr(self, "_quick_add_hotkey") and self._quick_add_hotkey is not None:
                self._quick_add_hotkey.stop()
            event.accept()
            return
        if self.tray.isVisible():
            event.ignore()
            self.hide()
            self.tray.showMessage(
                "DayPlan",
                "已最小化到系统托盘，关闭主窗口不会退出程序。\n右键托盘图标可退出。",
                self.tray.MessageIcon.Information,
                3000,
            )
        else:
            event.accept()

    # ========== V2.5 缩放适配 ==========
    def resizeEvent(self, event):
        super().resizeEvent(event)
        # 更新全局缩放因子(最低 0.85x 防止文字被截断)
        new_factor = self.width() / 1100.0
        old_factor = responsive.get_scale()
        if abs(new_factor - old_factor) > 0.01:
            responsive.update_scale(self.width())
            # 触发所有 widget 重绘(自绘 grid 用 S()/F() 重新计算尺寸)
            self._refresh_all_views()
            for v in (self.day_view, self.week_view, self.month_view,
                      self.calendar_view, self.all_view, self.done_view, self.stats_view):
                if hasattr(v, 'update'):
                    v.update()
