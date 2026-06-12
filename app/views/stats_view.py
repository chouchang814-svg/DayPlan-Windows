"""
V3.0.4 统计视图
- 今日/本周/本月 完成统计
- 完成率
- 7 天完成趋势（自绘柱状图）
- ★ V3.0.5 9 个科技感扇形图(日/周/月 × 高/中/低,已完成/未完成占比)
- 分类分布
- 番茄钟统计
"""
from __future__ import annotations
from datetime import date, datetime, timedelta
from typing import List, Dict, Tuple
from collections import defaultdict, Counter

from PySide6.QtCore import Qt, QRect, QPointF, QRectF
from PySide6.QtGui import QFont, QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QScrollArea,
    QGridLayout, QSizePolicy
)

from ..models import Task, PENDING, COMPLETED, EARLY, OVERDUE


# 状态色
COLOR_DONE = "#43A047"
COLOR_EARLY = "#F9A825"
COLOR_PENDING = "#FFA726"
COLOR_OVERDUE = "#E53935"
COLOR_BAR = "#42A5F5"
COLOR_BAR_BG = "#E3F2FD"

# 科技感饼图配色(深色背景 + 霓虹色)
PIE_BG_DARK = "#0d1b2a"           # 深空蓝背景
PIE_BG_GRID = "#1a2940"           # 网格
PIE_RING_BORDER = "#00d9f5"       # 霓虹青色边框
PIE_DONE_GRAD_TOP = "#00f5a0"     # 已完成 = 霓虹绿
PIE_DONE_GRAD_BOT = "#00b894"
PIE_UNDONE = "#2c3e50"             # 未完成 = 暗灰
PIE_TEXT_MAIN = "#ffffff"
PIE_TEXT_SUB = "#7d8da1"
PIE_EMPTY_BG = "#16213e"           # 0 任务时背景

# 优先级 → (label, color, glow)
PRIO_STYLE = {
    1: ("低", "#1976D2", "#4FC3F7"),
    2: ("中", "#66BB6A", "#81C784"),
    3: ("高", "#EF6C00", "#FFB74D"),
}

# 视图 → (label, fn filter)
def _filter_day(tasks: List[Task], today: date) -> List[Task]:
    return [t for t in tasks if t.get_due() and t.get_due().date() == today]

def _filter_week(tasks: List[Task], today: date) -> List[Task]:
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return [t for t in tasks if t.get_due() and monday <= t.get_due().date() <= sunday]

def _filter_month(tasks: List[Task], today: date) -> List[Task]:
    return [t for t in tasks if t.get_due()
            and t.get_due().date().month == today.month
            and t.get_due().date().year == today.year]

VIEW_STYLE = [
    ("day",   "📅 日计划", _filter_day),
    ("week",  "🗓 周计划", _filter_week),
    ("month", "📆 月计划", _filter_month),
]


class StatCard(QFrame):
    """统计数字卡片"""

    def __init__(self, title: str, value: str, color: str = "#1976D2",
                 subtitle: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setMinimumHeight(100)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._build(title, value, color, subtitle)

    def _build(self, title, value, color, subtitle):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)
        t = QLabel(title)
        t.setStyleSheet("color: #607D8B; font-size: 11px; font-weight: 700; background: transparent;")
        layout.addWidget(t)
        v = QLabel(value)
        v.setStyleSheet(f"color: {color}; font-size: 28px; font-weight: 800; background: transparent;")
        layout.addWidget(v)
        if subtitle:
            s = QLabel(subtitle)
            s.setStyleSheet("color: #90A4AE; font-size: 10px; background: transparent;")
            layout.addWidget(s)
        self.setStyleSheet(f"""
            QFrame#StatCard {{
                background: white;
                border: 1px solid #E0E0E0;
                border-left: 4px solid {color};
                border-radius: 8px;
            }}
        """)


