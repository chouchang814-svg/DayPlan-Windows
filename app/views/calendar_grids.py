"""
V2.5 日历视图 - 3 个自绘网格控件(视觉大改 + 响应式)
- MonthGrid: 月视图(任务标题预览 + 跨月/周末/今天视觉强化)
- WeekGrid:  周视图(2 行日期标题 + 任务卡自适应)
- DayTimeline: 日视图(更大行高 + 时间强化)

缩放:通过 app.responsive.S() 和 F() 计算所有尺寸/字号
"""
from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import List, Dict, Optional, Tuple
from collections import defaultdict

from PySide6.QtCore import Qt, Signal, QPoint, QRect, QSize
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QMouseEvent, QPaintEvent
from PySide6.QtWidgets import QWidget, QSizePolicy

from ..models import Task, PENDING, COMPLETED, EARLY, OVERDUE
from ..styles import theme_for
from ..responsive import S, F, get_scale


# 状态色(任务标题文字色)
STATUS_TEXT_COLOR = {
    PENDING:   "#5D4037",   # 棕 - 普通未完成
    OVERDUE:   "#B71C1C",   # 深红 - 已过期
    COMPLETED: "#1B5E20",   # 深绿 - 已完成
    EARLY:     "#F57F17",   # 深金 - 提前完成
}

# 周几标题
WEEKDAY_HEADERS = ["一", "二", "三", "四", "五", "六", "日"]


def _month_grid_dates(year: int, month: int) -> List[Tuple[date, bool]]:
    """返回月视图 6×7=42 个 (date, is_current_month)"""
    first = date(year, month, 1)
    offset = first.weekday()
    start = first - timedelta(days=offset)
    return [(start + timedelta(days=i), (start + timedelta(days=i)).month == month)
            for i in range(42)]


def _week_dates(ref: date) -> List[date]:
    """ref 所在周的 7 天(周一~周日)"""
    offset = ref.weekday()
    return [ref - timedelta(days=offset) + timedelta(days=i) for i in range(7)]


def _ellipsize(text: str, max_chars: int) -> str:
    """中文按 1 字符宽度算,超过 max_chars 加 …"""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "…"


