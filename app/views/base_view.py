"""视图基类 - 5 视图 + 编号 + 排序 + 打印"""
import os
import webbrowser
from datetime import datetime
from typing import List

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QSizePolicy, QFileDialog, QMessageBox
)

from ..models import Task, COMPLETED, EARLY, OVERDUE
from ..widgets.task_card import TaskCard
from .. import styles


def render_print_html(view_key: str, tasks: List[Task], theme: dict) -> str:
    """生成可打印的 HTML 文件内容"""
    # 按序号排序（沿用视图排序规则）
    view_titles = {
        "day": "日计划", "week": "周计划", "month": "月计划",
        "done": "已完成", "all": "全部任务",
    }
    title = f"DayPlan · {view_titles.get(view_key, view_key)}"
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    primary = theme["primary"]
    primary_dark = theme["primary_dark"]
    card_bg = theme["card_bg"]
    text_main = theme["text_main"]
    text_sub = theme["text_sub"]

    # 任务行
    rows = []
    for i, t in enumerate(tasks, 1):
        st = t.get_status()
        # 状态标签
        if st == COMPLETED:
            st_label = '<span class="badge done">✓ 已完成</span>'
        elif st == EARLY:
            st_label = '<span class="badge early">🎁 提前</span>'
        elif st == OVERDUE:
            st_label = '<span class="badge overdue">⚠️ 过期</span>'
        elif t.is_imminent():
            st_label = '<span class="badge imminent">🔥 临近</span>'
        else:
            st_label = ""
        # 标题：已完成加删除线
        if st in (COMPLETED, EARLY):
            title_html = f'<span class="title-done">{t.title}</span>'
        else:
            title_html = t.title
        # 时间
        time_html = t.time_str()
        # 分类
        cat_html = f'<span class="cat">{t.category}</span>' if t.category else ''
        # 描述
        desc_html = f'<div class="desc">{t.description}</div>' if t.description else ''

        rows.append(f"""
        <div class="task">
          <div class="num">{i:02d}</div>
          <div class="body">
            <div class="row1">{title_html} {cat_html} {st_label}</div>
            <div class="row2">🕐 {time_html}</div>
            {desc_html}
          </div>
        </div>
        """)

    tasks_html = "\n".join(rows) if rows else '<div class="empty">📭 这个时间段没有任务</div>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  @media print {{
    body {{ background: white !important; }}
    .no-print {{ display: none !important; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: #fafafa; color: {text_main};
    max-width: 820px; margin: 0 auto; padding: 32px 28px;
  }}
  .header {{
    border-bottom: 3px solid {primary};
    padding-bottom: 16px; margin-bottom: 24px;
  }}
  .header h1 {{
    margin: 0 0 4px 0; color: {primary_dark};
    font-size: 28px; font-weight: 800;
  }}
  .header .meta {{
    color: {text_sub}; font-size: 13px;
  }}
  .toolbar {{
    background: {primary}; color: white;
    padding: 14px 18px; border-radius: 10px;
    margin-bottom: 18px; font-size: 14px;
    display: flex; align-items: center; gap: 10px;
  }}
  .toolbar kbd {{
    background: rgba(255,255,255,0.25); padding: 2px 8px; border-radius: 4px;
    font-family: monospace; font-size: 13px;
  }}
  .task {{
    display: flex; gap: 12px;
    background: {card_bg};
    border: 1px solid #e0e0e0;
    border-left: 4px solid {primary};
    border-radius: 10px;
    padding: 12px 14px; margin-bottom: 10px;
    page-break-inside: avoid;
  }}
  .num {{
    color: {primary}; font-weight: 800; font-size: 18px;
    min-width: 28px;
  }}
  .body {{ flex: 1; }}
  .row1 {{
    font-size: 15px; font-weight: 700; color: {text_main};
    margin-bottom: 4px;
  }}
  .row2 {{
    font-size: 12px; color: {text_sub};
  }}
  .desc {{
    font-size: 12px; color: {text_sub};
    margin-top: 4px; padding-top: 4px;
    border-top: 1px dashed #ddd;
  }}
  .cat {{
    background: {primary}; color: white;
    padding: 1px 7px; border-radius: 6px;
    font-size: 11px; font-weight: 600;
    margin-left: 6px;
  }}
  .badge {{
    padding: 1px 7px; border-radius: 6px;
    font-size: 11px; font-weight: 700;
    margin-left: 6px;
  }}
  .badge.done {{ background: #C8E6C9; color: #1B5E20; }}
  .badge.early {{ background: #FFE082; color: #5D4037; }}
  .badge.overdue {{ background: #FFCDD2; color: #B71C1C; }}
  .badge.imminent {{ background: #FFE0B2; color: #E65100; }}
  .title-done {{ text-decoration: line-through; color: #777; }}
  .empty {{
    text-align: center; padding: 60px 20px;
    color: {text_sub}; font-size: 16px;
  }}
  .footer {{
    margin-top: 32px; padding-top: 16px;
    border-top: 1px solid #ddd;
    color: {text_sub}; font-size: 11px; text-align: center;
  }}
  @page {{ size: A4; margin: 15mm; }}
</style>
</head>
<body>
<div class="header">
  <h1>📅 {title}</h1>
  <div class="meta">生成于 {generated_at} · 共 {len(tasks)} 项</div>
</div>

<div class="toolbar no-print">
  💡 提示：按 <kbd>Ctrl</kbd> + <kbd>P</kbd>（或 <kbd>⌘</kbd> + <kbd>P</kbd>）打印此页
</div>

{tasks_html}

<div class="footer">
  DayPlan - 虽然计划赶不上变化，但是没有计划就没有目标，做个懂规划的人，事事必定胸有成竹
</div>
</body>
</html>
"""


class BaseView(QWidget):
    """基础任务列表视图 - 通用版（5 视图都继承）"""

    add_requested = Signal()
    edit_requested = Signal(str)
    completed = Signal(str)
    deleted = Signal(str)
    snoozed = Signal(str, int)
    reschedule = Signal(str)
    duplicate = Signal(str)  # V2.15 复制任务(从右键菜单)
    move_up = Signal(str)    # V2.16 上移
    move_down = Signal(str)  # V2.16 下移
    # V3.0 批量操作信号
    batch_complete = Signal(list)       # [task_id, ...]
    batch_delete = Signal(list)
    batch_add_tag = Signal(list, str)   # [task_id, ...], tag_text
    batch_set_priority = Signal(list, int)  # [task_id, ...], priority (0-3)
    batch_duplicate = Signal(list)

    def __init__(self, view_key: str, parent=None):
        super().__init__(parent)
        self.view_key = view_key
        theme = styles.theme_for(view_key)
        self._title = theme["label"]
        self._subtitle = self._default_subtitle()
        self._tasks: List[Task] = []
        self._allow_print = view_key in ("day", "week", "month")
        # V3.0 多选状态(每个视图独立)
        self._multi_mode: bool = False
        self._selected_ids: set = set()
        self._build()
        self._apply_theme()

    def _default_subtitle(self) -> str:
        from datetime import datetime
        if self.view_key == "day":
            return f"今天 {datetime.now().strftime('%Y-%m-%d')} · 专注当下"
        if self.view_key == "week":
            return "本周 · 把握节奏"
        if self.view_key == "month":
            return f"{datetime.now().strftime('%Y 年 %m 月')} · 目标拆解"
        if self.view_key == "done":
            return "已完成的计划 · 按完成时间倒序"
        if self.view_key == "all":
            return "所有未完成项 · 按紧急度排序"
        return ""

    def _build(self):
        from PySide6.QtWidgets import QGraphicsDropShadowEffect
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # ===== 顶部 TopBar - 立体磨砂白 =====
        self.top_frame = QFrame()
        self.top_frame.setObjectName("TopBar")
        top_shadow = QGraphicsDropShadowEffect(self.top_frame)
        top_shadow.setBlurRadius(20)
        top_shadow.setOffset(0, 4)
        top_shadow.setColor(Qt.GlobalColor.black)
        # 改用 RGBA
        from PySide6.QtGui import QColor
        top_shadow.setColor(QColor(0, 0, 0, 35))
        self.top_frame.setGraphicsEffect(top_shadow)

        top = QHBoxLayout(self.top_frame)
        top.setContentsMargins(16, 14, 16, 14)
        top.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        self.title_label = QLabel(self._title)
        self.title_label.setObjectName("ViewTitle")
        title_col.addWidget(self.title_label)

        self.subtitle_label = QLabel(self._subtitle)
        self.subtitle_label.setObjectName("ViewSubTitle")
        title_col.addWidget(self.subtitle_label)

        top.addLayout(title_col, 1)
        top.addStretch(1)

        if self._allow_print:
            self.btn_print = QPushButton("🖨  打印")
            self.btn_print.setObjectName("PrintBtn")
            self.btn_print.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_print.clicked.connect(self._on_print)
            # 加按钮阴影
            btn_shadow = QGraphicsDropShadowEffect(self.btn_print)
            btn_shadow.setBlurRadius(8)
            btn_shadow.setOffset(0, 2)
            btn_shadow.setColor(QColor(0, 0, 0, 40))
            self.btn_print.setGraphicsEffect(btn_shadow)
            top.addWidget(self.btn_print, 0, Qt.AlignmentFlag.AlignVCenter)

        # V3.0 多选模式 toggle 按钮
        self.btn_multi = QPushButton("☑️  多选")
        self.btn_multi.setObjectName("MultiBtn")
        self.btn_multi.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_multi.setCheckable(True)
        self.btn_multi.clicked.connect(self._on_multi_toggle)
        multi_shadow = QGraphicsDropShadowEffect(self.btn_multi)
        multi_shadow.setBlurRadius(8)
        multi_shadow.setOffset(0, 2)
        multi_shadow.setColor(QColor(0, 0, 0, 35))
        self.btn_multi.setGraphicsEffect(multi_shadow)
        top.addWidget(self.btn_multi, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_add = QPushButton("➕  新建任务")
        self.btn_add.setObjectName("PrimaryBtn")
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self.add_requested.emit)
        btn_shadow2 = QGraphicsDropShadowEffect(self.btn_add)
        btn_shadow2.setBlurRadius(10)
        btn_shadow2.setOffset(0, 3)
        btn_shadow2.setColor(QColor(0, 0, 0, 50))
        self.btn_add.setGraphicsEffect(btn_shadow2)
        top.addWidget(self.btn_add, 0, Qt.AlignmentFlag.AlignVCenter)

        # V3.0 批量操作工具栏(默认隐藏,进入多选模式时显示,取代 btn_add)
        self.batch_toolbar = QFrame()
        self.batch_toolbar.setObjectName("BatchToolbar")
        self.batch_toolbar.setVisible(False)
        batch_layout = QHBoxLayout(self.batch_toolbar)
        batch_layout.setContentsMargins(12, 8, 12, 8)
        batch_layout.setSpacing(6)

        self.batch_count_label = QLabel("已选 0 项")
        self.batch_count_label.setObjectName("BatchCountLabel")
        batch_layout.addWidget(self.batch_count_label)

        # 5 个批量操作按钮 + 取消选择
        self.btn_batch_complete = self._make_batch_btn("✔ 标记完成", danger=False)
        self.btn_batch_complete.clicked.connect(self._on_batch_complete)
        batch_layout.addWidget(self.btn_batch_complete)

        self.btn_batch_tag = self._make_batch_btn("🏷 加标签", danger=False)
        self.btn_batch_tag.clicked.connect(self._on_batch_tag)
        batch_layout.addWidget(self.btn_batch_tag)

        self.btn_batch_priority = self._make_batch_btn("🎯 改优先级", danger=False)
        self.btn_batch_priority.clicked.connect(self._on_batch_priority)
        batch_layout.addWidget(self.btn_batch_priority)

        self.btn_batch_duplicate = self._make_batch_btn("📋 复制", danger=False)
        self.btn_batch_duplicate.clicked.connect(self._on_batch_duplicate)
        batch_layout.addWidget(self.btn_batch_duplicate)

        self.btn_batch_delete = self._make_batch_btn("🗑 删除", danger=True)
        self.btn_batch_delete.clicked.connect(self._on_batch_delete)
        batch_layout.addWidget(self.btn_batch_delete)

        batch_layout.addStretch(1)

        self.btn_batch_cancel = QPushButton("✖ 取消选择")
        self.btn_batch_cancel.setObjectName("BatchBtnCancel")
        self.btn_batch_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_batch_cancel.clicked.connect(self._on_batch_clear)
        batch_layout.addWidget(self.btn_batch_cancel)

        # 把 batch_toolbar 加到 top 之后(放在 title 下面)
        layout.addWidget(self.top_frame)
        layout.addWidget(self.batch_toolbar)

        # 滚动区
        self.scroll = QScrollArea()
        self.scroll.setObjectName("TaskScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("TaskScrollContent")
        self.scroll.setWidget(self.scroll_content)

        self.cards_layout = QVBoxLayout(self.scroll_content)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(10)
        self.cards_layout.addStretch(1)

        layout.addWidget(self.scroll, 1)

    def _apply_theme(self):
        """应用当前视图主题样式"""
        self.setStyleSheet(styles.main_qss(styles.theme_for(self.view_key)))

    def set_view(self, view_key: str):
        """切换视图（用于左下角 streak box 触发刷新时也调用）"""
        self.view_key = view_key
        theme = styles.theme_for(view_key)
        self._title = theme["label"]
        self.title_label.setText(self._title)
        self._subtitle = self._default_subtitle()
        self.subtitle_label.setText(self._subtitle)
        self._apply_theme()

    def set_tasks(self, tasks: List[Task]):
        self._tasks = list(tasks)
        self._rebuild()

    def _clear_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

    # ============ V3.0 多选 + 批量操作 ============
    def _make_batch_btn(self, text: str, danger: bool = False) -> "QPushButton":
        """V3.0 构造批量操作按钮"""
        b = QPushButton(text)
        b.setObjectName("BatchBtnDanger" if danger else "BatchBtn")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def _on_multi_toggle(self, checked: bool):
        """V3.0 多选模式 toggle"""
        self._multi_mode = bool(checked)
        self._selected_ids.clear()
        # 切换工具栏显示
        self.batch_toolbar.setVisible(bool(checked))
        self.btn_add.setVisible(not bool(checked))
        # 切换按钮文字
        if checked:
            self.btn_multi.setText("✖ 退出多选")
        else:
            self.btn_multi.setText("☑️  多选")
        # 把所有 card 设为对应模式
        for card in getattr(self, "_card_by_id", {}).values():
            card.set_multi_mode(bool(checked), False)
        self._update_batch_count()

    def _on_selection_toggled(self, task_id: str, selected: bool):
        """V3.0 单个 card checkbox 切换时更新选中集合 + 工具栏计数"""
        if selected:
            self._selected_ids.add(task_id)
        else:
            self._selected_ids.discard(task_id)
        self._update_batch_count()

    def _select_all(self):
        """V3.0 全选/反选当前视图所有任务"""
        if not self._card_by_id:
            return
        all_ids = set(self._card_by_id.keys())
        if self._selected_ids == all_ids:
            # 全取消
            self._selected_ids.clear()
            for tid, card in self._card_by_id.items():
                card.set_selected(False)
        else:
            # 全选
            self._selected_ids = set(all_ids)
            for tid, card in self._card_by_id.items():
                card.set_selected(True)
        self._update_batch_count()

    def _update_batch_count(self):
        """V3.0 更新工具栏已选数量 + 按钮可用状态"""
        n = len(self._selected_ids)
        self.batch_count_label.setText(f"已选 {n} 项")
        enabled = n > 0
        for b in (self.btn_batch_complete, self.btn_batch_tag,
                  self.btn_batch_priority, self.btn_batch_duplicate,
                  self.btn_batch_delete):
            b.setEnabled(enabled)

    def _on_batch_complete(self):
        if self._selected_ids:
            self.batch_complete.emit(list(self._selected_ids))

    def _on_batch_delete(self):
        if not self._selected_ids:
            return
        n = len(self._selected_ids)
        ans = QMessageBox.question(
            self, "确认删除",
            f"确认删除已选的 {n} 个任务？\n此操作无法撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.batch_delete.emit(list(self._selected_ids))

    def _on_batch_tag(self):
        """V3.0 弹标签输入对话框,然后发 batch_add_tag 信号"""
        if not self._selected_ids:
            return
        from .batch_tag_dialog import BatchTagDialog
        dlg = BatchTagDialog(self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            tag_text = dlg.tag_text()
            if tag_text:
                self.batch_add_tag.emit(list(self._selected_ids), tag_text)

    def _on_batch_priority(self):
        """V3.0 弹优先级下拉框,然后发 batch_set_priority 信号"""
        if not self._selected_ids:
            return
        from .batch_priority_dialog import BatchPriorityDialog
        dlg = BatchPriorityDialog(self)
        if dlg.exec() == dlg.DialogCode.Accepted:
            prio = dlg.priority_value()
            self.batch_set_priority.emit(list(self._selected_ids), prio)

    def _on_batch_duplicate(self):
        if self._selected_ids:
            self.batch_duplicate.emit(list(self._selected_ids))

    def _on_batch_clear(self):
        """V3.0 取消所有选择(不退出多选模式)"""
        for tid, card in self._card_by_id.items():
            card.set_selected(False)
        self._selected_ids.clear()
        self._update_batch_count()

    def exit_multi_mode(self):
        """V3.0 强制退出多选模式(由 main_window 在切视图或 Esc 时调用)"""
        if not self._multi_mode:
            return
        self.btn_multi.setChecked(False)
        self._on_multi_toggle(False)

    def is_multi_mode(self) -> bool:
        return self._multi_mode

    def selected_ids(self):
        return set(self._selected_ids)

    def _on_card_destroyed(self, task_id: str):
        """V3.0 card 被销毁时从选中集合里清理(保护 view 自身已销毁的情况)"""
        try:
            self._selected_ids.discard(task_id)
            # 检查 view 是否还活着(防止 destroyed 信号链触发时访问已 delete 的 widget)
            if self.batch_count_label is not None:
                self._update_batch_count()
        except RuntimeError:
            pass
        except Exception:
            pass

    def _sort_key_active(self, t: Task):
        """
        日/周/月/全部 排序(V2.7 加优先级):
          1) 已完成/提前完成的排在最后
          2) 未完成按"优先级"分组,然后按"紧急度正方向"：已过期 > 临近 > 普通
          3) 同优先级 + 同紧急度按时间正方向(早到期的先)
        """
        st = t.get_status()
        if st in (COMPLETED, EARLY):
            # 已完成:按完成时间倒序(最近完成的在前)
            done = t.get_completed()
            return (1, done or datetime.max)
        # 未完成:按紧急度(数字越大越紧急)
        if st == OVERDUE:
            urgency = 3
        elif t.is_imminent():
            urgency = 2
        else:
            urgency = 1
        # V2.7:优先级权重(0~3) → 4,3,2,1 排序(负 priority 让大值排前面)
        prio_weight = -int(getattr(t, "priority", 0) or 0)
        due = t.get_due() or datetime.max
        return (0, -urgency, prio_weight, due)  # urgency 大的 + priority 大的 排前面

    def _sort_key_done(self, t: Task):
        """
        已完成视图排序：按完成时间倒序（最近完成的在最上面）
        """
        done = t.get_completed() or datetime.min
        return -done.timestamp()  # 倒序

    def _rebuild(self):
        self._clear_cards()
        if not self._tasks:
            text = "🎉  当前没有任务，点击右上角 “新建任务” 开始安排"
            if self.view_key == "done":
                text = "🌱 还没有完成过任务，先去做一个吧！"
            empty = QLabel(text)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #607D8B; font-size: 16px; padding: 60px 20px;")
            self.cards_layout.addWidget(empty)
            self.cards_layout.addStretch(1)
            return

        # 排序
        if self.view_key == "done":
            sorted_tasks = sorted(self._tasks, key=self._sort_key_done)
        else:
            sorted_tasks = sorted(self._tasks, key=self._sort_key_active)

        # V2.13 维护 task_id -> card 映射(给 highlight_task 用)
        self._card_by_id: dict = {}
        for i, t in enumerate(sorted_tasks, 1):
            card = TaskCard(t, i, self.view_key, self.scroll_content)
            card.completed_clicked.connect(self.completed.emit)
            card.delete_clicked.connect(self.deleted.emit)
            card.edit_clicked.connect(self.edit_requested.emit)
            card.reschedule_clicked.connect(self.reschedule.emit)
            card.duplicate_clicked.connect(self.duplicate.emit)  # V2.15
            card.move_up_clicked.connect(self.move_up.emit)     # V2.16
            card.move_down_clicked.connect(self.move_down.emit) # V2.16
            # V3.0 多选模式:checkbox 切换信号
            card.selection_toggled.connect(self._on_selection_toggled)
            card.destroyed.connect(lambda _=None, tid=t.id: self._on_card_destroyed(tid))
            # V3.0 进入多选模式时已有的卡片要同步
            card.set_multi_mode(self._multi_mode, t.id in self._selected_ids)
            self.cards_layout.addWidget(card)
            self._card_by_id[t.id] = card

        self.cards_layout.addStretch(1)
        self._update_batch_count()

    def highlight_task(self, task_id: str, duration_ms: int = 3000):
        """V2.13 滚动到 + 高亮指定 task_id 的卡片,持续 duration_ms 毫秒后撤掉高亮"""
        if not hasattr(self, "_card_by_id"):
            return
        card = self._card_by_id.get(task_id)
        if card is None:
            return
        # 滚动
        self.scroll.ensureWidgetVisible(card, 50, 50)
        # 高亮 + 定时撤掉
        card.set_highlighted(True)
        # 取消前一个 timer(如果还有)
        if hasattr(self, "_highlight_timer") and self._highlight_timer is not None:
            try:
                self._highlight_timer.stop()
            except Exception:
                pass
        from PySide6.QtCore import QTimer
        self._highlight_timer = QTimer(self)
        self._highlight_timer.setSingleShot(True)
        self._highlight_timer.timeout.connect(lambda: card.set_highlighted(False))
        self._highlight_timer.start(duration_ms)

    def refresh(self):
        """外部数据变更后，刷新所有卡片（重新排序 + 重算状态）"""
        self._rebuild()

    def _on_print(self):
        """生成 HTML 打印文件，弹浏览器给用户打印"""
        view_titles = {
            "day": "日计划", "week": "周计划", "month": "月计划",
        }
        default_name = f"DayPlan_{view_titles.get(self.view_key, self.view_key)}_{datetime.now().strftime('%Y%m%d')}.html"
        # 默认保存到桌面
        from pathlib import Path
        desktop = Path(os.path.expanduser("~")) / "Desktop"
        default_path = str(desktop / default_name) if desktop.exists() else default_name

        path, _ = QFileDialog.getSaveFileName(
            self, "保存为打印文件",
            default_path,
            "HTML 文件 (*.html);;所有文件 (*)",
        )
        if not path:
            return
        try:
            theme = styles.theme_for(self.view_key)
            html = render_print_html(self.view_key, self._tasks, theme)
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
        except Exception as e:
            QMessageBox.critical(self, "生成失败", f"无法生成打印文件：{e}")
            return

        ans = QMessageBox.question(
            self, "已生成",
            f"打印文件已保存到：\n{path}\n\n是否打开浏览器进行打印？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if ans == QMessageBox.StandardButton.Yes:
            try:
                webbrowser.open(f"file:///{path.replace(os.sep, '/')}")
            except Exception as e:
                QMessageBox.warning(self, "打开失败", f"无法打开浏览器：{e}\n请手动打开文件。")