class BarChart(QWidget):
    """7 天完成趋势柱状图"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(180)
        self._data: List[tuple] = []
        self._today_color: str = "#1976D2"  # 默认蓝色,专注图用橙红

    def set_data(self, data: List[tuple]):
        """设置数据: list of (date, value, is_today)"""
        self._data = data
        self.update()

    def set_today_color(self, color_hex: str):
        """V3.2.4 自定义"今天"柱色(默认蓝;专注柱图用橙红)"""
        self._today_color = color_hex
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        margin_l, margin_r, margin_t, margin_b = 30, 10, 20, 28
        chart_w = w - margin_l - margin_r
        chart_h = h - margin_t - margin_b

        if not self._data:
            return

        max_v = max((d[1] for d in self._data), default=0)
        max_v = max(max_v, 1)

        p.setPen(QPen(QColor("#EEEEEE"), 1))
        for i in range(5):
            y = margin_t + int(chart_h * i / 4)
            p.drawLine(margin_l, y, w - margin_r, y)

        p.setPen(QColor("#90A4AE"))
        p.setFont(QFont("Microsoft YaHei", 8))
        for i in range(5):
            y = margin_t + int(chart_h * i / 4)
            v = int(max_v * (4 - i) / 4)
            p.drawText(QRect(0, y - 8, margin_l - 4, 16),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       str(v))

        n = len(self._data)
        bar_w = chart_w / n
        for i, (d, v, is_today) in enumerate(self._data):
            x = margin_l + int(i * bar_w + bar_w * 0.15)
            bw = int(bar_w * 0.7)
            bh = int(chart_h * v / max_v) if v > 0 else 0
            by = margin_t + chart_h - bh
            color = QColor(self._today_color if is_today else COLOR_BAR)
            p.setBrush(color)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(x, by, bw, max(bh, 2), 3, 3)
            if v > 0:
                p.setPen(QColor("#37474F"))
                p.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
                p.drawText(QRect(x, by - 18, bw, 16),
                           Qt.AlignmentFlag.AlignCenter, str(v))
            p.setPen(QColor("#455A64") if is_today else QColor("#90A4AE"))
            p.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold if is_today else QFont.Weight.Normal))
            label = d.strftime("%m-%d")
            wd = ["一", "二", "三", "四", "五", "六", "日"][d.weekday()]
            p.drawText(QRect(int(margin_l + i * bar_w), margin_t + chart_h + 4, int(bar_w), 12),
                       Qt.AlignmentFlag.AlignCenter, label)
            p.drawText(QRect(int(margin_l + i * bar_w), margin_t + chart_h + 16, int(bar_w), 12),
                       Qt.AlignmentFlag.AlignCenter, f"周{wd}")


class CategoryChart(QWidget):
    """分类分布条形图"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(120)
        self._data: List[tuple] = []

    def set_data(self, data: List[tuple]):
        self._data = data
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        if not self._data:
            return
        total = sum(d[1] for d in self._data) or 1
        row_h = min(28, h / max(len(self._data), 1))
        for i, (name, count, color) in enumerate(self._data):
            y = int(i * row_h)
            p.setPen(QColor("#37474F"))
            p.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
            p.drawText(QRect(8, y, 80, int(row_h)),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       name[:8])
            bar_x = 96
            bar_w_max = w - 96 - 60
            bw = int(bar_w_max * count / total)
            p.setBrush(QColor(color))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(bar_x, y + 6, bw, int(row_h - 12), 4, 4)
            p.setPen(QColor("#455A64"))
            p.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold))
            p.drawText(QRect(bar_x + bw + 6, y, 60, int(row_h)),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       f"{count} ({count*100//total}%)")