# ============================================================
# 月视图 V2.5 - 圆角格子 + 跨月整格底色 + 任务标题预览 + 强化视觉
# ============================================================
class MonthGrid(QWidget):
    date_clicked = Signal(date)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("MonthGrid")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._ref_date: date = date.today()
        self._selected: date = date.today()
        self._hover: Optional[date] = None
        self._tasks_by_date: Dict[date, List[Task]] = {}
        # 主题色(用 _theme_* 区分 V2.5 新主题)
        self._theme_bg = QColor("#FFFFFF")
        self._theme_primary = QColor("#FF8A65")
        self._theme_primary_dark = QColor("#E64A19")
        self._theme_text_main = QColor("#263238")
        self._theme_text_sub = QColor("#90A4AE")
        self._theme_other_bg = QColor("#F5F5F5")  # 跨月格背景
        self._theme_weekend_bg = QColor("#FFF3E0")  # 周末格背景
        self._theme_today_bg = QColor("#F8BBD0")  # 今天格背景(粉色)V3.2.1.1
        self._theme_select_border = QColor("#FF6E40")  # 选中边框
        self._theme_grid_line = QColor("#ECEFF1")

    def set_view_theme(self, view_key: str):
        theme = theme_for(view_key)
        self._theme_primary = QColor(theme["primary"])
        self._theme_primary_dark = QColor(theme["primary_dark"])
        self._theme_text_main = QColor(theme["text_main"])
        self._theme_select_border = QColor(theme["primary_dark"])
        self.update()

    def set_reference_date(self, d: date):
        self._ref_date = d.replace(day=1)
        self.update()

    def set_selected(self, d: date):
        self._selected = d
        self.update()

    def set_tasks(self, tasks: List[Task]):
        self._tasks_by_date = defaultdict(list)
        for t in tasks:
            d = t.get_due()
            if d:
                self._tasks_by_date[d.date()].append(t)
        self.update()

    def minimumSizeHint(self) -> QSize:
        return QSize(560, 360)

    # ---- 绘制 ----
    def paintEvent(self, ev: QPaintEvent):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(self.rect(), self._theme_bg)

        w, h = self.width(), self.height()
        # 边距(响应式)
        margin = S(8)
        header_h = S(36)  # 周几标题行
        gap = S(2)        # 格子间距
        # 6×7 格子:V2.5.1 用宽度优先,高度限 ≤ 宽 * 1.15(防大屏拉成竖长矩形)
        avail_w = w - margin * 2 - gap * 6
        avail_h = h - margin * 2 - header_h - gap * 5
        cell_w = avail_w / 7
        cell_h_unclipped = avail_h / 6
        # 限高:不超 cell_w * 1.15,保持近似正方形
        cell_h = min(cell_h_unclipped, cell_w * 1.15)
        # 字号:跟格子尺寸联动(小格子→小字,大格子→大字)
        cell_base = min(cell_w, cell_h)
        f_header = F(max(9, int(cell_base / 8)), QFont.Weight.Bold)
        f_date = F(max(10, int(cell_base / 7)), QFont.Weight.Bold)
        f_task = F(max(8, int(cell_base / 10)))
        # 圆角
        radius = S(6)

        # === 顶部周几标题 ===
        p.setFont(f_header)
        for i, wd in enumerate(WEEKDAY_HEADERS):
            x = margin + i * (cell_w + gap)
            y = margin
            rect = QRect(int(x), int(y), int(cell_w), header_h)
            # 周六/日 浅红底
            if i >= 5:
                p.fillRect(rect, self._theme_weekend_bg)
            else:
                p.fillRect(rect, self._theme_other_bg)
            text_color = QColor("#D84315") if i >= 5 else self._theme_text_main
            p.setPen(text_color)
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"周{wd}")

        # === 6×7 格子 ===
        dates = _month_grid_dates(self._ref_date.year, self._ref_date.month)
        today = date.today()
        for idx, (d, is_current) in enumerate(dates):
            row, col = divmod(idx, 7)
            x = margin + col * (cell_w + gap)
            y = margin + header_h + gap + row * (cell_h + gap)
            cw, ch = int(cell_w), int(cell_h)
            rect = QRect(int(x), int(y), cw, ch)
            is_weekend = col >= 5
            is_today = d == today
            is_hover = d == self._hover and d != self._selected
            is_select = d == self._selected

            # 1. 底色
            if is_today:
                p.fillRect(rect, self._theme_today_bg)
            elif not is_current:
                p.fillRect(rect, self._theme_other_bg)
            elif is_weekend:
                p.fillRect(rect, self._theme_weekend_bg)
            elif is_hover:
                p.fillRect(rect, self._theme_primary.lighter(180))
            else:
                p.fillRect(rect, self._theme_bg)

            # 2. 圆角边框(选中/今天)
            if is_select and not is_today:
                pen = QPen(self._theme_select_border, S(2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(pen)
                p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), radius, radius)

            # 3. 日期数字(V3.2.1.1:当天隐藏数字,只靠粉色背景区分)
            if is_today:
                text_color = QColor("#212121")  # 当天文字改黑色
            elif not is_current:
                text_color = self._theme_text_sub
            elif is_weekend:
                text_color = QColor("#D84315")
            else:
                text_color = self._theme_text_main
            p.setPen(text_color)
            p.setFont(f_date)
            # V3.2.1.1:隐藏当天的日期数字(只留粉色背景)
            if not is_today:
                pad = S(6)
                p.drawText(rect.adjusted(pad, pad, -pad, 0),
                           Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
                           str(d.day))

            # 4. 任务标题预览(替代 V2.0 圆点)
            tasks = self._tasks_by_date.get(d, [])
            if tasks and is_current:  # 跨月格不显示任务预览
                self._draw_task_preview(p, rect, tasks, f_task, is_today)

    def _draw_task_preview(self, p: QPainter, rect: QRect, tasks: List[Task],
                           f_task: QFont, is_today: bool):
        """格子底部画 2 行任务标题预览(V2.5 新设计)"""
        # 最多显示 2 条
        max_show = 2
        show_tasks = [t for t in tasks if t.get_status() not in (COMPLETED,)][:max_show]
        more_count = len(tasks) - len(show_tasks)

        line_h = max(S(12), f_task.pointSize() + S(4))
        start_y = rect.bottom() - line_h * len(show_tasks) - S(2) - (S(12) if more_count > 0 else 0)
        text_color = QColor("#212121") if is_today else QColor(STATUS_TEXT_COLOR.get(show_tasks[0].get_status() if show_tasks else PENDING, "#5D4037"))  # V3.2.1.1:当天用黑字
        p.setFont(f_task)
        p.setPen(text_color)

        # 文字最大宽度(留 padding,按字符宽度估算)
        avg_char_w = max(S(6), f_task.pointSize() + 1)
        max_chars = max(3, (rect.width() - S(12)) // avg_char_w)
        for i, t in enumerate(show_tasks):
            y = start_y + i * line_h
            # 状态色左侧短条
            bar_color = QColor(STATUS_TEXT_COLOR.get(t.get_status(), "#5D4037"))
            # V3.2.1.1:粉色背景上用状态色,不再强制白色
            bar_w = S(2)
            p.fillRect(QRect(rect.x() + S(4), y + S(2), bar_w, line_h - S(4)), bar_color)
            # 标题文字
            text_color = QColor("#212121") if is_today else bar_color  # V3.2.1.1:当天黑字
            p.setPen(text_color)
            p.drawText(
                QRect(rect.x() + S(9), y, rect.width() - S(12), line_h),
                int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                    | Qt.TextFlag.TextSingleLine),
                _ellipsize(t.title, max_chars)
            )

        # "+N" 角标(右下)V3.2.1.1:粉色背景用普通徽章
        if more_count > 0:
            badge_w = S(20)
            badge_h = S(12)
            bx = rect.right() - badge_w - S(2)
            by = rect.top() + S(2)
            p.setBrush(QColor("#FFFFFF"))
            p.setPen(QPen(self._theme_primary, S(1)))
            p.drawRoundedRect(QRect(bx, by, badge_w, badge_h), S(3), S(3))
            p.setPen(self._theme_primary_dark)
            p.setFont(F(8, QFont.Weight.Bold))
            p.drawText(QRect(bx, by, badge_w, badge_h),
                       Qt.AlignmentFlag.AlignCenter, f"+{more_count + 1}" if len(show_tasks) < max_show else f"+{more_count}")

    # ---- 交互 ----
    def mousePressEvent(self, ev: QMouseEvent):
        if ev.button() != Qt.MouseButton.LeftButton:
            return
        d = self._hit_test(ev.position().x(), ev.position().y())
        if d:
            self._selected = d
            self._ref_date = d.replace(day=1)
            self.date_clicked.emit(d)
            self.update()

    def mouseMoveEvent(self, ev: QMouseEvent):
        d = self._hit_test(ev.position().x(), ev.position().y())
        if d != self._hover:
            self._hover = d
            self.update()

    def leaveEvent(self, ev):
        if self._hover is not None:
            self._hover = None
            self.update()

    def _hit_test(self, mx: float, my: float) -> Optional[date]:
        w, h = self.width(), self.height()
        margin = S(8)
        header_h = S(36)
        gap = S(2)
        cell_w = (w - margin * 2 - gap * 6) / 7
        cell_h = (h - margin * 2 - header_h - gap * 5) / 6
        if my < margin + header_h:
            return None
        rel_x = mx - margin
        rel_y = my - margin - header_h - gap
        col = int(rel_x // (cell_w + gap))
        row = int(rel_y // (cell_h + gap))
        if not (0 <= col <= 6 and 0 <= row <= 5):
            return None
        # 精确:在 gap 区域不命中
        x_in_cell = rel_x - col * (cell_w + gap)
        y_in_cell = rel_y - row * (cell_h + gap)
        if x_in_cell > cell_w or y_in_cell > cell_h:
            return None
        idx = row * 7 + col
        dates = _month_grid_dates(self._ref_date.year, self._ref_date.month)
        return dates[idx][0]


# ============================================================
# 周视图 V2.5 - 顶栏 2 行 + 任务卡自适应 + +N 徽章
# ============================================================
class WeekGrid(QWidget):
    date_clicked = Signal(date)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("WeekGrid")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self._ref_date: date = date.today()
        self._selected: date = date.today()
        self._hover: Optional[date] = None
        self._tasks_by_date: Dict[date, List[Task]] = {}
        self._theme_bg = QColor("#FFFFFF")
        self._theme_primary = QColor("#FF8A65")
        self._theme_primary_dark = QColor("#E64A19")
        self._theme_text_main = QColor("#263238")
        self._theme_text_sub = QColor("#90A4AE")
        self._theme_today_bg = QColor("#F8BBD0")  # 粉色 V3.2.1.1
        self._theme_select_border = QColor("#FF6E40")
        self._theme_other_bg = QColor("#F8F9FA")
        self._theme_weekend_bg = QColor("#FFF3E0")
        self._theme_grid_line = QColor("#ECEFF1")
        self._theme_card_border = QColor("#FFD54F")

    def set_view_theme(self, view_key: str):
        theme = theme_for(view_key)
        self._theme_primary = QColor(theme["primary"])
        self._theme_primary_dark = QColor(theme["primary_dark"])
        self._theme_text_main = QColor(theme["text_main"])
        self._theme_select_border = QColor(theme["primary_dark"])
        self._theme_card_border = QColor(theme["primary"])
        self.update()

    def set_reference_date(self, d: date):
        self._ref_date = d - timedelta(days=d.weekday())
        self.update()

    def set_selected(self, d: date):
        self._selected = d
        self.update()

    def set_tasks(self, tasks: List[Task]):
        self._tasks_by_date = defaultdict(list)
        for t in tasks:
            d = t.get_due()
            if d:
                self._tasks_by_date[d.date()].append(t)
        self.update()

    def minimumSizeHint(self) -> QSize:
        return QSize(560, 280)

    def paintEvent(self, ev: QPaintEvent):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(self.rect(), self._theme_bg)

        w, h = self.width(), self.height()
        margin = S(8)
        header_h = S(72)  # 加大:放 2 行
        gap = S(2)
        cell_w = (w - margin * 2 - gap * 6) / 7
        cell_h = h - margin * 2 - header_h
        radius = S(6)

        f_wd = F(11)
        f_date_big = F(22, QFont.Weight.Bold)
        f_card = F(10)

        week_dates = _week_dates(self._ref_date)
        today = date.today()

        for i, d in enumerate(week_dates):
            x = margin + i * (cell_w + gap)
            cw = int(cell_w)
            ch = int(cell_h)
            is_today = d == today
            is_weekend = i >= 5
            is_select = d == self._selected
            is_hover = d == self._hover and not is_select

            # === 顶部日期标题区 ===
            header_rect = QRect(int(x), margin, cw, header_h)
            if is_today:
                p.fillRect(header_rect, self._theme_today_bg)
            elif is_weekend:
                p.fillRect(header_rect, self._theme_weekend_bg)
            else:
                p.fillRect(header_rect, self._theme_other_bg)

            # 顶部分隔线
            p.setPen(QPen(self._theme_grid_line, 1))
            p.drawLine(int(x), margin + header_h, int(x + cw), margin + header_h)

            # 文字(V3.2.1.1:当天改黑字)
            text_color = QColor("#212121") if is_today else (
                QColor("#D84315") if is_weekend else self._theme_text_main
            )
            p.setPen(text_color)
            # "周一"
            p.setFont(f_wd)
            p.drawText(QRect(int(x), margin + S(6), cw, S(16)),
                       Qt.AlignmentFlag.AlignCenter, f"周{WEEKDAY_HEADERS[i]}")
            # 大数字(V3.2.1.1:当天隐藏数字)
            p.setFont(f_date_big)
            if not is_today:
                p.drawText(QRect(int(x), margin + S(22), cw, S(32)),
                           Qt.AlignmentFlag.AlignCenter, str(d.day))

            # === 任务卡区域 ===
            tasks = self._tasks_by_date.get(d, [])
            card_area_y = margin + header_h + S(2)
            card_area_h = ch - S(4)
            card_area_x = int(x) + S(2)
            card_area_w = cw - S(4)

            # 选中/hover 边框
            if is_select:
                area_rect = QRect(card_area_x, card_area_y, card_area_w, card_area_h)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(self._theme_select_border, S(2)))
                p.drawRoundedRect(area_rect, radius, radius)
            elif is_hover:
                area_rect = QRect(card_area_x, card_area_y, card_area_w, card_area_h)
                p.fillRect(area_rect, self._theme_primary.lighter(185))

            # 画任务卡(自适应高度)
            if tasks:
                self._draw_cards(p, card_area_x, card_area_y, card_area_w, card_area_h,
                                 tasks, f_card, is_today)

    def _draw_cards(self, p: QPainter, x: int, y: int, w: int, h: int,
                    tasks: List[Task], f_card: QFont, is_today: bool):
        """画任务卡(自适应高度)"""
        max_show = 5
        show = tasks[:max_show]
        more = len(tasks) - max_show
        card_gap = S(3)
        if more > 0:
            # 留 S(16) 给 +N
            usable_h = h - S(16)
        else:
            usable_h = h
        card_h = max(S(22), (usable_h - card_gap * (len(show) - 1)) // max(1, len(show)))
        max_chars = max(3, (w - S(16)) // S(7))

        for i, t in enumerate(show):
            cy = y + i * (card_h + card_gap)
            rect = QRect(x, cy, w, card_h)
            st = t.get_status()
            # 背景色按状态
            if st == OVERDUE:
                bg = QColor("#FFEBEE")
            elif st == COMPLETED:
                bg = QColor("#E8F5E9")
            elif st == EARLY:
                bg = QColor("#FFF8E1")
            else:
                bg = QColor(STATUS_TEXT_COLOR.get(st, "#5D4037")).lighter(190)
            # V3.2.1.1:粉色背景下用正常卡片底色(不再 darker)
            p.setBrush(bg)
            p.setPen(QPen(QColor(STATUS_TEXT_COLOR.get(st, "#5D4037")), S(1)))
            p.drawRoundedRect(rect, S(4), S(4))
            # 标题文字
            p.setPen(QColor(STATUS_TEXT_COLOR.get(st, "#5D4037")))
            p.setFont(f_card)
            p.drawText(rect.adjusted(S(4), 0, -S(4), 0),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                           | Qt.TextFlag.TextSingleLine),
                       _ellipsize(t.title, max_chars))

        # +N 徽章
        if more > 0:
            badge_w = S(48)
            badge_h = S(16)
            bx = x + (w - badge_w) // 2
            by = y + h - badge_h
            p.setBrush(self._theme_primary)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(QRect(bx, by, badge_w, badge_h), S(8), S(8))
            p.setPen(QColor("#FFFFFF"))
            p.setFont(F(9, QFont.Weight.Bold))
            p.drawText(QRect(bx, by, badge_w, badge_h),
                       Qt.AlignmentFlag.AlignCenter, f"+{more} 项")

    def mousePressEvent(self, ev: QMouseEvent):
        if ev.button() != Qt.MouseButton.LeftButton:
            return
        d = self._hit_test(ev.position().x(), ev.position().y())
        if d:
            self._selected = d
            self.date_clicked.emit(d)
            self.update()

    def mouseMoveEvent(self, ev: QMouseEvent):
        d = self._hit_test(ev.position().x(), ev.position().y())
        if d != self._hover:
            self._hover = d
            self.update()

    def leaveEvent(self, ev):
        if self._hover is not None:
            self._hover = None
            self.update()

    def _hit_test(self, mx: float, my: float) -> Optional[date]:
        w, h = self.width(), self.height()
        margin = S(8)
        header_h = S(72)
        gap = S(2)
        cell_w = (w - margin * 2 - gap * 6) / 7
        if my < margin or my > margin + header_h + h - margin - header_h:
            return None
        rel_x = mx - margin
        col = int(rel_x // (cell_w + gap))
        x_in_cell = rel_x - col * (cell_w + gap)
        if x_in_cell > cell_w:
            return None
        if not (0 <= col <= 6):
            return None
        return _week_dates(self._ref_date)[col]


# ============================================================
# 日视图 V2.5 - 大行高 + 强化时间标签 + 卡条更宽
# ============================================================
class DayTimeline(QWidget):
    date_clicked = Signal(date)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DayTimeline")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._ref_date: date = date.today()
        self._tasks: List[Task] = []
        self._theme_bg = QColor("#FFFFFF")
        self._theme_primary = QColor("#FF8A65")
        self._theme_primary_dark = QColor("#E64A19")
        self._theme_text_main = QColor("#263238")
        self._theme_text_sub = QColor("#90A4AE")
        self._theme_grid_line = QColor("#ECEFF1")
        self._theme_grid_line_strong = QColor("#CFD8DC")
        self._theme_now_line = QColor("#E53935")
        self._theme_hour_bg = QColor("#FAFAFA")

    def set_view_theme(self, view_key: str):
        theme = theme_for(view_key)
        self._theme_primary = QColor(theme["primary"])
        self._theme_primary_dark = QColor(theme["primary_dark"])
        self._theme_text_main = QColor(theme["text_main"])
        self.update()

    def set_reference_date(self, d: date):
        self._ref_date = d
        self.update()

    def set_tasks(self, tasks: List[Task]):
        self._tasks = [t for t in tasks
                       if t.get_due() and t.get_due().date() == self._ref_date]
        self.update()

    def minimumSizeHint(self) -> QSize:
        return QSize(400, 560)

    def paintEvent(self, ev: QPaintEvent):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(self.rect(), self._theme_bg)

        w, h = self.width(), self.height()
        # 响应式:行高根据高度计算,最少 36
        time_col_w = S(64)
        content_x = time_col_w
        content_w = w - time_col_w - S(8)
        row_h = max(S(36), h // 26)  # 24 行 + 头尾余量
        radius = S(6)

        f_time = F(10, QFont.Weight.Bold)
        f_card = F(11, QFont.Weight.Bold)
        f_card_sub = F(9)

        # === 24 行 ===
        for hour in range(24):
            y = hour * row_h
            # 时间标签
            p.setFont(f_time)
            p.setPen(self._theme_text_sub)
            p.drawText(QRect(0, y, time_col_w - S(6), row_h),
                       int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                       f"{hour:02d}:00")
            # 行线
            p.setPen(QPen(self._theme_grid_line, 1))
            p.drawLine(content_x, y + row_h - 1, w - S(4), y + row_h - 1)
            # 整点强调
            p.setPen(QPen(self._theme_grid_line_strong, 1))
            p.drawLine(content_x, y, w - S(4), y)
            # 左侧 1px 分隔
            p.setPen(QPen(self._theme_grid_line_strong, 1))
            p.drawLine(content_x, y, content_x, y + row_h)

        # === 当前时间红线(仅当 ref_date == 今天)===
        if self._ref_date == date.today():
            now = datetime.now()
            now_y = now.hour * row_h + int(now.minute / 60 * row_h)
            p.setPen(QPen(self._theme_now_line, S(2)))
            p.drawLine(content_x + S(2), now_y, w - S(4), now_y)
            # 圆点
            p.setBrush(self._theme_now_line)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPoint(content_x - S(5), now_y), S(5), S(5))

        # === 任务卡条 ===
        # 把任务映射到对应小时
        for t in self._tasks:
            due = t.get_due()
            if not due:
                continue
            hour = due.hour
            minute = due.minute
            y = hour * row_h + S(2)
            x = content_x + S(4)
            card_w = content_w - S(8)
            card_h = row_h - S(4)

            st = t.get_status()
            bar_color = QColor(STATUS_TEXT_COLOR.get(st, "#5D4037"))
            # 背景
            if st == OVERDUE:
                bg = QColor("#FFEBEE")
            elif st == COMPLETED:
                bg = QColor("#E8F5E9")
            elif st == EARLY:
                bg = QColor("#FFF8E1")
            else:
                bg = bar_color.lighter(195)
            p.setBrush(bg)
            p.setPen(QPen(bar_color, S(1)))
            p.drawRoundedRect(QRect(x, y, card_w, card_h), radius, radius)
            # 左侧状态色条
            p.fillRect(QRect(x, y, S(3), card_h), bar_color)
            # 标题 + 时间
            time_str = due.strftime("%H:%M")
            p.setPen(bar_color)
            p.setFont(f_card)
            p.drawText(QRect(x + S(8), y + S(1), card_w - S(16), S(16)),
                       int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                           | Qt.TextFlag.TextSingleLine),
                       f"⏰ {time_str}  {t.title}")
            # 备注(有就显示)
            if t.description and card_h > S(30):
                p.setPen(self._theme_text_sub)
                p.setFont(f_card_sub)
                p.drawText(QRect(x + S(8), y + S(16), card_w - S(16), card_h - S(16)),
                           int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                               | Qt.TextFlag.TextSingleLine),
                           _ellipsize(t.description, max(8, (card_w - S(16)) // S(6))))

    def mousePressEvent(self, ev: QMouseEvent):
        # 简化:点击任意位置发出当前日期
        self.date_clicked.emit(self._ref_date)
