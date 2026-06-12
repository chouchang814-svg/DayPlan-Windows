"""
V2.0 日历视图容器
- 顶栏：左右箭头、标题、视图切换（月/周/日）、回到今天
- 主体：QStackedWidget 装 3 个自绘网格
- 下方：选中日期的任务列表（复用 TaskCard）
"""
from __future__ import annotations
from datetime import date, datetime
from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QStackedWidget, QFrame, QScrollArea, QButtonGroup, QSizePolicy
)

from ..models import Task
from .calendar_grids import MonthGrid, WeekGrid, DayTimeline
from ..widgets.task_card import TaskCard
from ..responsive import S, F


# 视图模式
MODE_MONTH = "month"
MODE_WEEK = "week"
MODE_DAY = "day"
MODE_LABELS = {
    MODE_MONTH: "📅 月",
    MODE_WEEK: "🗓 周",
    MODE_DAY: "📋 日",
}


class CalendarView(QWidget):
    """V2.0 日历视图 - 容器"""
    # 用户点击日期时发出（main_window 可以用来切到 day_view）
    date_selected = Signal(date)
    # 复用 BaseView 同款信号（让 main_window 绑定一致）
    add_requested = Signal()
    edit_requested = Signal(str)
    completed = Signal(str)
    deleted = Signal(str)
    reschedule = Signal(str)
    duplicate = Signal(str)  # V2.15 复制任务
    move_up = Signal(str)    # V2.16 上移
    move_down = Signal(str)  # V2.16 下移

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("CalendarView")
        # 当前显示模式 + 参考日期
        self._mode: str = MODE_MONTH
        self._ref: date = date.today()
        self._selected: date = date.today()
        self._tasks: List[Task] = []

        self._build()
        self._wire()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(S(16), S(12), S(16), S(12))
        root.setSpacing(S(10))

        # ===== 顶栏第 1 行:◀ 标题 ▶ + 弹性 + 今天 + 新建 =====
        bar1 = QHBoxLayout()
        bar1.setSpacing(S(8))

        # 上一个
        self.btn_prev = QPushButton("◀")
        self.btn_prev.setObjectName("CalNavBtn")
        self.btn_prev.setFixedSize(S(36), S(32))
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.setFont(F(12))
        bar1.addWidget(self.btn_prev)

        # 标题
        self.title_label = QLabel()
        self.title_label.setObjectName("CalTitle")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setFont(F(14, QFont.Weight.Bold))
        bar1.addWidget(self.title_label, 1)

        # 下一个
        self.btn_next = QPushButton("▶")
        self.btn_next.setObjectName("CalNavBtn")
        self.btn_next.setFixedSize(S(36), S(32))
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setFont(F(12))
        bar1.addWidget(self.btn_next)

        bar1.addSpacing(S(12))

        # 回到今天
        self.btn_today = QPushButton("📅 今天")
        self.btn_today.setObjectName("CalTodayBtn")
        self.btn_today.setMinimumHeight(S(32))
        self.btn_today.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_today.setFont(F(11))
        bar1.addWidget(self.btn_today)

        # 添加任务按钮(针对选中日期)
        self.btn_add = QPushButton("➕ 新建")
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.setMinimumHeight(S(32))
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.setFont(F(11))
        bar1.addWidget(self.btn_add)

        root.addLayout(bar1)

        # ===== 顶栏第 2 行:月/周/日 分段控件(居中) =====
        bar2 = QHBoxLayout()
        bar2.setSpacing(0)
        bar2.addStretch(1)
        self._mode_group = QButtonGroup(self)
        self._mode_group.setExclusive(True)
        self._mode_buttons: dict = {}
        for i, mode_key in enumerate((MODE_MONTH, MODE_WEEK, MODE_DAY)):
            btn = QPushButton(MODE_LABELS[mode_key])
            btn.setObjectName("CalModeBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(S(30))
            btn.setMinimumWidth(S(72))
            btn.setFont(F(11))
            btn.clicked.connect(lambda _checked=False, m=mode_key: self._set_mode(m))
            self._mode_group.addButton(btn, i)
            self._mode_buttons[mode_key] = btn
            bar2.addWidget(btn)
        bar2.addStretch(1)
        root.addLayout(bar2)

        # ===== 主体:3 个 grid =====
        self.stack = QStackedWidget()
        self.month_grid = MonthGrid()
        self.week_grid = WeekGrid()
        self.day_timeline = DayTimeline()
        self.stack.addWidget(self.month_grid)  # 0
        self.stack.addWidget(self.week_grid)   # 1
        self.stack.addWidget(self.day_timeline)  # 2
        root.addWidget(self.stack, 1)  # V2.5.1 改 stretch=1(占主要空间)

        # ===== 下方:选中日期任务列表(已选日期挪到这)=====
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setObjectName("CalSeparator")
        sep.setFixedHeight(2)
        root.addWidget(sep)

        # 任务列表标题栏:左边"X日" + 右边"已选 YYYY-MM-DD 周X"
        list_bar = QHBoxLayout()
        list_bar.setSpacing(S(8))
        self.list_title = QLabel()
        self.list_title.setObjectName("CalListTitle")
        self.list_title.setFont(F(12, QFont.Weight.Bold))
        list_bar.addWidget(self.list_title, 1)
        self.selected_label = QLabel()
        self.selected_label.setObjectName("CalSelectedLabel")
        self.selected_label.setFont(F(11))
        self.selected_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        list_bar.addWidget(self.selected_label)
        root.addLayout(list_bar)

        self.task_list_host = QWidget()
        self.task_list_layout = QVBoxLayout(self.task_list_host)
        self.task_list_layout.setContentsMargins(0, 0, 0, 0)
        self.task_list_layout.setSpacing(S(8))
        self.task_list_layout.addStretch(1)
        # 滚动:V2.5.1 设 max height 防大屏拉得过高,让 stack 占主空间
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.task_list_host)
        scroll.setObjectName("CalTaskScroll")
        scroll.setMaximumHeight(S(260))  # 上限
        scroll.setMinimumHeight(S(120))  # 下限
        root.addWidget(scroll, 0)  # stretch=0(不抢 stack 空间)

        # 初始状态
        self._set_mode(MODE_MONTH)
        self._refresh_title()
        self._refresh_selected_label()

    def _wire(self):
        self.btn_prev.clicked.connect(self._on_prev)
        self.btn_next.clicked.connect(self._on_next)
        self.btn_today.clicked.connect(self._on_today)
        self.btn_add.clicked.connect(self.add_requested.emit)
        # 3 个 grid 都发出 date_clicked
        self.month_grid.date_clicked.connect(self._on_date_clicked)
        self.week_grid.date_clicked.connect(self._on_date_clicked)
        self.day_timeline.date_clicked.connect(self._on_date_clicked)

    # ========== 外部接口 ==========
    def set_tasks(self, tasks: List[Task]):
        self._tasks = tasks
        self.month_grid.set_tasks(tasks)
        self.week_grid.set_tasks(tasks)
        self.day_timeline.set_tasks(tasks)
        self._refresh_task_list()

    def set_view_theme(self, view_key: str):
        """应用主题色"""
        self.month_grid.set_view_theme(view_key)
        self.week_grid.set_view_theme(view_key)
        self.day_timeline.set_view_theme(view_key)

    def get_selected_date(self) -> date:
        """当前选中的日期（用于"新建任务"时预填截止时间）"""
        return self._selected

    def refresh_tasks(self):
        """数据变更后刷新 3 个 grid 和任务列表"""
        self.month_grid.set_tasks(self._tasks)
        self.week_grid.set_tasks(self._tasks)
        self.day_timeline.set_tasks(self._tasks)
        self._refresh_task_list()

    # ========== 内部 ==========
    def _set_mode(self, mode: str):
        self._mode = mode
        self._mode_buttons[mode].setChecked(True)
        idx = {MODE_MONTH: 0, MODE_WEEK: 1, MODE_DAY: 2}[mode]
        self.stack.setCurrentIndex(idx)
        # 切换模式时调整参考日期
        if mode == MODE_MONTH:
            self.month_grid.set_reference_date(self._ref)
            self.month_grid.set_selected(self._selected)
        elif mode == MODE_WEEK:
            self.week_grid.set_reference_date(self._selected)
            self.week_grid.set_selected(self._selected)
        else:
            self.day_timeline.set_reference_date(self._selected)
        self._refresh_title()
        self._refresh_task_list()

    def _on_prev(self):
        if self._mode == MODE_MONTH:
            # 上个月
            year, month = self._ref.year, self._ref.month
            if month == 1:
                year -= 1
                month = 12
            else:
                month -= 1
            self._ref = self._ref.replace(year=year, month=month, day=1)
            self.month_grid.set_reference_date(self._ref)
        elif self._mode == MODE_WEEK:
            self._ref = self._ref - (self._selected - self._ref)
            self._selected = self._selected - __import__("datetime").timedelta(days=7)
            self._ref = self._selected - __import__("datetime").timedelta(days=self._selected.weekday())
            self.week_grid.set_reference_date(self._selected)
        else:
            from datetime import timedelta
            self._selected = self._selected - timedelta(days=1)
            self.day_timeline.set_reference_date(self._selected)
            self.day_timeline.set_tasks(self._tasks)
        self._refresh_title()
        self._refresh_selected_label()
        self._refresh_task_list()

    def _on_next(self):
        from datetime import timedelta
        if self._mode == MODE_MONTH:
            year, month = self._ref.year, self._ref.month
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1
            self._ref = self._ref.replace(year=year, month=month, day=1)
            self.month_grid.set_reference_date(self._ref)
        elif self._mode == MODE_WEEK:
            self._selected = self._selected + timedelta(days=7)
            self._ref = self._selected - timedelta(days=self._selected.weekday())
            self.week_grid.set_reference_date(self._selected)
        else:
            self._selected = self._selected + timedelta(days=1)
            self.day_timeline.set_reference_date(self._selected)
            self.day_timeline.set_tasks(self._tasks)
        self._refresh_title()
        self._refresh_selected_label()
        self._refresh_task_list()

    def _on_today(self):
        self._ref = date.today()
        self._selected = date.today()
        if self._mode == MODE_MONTH:
            self.month_grid.set_reference_date(self._ref)
            self.month_grid.set_selected(self._selected)
        elif self._mode == MODE_WEEK:
            self.week_grid.set_reference_date(self._selected)
            self.week_grid.set_selected(self._selected)
        else:
            self.day_timeline.set_reference_date(self._selected)
            self.day_timeline.set_tasks(self._tasks)
        self._refresh_title()
        self._refresh_selected_label()
        self._refresh_task_list()

    def _on_date_clicked(self, d: date):
        self._selected = d
        self.month_grid.set_selected(d)
        self.week_grid.set_selected(d)
        # V2.0.1: set_reference_date + 重新过滤任务（按新日期）
        self.day_timeline.set_reference_date(d)
        self.day_timeline.set_tasks(self._tasks)
        self._refresh_title()
        self._refresh_selected_label()
        self._refresh_task_list()
        self.date_selected.emit(d)

    def _refresh_title(self):
        if self._mode == MODE_MONTH:
            self.title_label.setText(f"{self._ref.year} 年 {self._ref.month} 月")
        elif self._mode == MODE_WEEK:
            week_dates = self._week_dates_of(self._selected)
            self.title_label.setText(
                f"{week_dates[0].strftime('%m-%d')} ~ {week_dates[-1].strftime('%m-%d')}"
            )
        else:
            wd_map = {0: "一", 1: "二", 2: "三", 3: "四", 4: "五", 5: "六", 6: "日"}
            wd = wd_map[self._selected.weekday()]
            self.title_label.setText(
                f"{self._selected.year} 年 {self._selected.month} 月 {self._selected.day} 日 周{wd}"
            )

    def _refresh_selected_label(self):
        wd_map = {0: "一", 1: "二", 2: "三", 3: "四", 4: "五", 5: "六", 6: "日"}
        wd = wd_map[self._selected.weekday()]
        self.selected_label.setText(f"📌 已选 {self._selected.strftime('%Y-%m-%d')} 周{wd}")

    def _refresh_task_list(self):
        # 标题
        n = sum(1 for t in self._tasks if t.get_due() and t.get_due().date() == self._selected)
        self.list_title.setText(
            f"📋 {self._selected.strftime('%m-%d')} 的任务 ({n})"
        )
        # 清空现有
        while self.task_list_layout.count():
            it = self.task_list_layout.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        # 加新卡片
        day_tasks = [t for t in self._tasks
                     if t.get_due() and t.get_due().date() == self._selected]
        # 已完成排后面
        from ..models import COMPLETED, EARLY
        day_tasks.sort(key=lambda t: (t.get_status() in (COMPLETED, EARLY), t.get_due() or datetime.min))
        for i, t in enumerate(day_tasks, 1):
            card = TaskCard(t, number=i, view="all", parent=self.task_list_host)
            card.completed_clicked.connect(self.completed.emit)
            card.delete_clicked.connect(self.deleted.emit)
            card.edit_clicked.connect(self.edit_requested.emit)
            card.reschedule_clicked.connect(self.reschedule.emit)
            card.duplicate_clicked.connect(self.duplicate.emit)  # V2.15
            card.move_up_clicked.connect(self.move_up.emit)     # V2.16
            card.move_down_clicked.connect(self.move_down.emit) # V2.16
            self.task_list_layout.addWidget(card)
        if not day_tasks:
            empty = QLabel("🎉 这天没有任务")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #90A4AE; font-size: 13px; padding: 20px;")
            self.task_list_layout.addWidget(empty)
        self.task_list_layout.addStretch(1)

    @staticmethod
    def _week_dates_of(d: date):
        from datetime import timedelta
        offset = d.weekday()
        return [d - timedelta(days=offset) + timedelta(days=i) for i in range(7)]
