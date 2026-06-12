"""全部未完成任务 - V3.0.4 多选 chip + 全选按钮 + 已/未完成分组"""
from datetime import datetime
from typing import List
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QComboBox
)

from ..models import Task
from .. import styles
from .base_view import BaseView
from ..widgets.task_card import TaskCard


# V3.0.4 优先级 - 多选 checkbox 风格(☐ 未选 / ☑ 选中)
# 配色:低=蓝/中=浅绿/高=橙
PRIORITY_CHIPS = [
    # (value, label, color)
    (1, "低", "#1976D2"),
    (2, "中", "#66BB6A"),
    (3, "高", "#EF6C00"),
]

_PRIO_LABEL = {1: "低", 2: "中", 3: "高"}


class AllView(BaseView):
    """
    V3.0.4:
    - 顶部 3 个 chip 多选(默认全选 1+2+3)
    - 加「✅ 全选」按钮:一键勾上 3 个
    - 列表分两段:「📋 未完成」+「✅ 已完成」
    - 排序方式仍可调
    """

    def __init__(self, parent=None):
        super().__init__("all", parent)
        # V3.0.4 多选:默认全选 3 个优先级
        self._priority_filter: set = {1, 2, 3}
        self._build_filter_bar()
        # 副标题
        self._refresh_subtitle()

    def _refresh_subtitle(self):
        if self._priority_filter == {1, 2, 3}:
            txt = "📋 所有未完成项 · 全部优先级 · 列表按已完成/未完成分组"
        elif not self._priority_filter:
            txt = "📋 当前未选任何优先级(空筛选)"
        else:
            sel = " ".join(_PRIO_LABEL[v] for v in sorted(self._priority_filter))
            txt = f"🎯 当前筛选:优先级 = 「{sel}」 · 列表按已完成/未完成分组"
        self.subtitle_label.setText(txt)

    def _build_filter_bar(self):
        self.filter_bar = QFrame()
        self.filter_bar.setObjectName("PriorityFilterBar")
        self.filter_bar.setStyleSheet("""
            QFrame#PriorityFilterBar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FAFAFA, stop:1 #ECEFF1);
                border: 1px solid #CFD8DC;
                border-radius: 10px;
                padding: 2px;
            }
        """)
        fb_layout = QHBoxLayout(self.filter_bar)
        fb_layout.setContentsMargins(12, 8, 12, 8)
        fb_layout.setSpacing(6)

        # 标题
        lbl = QLabel("🎯 优先级:")
        lbl.setStyleSheet(
            "color: #37474F; font-size: 12px; font-weight: 700; "
            "background: transparent;"
        )
        fb_layout.addWidget(lbl)

        # 3 个 chip - 多选 checkbox 风格
        self._chip_btns: list[QPushButton] = []
        for value, label, color in PRIORITY_CHIPS:
            is_selected = (value in self._priority_filter)
            btn = QPushButton()
            btn.setCheckable(True)
            btn.setChecked(is_selected)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("priority_value", value)
            btn.setMinimumHeight(30)
            btn.setMinimumWidth(72)
            btn.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
            self._update_chip_text(btn, value, is_selected)
            btn.clicked.connect(lambda _checked=False, v=value: self._toggle_priority(v))
            fb_layout.addWidget(btn)
            self._chip_btns.append(btn)

        # V3.0.4 新增:✅ 全选按钮(在 chip 后面)
        self.btn_select_all = QPushButton("✅ 全选")
        self.btn_select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_all.setStyleSheet(
            "QPushButton { background: #E0F2F1; color: #00695C; "
            "border: 1px solid #4DB6AC; border-radius: 6px; "
            "padding: 4px 12px; font-size: 12px; font-weight: 700; "
            "margin-left: 4px; }"
            "QPushButton:hover { background: #B2DFDB; }"
        )
        self.btn_select_all.clicked.connect(self._select_all_priorities)
        fb_layout.addWidget(self.btn_select_all)

        fb_layout.addStretch(1)

        # V2.17 排序方式下拉框
        sort_lbl = QLabel("排序:")
        sort_lbl.setStyleSheet(
            "color: #37474F; font-size: 12px; font-weight: 700; "
            "background: transparent;"
        )
        fb_layout.addWidget(sort_lbl)
        from .. import load_sort_mode
        self.cmb_sort = QComboBox()
        self.cmb_sort.addItem("🔀 自动", "")
        self.cmb_sort.addItem("🕐 截止日期", "due")
        self.cmb_sort.addItem("🔤 字母 A-Z", "alpha")
        self.cmb_sort.addItem("✋ 手动顺序", "manual")
        cur_mode = load_sort_mode()
        idx = self.cmb_sort.findData(cur_mode)
        if idx < 0:
            idx = 0
        self.cmb_sort.setCurrentIndex(idx)
        self.cmb_sort.setMinimumHeight(28)
        self.cmb_sort.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cmb_sort.setStyleSheet(
            "QComboBox { background: white; color: #00695C; "
            "border: 1px solid #4DB6AC; border-radius: 6px; "
            "padding: 2px 8px; font-size: 11px; font-weight: 700; }"
            "QComboBox:hover { background: #E0F2F1; }"
        )
        self.cmb_sort.currentIndexChanged.connect(self._on_sort_mode_changed)
        fb_layout.addWidget(self.cmb_sort)

        # 计数
        self.filter_count = QLabel("")
        self.filter_count.setStyleSheet(
            "color: #455A64; font-size: 11px; font-weight: 700; "
            "background: rgba(255,255,255,180); padding: 2px 8px; "
            "border-radius: 4px;"
        )
        fb_layout.addWidget(self.filter_count)

        parent_layout = self.layout()
        if parent_layout is not None:
            parent_layout.insertWidget(1, self.filter_bar)

    def _chip_style(self, color: str, selected: bool) -> str:
        """多选 chip - 选中=彩色实底+白字+☑,未选=白底+灰边+☐"""
        if selected:
            return (
                f"QPushButton {{ background: {color}; color: white; "
                f"border: 1.5px solid {color}; border-radius: 6px; "
                f"padding: 2px 10px; margin: 0; }}"
                f"QPushButton:hover {{ background: white; color: {color}; "
                f"border: 1.5px solid {color}; }}"
            )
        else:
            return (
                f"QPushButton {{ background: white; color: #455A64; "
                f"border: 1.5px solid #B0BEC5; border-radius: 6px; "
                f"padding: 2px 10px; margin: 0; }}"
                f"QPushButton:hover {{ background: #F5F5F5; color: {color}; "
                f"border: 1.5px solid {color}; }}"
            )

    def _update_chip_text(self, btn: QPushButton, value: int, selected: bool):
        prefix = "☑" if selected else "☐"
        label = _PRIO_LABEL[value]
        btn.setText(f"{prefix} {label}")
        for v, _, color in PRIORITY_CHIPS:
            if v == value:
                btn.setStyleSheet(self._chip_style(color, selected))
                break

    def _toggle_priority(self, value: int):
        """V3.0.4 多选:切换某个的开关(至少留 1 个避免空)"""
        if value in self._priority_filter:
            if len(self._priority_filter) == 1:
                return
            self._priority_filter.discard(value)
        else:
            self._priority_filter.add(value)
        self._refresh_chips()
        self._refresh_subtitle()
        if hasattr(self, "_all_tasks_cache"):
            self.set_tasks(self._all_tasks_cache)

    def _select_all_priorities(self):
        """V3.0.5 全选按钮 toggle:已全选则全清,否则全选"""
        if self._priority_filter == {1, 2, 3}:
            # 已全选 → 全部取消
            self._priority_filter = set()
        else:
            # 有未选 → 全选
            self._priority_filter = {1, 2, 3}
        self._refresh_chips()
        self._refresh_subtitle()
        if hasattr(self, "_all_tasks_cache"):
            self.set_tasks(self._all_tasks_cache)

    def _refresh_chips(self):
        for btn in self._chip_btns:
            v = btn.property("priority_value")
            selected = (v in self._priority_filter)
            btn.setChecked(selected)
            self._update_chip_text(btn, v, selected)

    def _apply_sort(self, filtered: List[Task]) -> List[Task]:
        from .. import load_sort_mode, load_task_order
        from .. import SORT_MODE_DUE, SORT_MODE_ALPHA, SORT_MODE_MANUAL
        mode = load_sort_mode()
        if mode == SORT_MODE_DUE:
            filtered.sort(key=lambda t: t.get_due() or datetime.max)
        elif mode == SORT_MODE_ALPHA:
            filtered.sort(key=lambda t: t.title)
        elif mode == SORT_MODE_MANUAL:
            order = load_task_order("all")
            if order:
                ordered = []
                seen = set()
                for tid in order:
                    for t in filtered:
                        if t.id == tid and tid not in seen:
                            ordered.append(t)
                            seen.add(tid)
                            break
                remaining = [t for t in filtered if t.id not in seen]
                remaining.sort(key=lambda t: t.get_due() or datetime.max)
                filtered = ordered + remaining
        else:
            filtered.sort(key=lambda t: t.get_due() or datetime.max)
        return filtered

    def _add_section_header(self, title: str, count: int, color: str):
        lbl = QLabel(f"{title}  ·  {count} 项")
        lbl.setStyleSheet(
            f"color: {color}; font-size: 13px; font-weight: 800; "
            f"padding: 10px 4px 6px 4px; background: transparent; "
            f"border-bottom: 2px solid {color};"
        )
        self.cards_layout.addWidget(lbl)

    def _wire_card(self, card: TaskCard, t: Task):
        card.completed_clicked.connect(self.completed.emit)
        card.delete_clicked.connect(self.deleted.emit)
        card.edit_clicked.connect(self.edit_requested.emit)
        card.reschedule_clicked.connect(self.reschedule.emit)
        card.duplicate_clicked.connect(self.duplicate.emit)
        card.move_up_clicked.connect(self.move_up.emit)
        card.move_down_clicked.connect(self.move_down.emit)
        card.selection_toggled.connect(self._on_selection_toggled)
        card.destroyed.connect(lambda _=None, tid=t.id: self._on_card_destroyed(tid))
        card.set_multi_mode(self._multi_mode, t.id in self._selected_ids)

    def set_tasks(self, tasks: List[Task]):
        """V3.0.4 多选过滤 + 分组(未完成/已完成)展示"""
        self._all_tasks_cache = list(tasks)
        # 多选过滤(空集 = 显示全部,跟旧 V2.7 行为一致)
        if self._priority_filter:
            filtered = [t for t in self._all_tasks_cache
                        if t.priority in self._priority_filter]
        else:
            filtered = []
        # 排序
        filtered = self._apply_sort(filtered)
        # 分组
        pending = [t for t in filtered if not t.completed_at]
        done = [t for t in filtered if t.completed_at]

        # 自己渲染
        self._clear_cards()
        self._card_by_id: dict = {}

        if not filtered:
            if not self._priority_filter:
                msg = "🚫 当前未选任何优先级 · 点击「✅ 全选」恢复显示全部"
            else:
                sel = " ".join(_PRIO_LABEL[v] for v in sorted(self._priority_filter))
                msg = f"🎯 当前没有「{sel}」优先级的任务"
            empty = QLabel(msg)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #607D8B; font-size: 14px; padding: 60px 20px;")
            self.cards_layout.addWidget(empty)
            self.cards_layout.addStretch(1)
            self._update_batch_count()
            self._refresh_count()
            return

        idx = 0
        # 1) 未完成段
        if pending:
            self._add_section_header("📋 未完成", len(pending), "#F57C00")
            for t in pending:
                idx += 1
                card = TaskCard(t, idx, self.view_key, self.scroll_content)
                self._wire_card(card, t)
                self.cards_layout.addWidget(card)
                self._card_by_id[t.id] = card

        # 2) 已完成段
        if done:
            self._add_section_header("✅ 已完成", len(done), "#43A047")
            for t in done:
                idx += 1
                card = TaskCard(t, idx, self.view_key, self.scroll_content)
                self._wire_card(card, t)
                self.cards_layout.addWidget(card)
                self._card_by_id[t.id] = card

        self.cards_layout.addStretch(1)
        self._update_batch_count()
        self._refresh_count()

    def _refresh_count(self):
        if not hasattr(self, "_all_tasks_cache"):
            self.filter_count.setText("")
            return
        if self._priority_filter:
            total_p = sum(1 for t in self._all_tasks_cache
                          if t.priority in self._priority_filter and not t.completed_at)
            total_d = sum(1 for t in self._all_tasks_cache
                          if t.priority in self._priority_filter and t.completed_at)
        else:
            total_p = total_d = 0
        self.filter_count.setText(f"未完成 {total_p} · 已完成 {total_d}")

    def _on_sort_mode_changed(self, idx: int):
        from .. import save_sort_mode
        mode = self.cmb_sort.currentData() or ""
        save_sort_mode(mode)
        if hasattr(self, "_all_tasks_cache") and self._all_tasks_cache:
            self.set_tasks(self._all_tasks_cache)

    def refresh(self):
        if hasattr(self, "_all_tasks_cache"):
            self.set_tasks(self._all_tasks_cache)
        else:
            super().refresh()