# ====================================================================
# V3.0.5 科技感扇形图
# ====================================================================
class PieChart(QWidget):
    """
    赛博朋克科技感饼图:深色背景 + 霓虹边框 + 渐变扇区 + 中央百分比
    2 扇区:已完成(霓虹绿渐变) / 未完成(暗灰)
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(180, 200)
        # (done, undone, total, accent_color, glow_color)
        self._done: int = 0
        self._undone: int = 0
        self._total: int = 0
        self._accent: str = "#00d9f5"
        self._glow: str = "#00f5a0"

    def set_data(self, done: int, undone: int, accent: str, glow: str):
        self._done = done
        self._undone = undone
        self._total = done + undone
        self._accent = accent
        self._glow = glow
        self.update()

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()

        # 1) 深色背景(圆角矩形)
        bg_rect = QRectF(4, 4, w - 8, h - 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PIE_BG_DARK))
        p.drawRoundedRect(bg_rect, 12, 12)

        # 2) 装饰网格线(科技感)
        p.setPen(QPen(QColor(PIE_BG_GRID), 1, Qt.PenStyle.DotLine))
        for i in range(1, 6):
            y = 4 + (h - 8) * i / 6
            p.drawLine(int(bg_rect.left() + 8), int(y), int(bg_rect.right() - 8), int(y))
        for i in range(1, 8):
            x = 4 + (w - 8) * i / 8
            p.drawLine(int(x), int(bg_rect.top() + 8), int(x), int(bg_rect.bottom() - 8))

        # 3) 霓虹边框
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(self._accent), 1.5))
        p.drawRoundedRect(bg_rect, 12, 12)

        # 4) 饼图区域
        pie_size = min(w, h) - 80
        pie_size = max(pie_size, 80)
        cx = w / 2
        cy = h / 2 - 6  # 略偏上,腾出底部空间

        if self._total == 0:
            # 空状态:深色圆 + 提示
            p.setPen(QPen(QColor(PIE_EMPTY_BG), 1))
            p.setBrush(QColor(PIE_EMPTY_BG))
            r = pie_size / 2
            p.drawEllipse(QPointF(cx, cy), r, r)
            # 中央提示
            p.setPen(QColor(PIE_TEXT_SUB))
            p.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
            p.drawText(QRectF(0, cy - 12, w, 24),
                       Qt.AlignmentFlag.AlignCenter, "暂无数据")
            # 底部
            p.setFont(QFont("Microsoft YaHei", 10))
            p.setPen(QColor(PIE_TEXT_SUB))
            p.drawText(QRectF(0, h - 32, w, 20),
                       Qt.AlignmentFlag.AlignCenter, "0 项任务")
            return

        r = pie_size / 2
        rect = QRectF(cx - r, cy - r, pie_size, pie_size)

        # 4a) 绘制未完成扇区(底色)
        if self._undone > 0:
            # 未完成 = 暗灰,整圈背景
            undone_angle = self._undone * 360 / self._total * 16
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(PIE_UNDONE))
            p.drawPie(rect, 0, int(undone_angle))

        # 4b) 绘制已完成扇区(渐变霓虹绿,从顶部 12 点开始顺时针)
        if self._done > 0:
            done_angle = self._done * 360 / self._total * 16
            # 渐变填充
            grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
            grad.setColorAt(0, QColor(PIE_DONE_GRAD_TOP))
            grad.setColorAt(1, QColor(PIE_DONE_GRAD_BOT))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(grad))
            p.drawPie(rect, int(90 * 16), int(done_angle))  # 90*16 = 12点位置

        # 4c) 边框圈(更亮一圈)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(self._accent), 1.2))
        p.drawEllipse(QPointF(cx, cy), r, r)

        # 5) 中央百分比
        percent = round(self._done * 100 / self._total)
        # 大字
        p.setPen(QColor(PIE_TEXT_MAIN))
        p.setFont(QFont("Microsoft YaHei", 22, QFont.Weight.Black))
        p.drawText(QRectF(0, cy - 18, w, 36),
                   Qt.AlignmentFlag.AlignCenter, f"{percent}%")
        # 小字
        p.setPen(QColor(PIE_TEXT_SUB))
        p.setFont(QFont("Microsoft YaHei", 9))
        p.drawText(QRectF(0, cy + 14, w, 16),
                   Qt.AlignmentFlag.AlignCenter, "完成率")

        # 6) 底部数据
        p.setPen(QColor(self._glow))
        p.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold))
        p.drawText(QRectF(0, h - 30, w, 16),
                   Qt.AlignmentFlag.AlignCenter,
                   f"✓ {self._done}  /  ✗ {self._undone}  /  总 {self._total}")


class PieCard(QFrame):
    """单个扇形卡片:标题 + 扇形 + 描述"""

    def __init__(self, view_label: str, prio_label: str, prio_color: str,
                 prio_glow: str, parent=None):
        super().__init__(parent)
        self.setObjectName("PieCard")
        self.setMinimumSize(260, 280)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        # 标题
        title = QLabel(f"{view_label} · {prio_label}优先级")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            f"color: {prio_color}; font-size: 13px; font-weight: 800; "
            f"background: transparent; padding: 4px;"
        )
        layout.addWidget(title)

        # 饼
        self.pie = PieChart()
        layout.addWidget(self.pie, 1)

        # 描述(下面有"0 任务" 之类)
        self.desc = QLabel("暂无任务")
        self.desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc.setStyleSheet(
            "color: #607D8B; font-size: 11px; background: transparent; padding: 2px;"
        )
        layout.addWidget(self.desc)

        # 卡片整体样式
        self.setStyleSheet("""
            QFrame#PieCard {
                background: #0f1729;
                border: 1px solid #1a2940;
                border-radius: 14px;
            }
        """)

    def set_data(self, done: int, undone: int):
        prio_color = "#00d9f5"
        prio_glow = "#00f5a0"
        self.pie.set_data(done, undone, prio_color, prio_glow)
        total = done + undone
        if total == 0:
            self.desc.setText("无该优先级的任务")
        else:
            self.desc.setText(f"已完成 {done} 项 · 未完成 {undone} 项 · 总 {total} 项")


# ====================================================================
# StatsView
# ====================================================================
class StatsView(QWidget):
    """V3.0.5 统计视图"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("StatsView")
        self._tasks: List[Task] = []
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(14)

        # V3.0.6 欢迎 banner(常驻)
        welcome = QLabel(
            "👋 欢迎使用 DayPlan!这里是数据统计页,展示你 9 维度的完成率\n"
            "📅 日计划 · 🗓 周计划 · 📆 月计划(列)  ×  🎯 高 · 中 · 低(行)\n"
            "💡 扇区 = 已完成(青绿) / 未完成(深灰),中央 = 完成率百分比"
        )
        welcome.setStyleSheet(
            "color: #00d9f5; font-size: 12px; padding: 12px 16px; "
            "background: #0f1729; border: 1px solid #00d9f5; "
            "border-radius: 8px; line-height: 1.6;"
        )
        welcome.setWordWrap(True)
        root.addWidget(welcome)

        title = QLabel("📊 任务统计")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #1565C0;")
        root.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setObjectName("StatsScroll")
        host = QWidget()
        self._host_layout = QVBoxLayout(host)
        self._host_layout.setContentsMargins(0, 0, 0, 0)
        self._host_layout.setSpacing(14)
        scroll.setWidget(host)
        root.addWidget(scroll, 1)

        self._placeholder = QLabel("📈 暂无数据")
        self._placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._placeholder.setStyleSheet("color: #90A4AE; font-size: 14px; padding: 40px;")
        self._host_layout.addWidget(self._placeholder)
        self._host_layout.addStretch(1)

        self._scroll_host = host

    def set_tasks(self, tasks: List[Task]):
        self._tasks = tasks
        self._refresh()

    def _refresh(self):
        # V3.0.6 彻底清空(每次 set_tasks 都完全重建,避免累积)
        while self._host_layout.count():
            it = self._host_layout.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self._placeholder.setParent(None)
        # 旧 _card_by_id 清掉(虽然 PieCard 不在 cards_layout,但保险起见)
        if hasattr(self, "_card_by_id"):
            self._card_by_id = {}

        today = date.today()

        # V3.3.1 简化:只显示 9 维科技感饼图
        # 之前还有 4 个今日 KPI / 完成趋势柱图 / 专注时长柱图 / 本月 KPI / 分类 / 优先级 / 标签
        # 全部移除,只留 9 个扇形图
        self._add_pie_section(today)

    def _add_pie_section(self, today: date):
        """V3.0.5 9 个扇形图(日/周/月 × 高/中/低)

        V3.1.3 修复:用 QGridLayout 直接布局 9 饼 + 3 行 header,
        避免之前 QHBoxLayout+wrap 嵌套导致 wrap 被压扁(37px → 看不见饼图)
        """
        # 大标题
        big_title = QLabel("🎯 完成占比分析 · 9 维科技感扇形图")
        big_title.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        big_title.setStyleSheet(
            "color: #00d9f5; padding-top: 10px; padding-bottom: 2px; "
            "letter-spacing: 1px;"
        )
        self._host_layout.addWidget(big_title)

        sub = QLabel(
            "每行 = 一个优先级(高/中/低) · 每列 = 一个视图(日/周/月)"
            " · 扇区 = 已完成 vs 未完成(总任务为 1)"
        )
        sub.setStyleSheet("color: #607D8B; font-size: 11px; padding-bottom: 4px;")
        sub.setWordWrap(True)
        self._host_layout.addWidget(sub)

        # 准备 3x3 数据
        prio_order = [3, 2, 1]  # 高/中/低 行
        for prio_v in prio_order:
            prio_label, prio_color, prio_glow = PRIO_STYLE[prio_v]
            # 行标题
            row_lbl = QLabel(f"━━ {prio_label}优先级 ━━")
            row_lbl.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
            row_lbl.setStyleSheet(
                f"color: {prio_color}; padding: 6px 0 2px 0; "
                f"letter-spacing: 1px;"
            )
            self._host_layout.addWidget(row_lbl)

            # V3.1.3:用 QHBoxLayout(不嵌套 QWidget wrap),3 个 card 加 stretch
            row = QHBoxLayout()
            row.setSpacing(10)
            row.setContentsMargins(0, 0, 0, 0)

            for view_key, view_label, filter_fn in VIEW_STYLE:
                filtered = filter_fn(self._tasks, today)
                p_filtered = [t for t in filtered if int(getattr(t, "priority", 0) or 0) == prio_v]
                done = sum(1 for t in p_filtered if t.completed_at)
                undone = sum(1 for t in p_filtered if not t.completed_at)

                card = PieCard(view_label, prio_label, prio_color, prio_glow)
                card.set_data(done, undone)
                # V3.1.3:每个 card 显式 setMinimumSize 确保不被压
                card.setMinimumSize(260, 290)
                card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
                row.addWidget(card, 1)

            # V3.1.3:把 row layout 直接 add 到 _host_layout(QVBoxLayout.addLayout)
            # QVBoxLayout 会按 card 的 setMinimumSize 正确分配高度
            self._host_layout.addLayout(row)
