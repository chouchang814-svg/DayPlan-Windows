"""V2.10 任务搜索对话框 - Ctrl+F 弹出"""
from typing import List
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QFrame
)

from ..models import Task, COMPLETED, EARLY, OVERDUE, PENDING


class SearchDialog(QDialog):
    """
    V2.10 任务搜索:
    - 顶部 QLineEdit 输入(标题/描述/标签/分类)
    - 中部 QListWidget 实时显示匹配结果
    - 双击/Enter 跳转
    - Esc 关闭
    """
    task_selected = Signal(str)  # 任务 id
    add_requested = Signal()     # 没结果时点 "新建"

    def __init__(self, tasks: List[Task], parent=None):
        super().__init__(parent)
        self.setObjectName("SearchDialog")
        self.setWindowTitle("🔍 搜索任务")
        self.setMinimumSize(560, 460)
        self.setModal(True)
        self._tasks = list(tasks)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # 标题
        title = QLabel("🔍 搜索任务")
        title.setFont(QFont("Microsoft YaHei", 14, QFont.Weight.Bold))
        layout.addWidget(title)

        tip = QLabel("💡 支持搜索标题、描述、标签（如 #工作）、分类。空查询显示全部。")
        tip.setStyleSheet("color: #607D8B; font-size: 11px;")
        tip.setWordWrap(True)
        layout.addWidget(tip)

        # 输入框
        self.edit_search = QLineEdit()
        self.edit_search.setPlaceholderText("输入关键词...")
        self.edit_search.setMinimumHeight(36)
        self.edit_search.setFont(QFont("Microsoft YaHei", 13))
        self.edit_search.textChanged.connect(self._refresh)
        self.edit_search.returnPressed.connect(self._on_enter)
        layout.addWidget(self.edit_search)

        # 状态过滤
        filter_row = QHBoxLayout()
        filter_row.setSpacing(6)
        lbl = QLabel("状态:")
        lbl.setStyleSheet("color: #455A64; font-size: 11px; font-weight: 700;")
        filter_row.addWidget(lbl)
        self.filter_btns: list[QPushButton] = []
        for value, label in [
            ("all", "全部"),
            ("active", "未完成"),
            ("overdue", "已过期"),
            ("done", "已完成"),
        ]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setChecked(value == "active")  # 默认只看未完成
            btn.setProperty("filter_value", value)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(26)
            btn.setStyleSheet(self._filter_btn_style(btn.isChecked()))
            btn.clicked.connect(lambda _checked=False, v=value: self._on_filter_changed(v))
            filter_row.addWidget(btn)
            self.filter_btns.append(btn)
        filter_row.addStretch(1)
        self.lbl_count = QLabel("0 项")
        self.lbl_count.setStyleSheet("color: #455A64; font-size: 11px; font-weight: 700;")
        filter_row.addWidget(self.lbl_count)
        layout.addLayout(filter_row)

        # 结果列表
        self.list_widget = QListWidget()
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.itemActivated.connect(self._on_item_activated)
        self.list_widget.itemDoubleClicked.connect(self._on_item_activated)
        self.list_widget.setStyleSheet("""
            QListWidget {
                border: 1px solid #CFD8DC;
                border-radius: 8px;
                background: white;
                font-size: 13px;
            }
            QListWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #ECEFF1;
            }
            QListWidget::item:selected {
                background: #FFE0B2;
                color: #3E2723;
            }
            QListWidget::item:hover {
                background: #FFF3E0;
            }
        """)
        layout.addWidget(self.list_widget, 1)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_new = QPushButton("➕  新建此任务")
        self.btn_new.setObjectName("PrimaryBtn")
        self.btn_new.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_new.clicked.connect(self.add_requested.emit)
        btn_row.addWidget(self.btn_new)

        btn_row.addStretch(1)

        tip2 = QLabel("💡 双击或按 Enter 跳转到该任务")
        tip2.setStyleSheet("color: #78909C; font-size: 11px;")
        btn_row.addWidget(tip2)

        btn_cancel = QPushButton("关闭")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        layout.addLayout(btn_row)

        # 初始填充
        self._refresh()
        # 焦点
        self.edit_search.setFocus()

    def _filter_btn_style(self, checked: bool) -> str:
        if checked:
            return (
                "QPushButton { background: #FF8A65; color: white; "
                "border: 1.5px solid #D84315; border-radius: 12px; "
                "padding: 2px 10px; font-weight: 700; }"
                "QPushButton:hover { background: #FFAB91; }"
            )
        return (
            "QPushButton { background: white; color: #455A64; "
            "border: 1.5px solid #CFD8DC; border-radius: 12px; "
            "padding: 2px 10px; font-weight: 600; }"
            "QPushButton:hover { border: 1.5px solid #FF8A65; }"
        )

    def _on_filter_changed(self, value: str):
        # 互斥
        for btn in self.filter_btns:
            v = btn.property("filter_value")
            btn.setChecked(v == value)
            btn.setStyleSheet(self._filter_btn_style(v == value))
        self._refresh()

    def _current_filter(self) -> str:
        for btn in self.filter_btns:
            if btn.isChecked():
                return btn.property("filter_value")
        return "all"

    def _refresh(self):
        self.list_widget.clear()
        query = self.edit_search.text().strip().lower()
        filter_value = self._current_filter()

        results: List[Task] = []
        for t in self._tasks:
            # 状态过滤
            if filter_value == "active" and t.get_status() in (COMPLETED, EARLY):
                continue
            if filter_value == "overdue" and t.get_status() != OVERDUE:
                continue
            if filter_value == "done" and t.get_status() not in (COMPLETED, EARLY):
                continue
            # 文本过滤
            if query:
                haystacks = [
                    t.title.lower(),
                    t.description.lower(),
                    t.category.lower(),
                    " ".join(t.tags).lower() if t.tags else "",
                ]
                if not any(query in h for h in haystacks):
                    continue
            results.append(t)

        # 排序:未完成在前(优先级高 → 低),完成在后
        def key(t: Task):
            st = t.get_status()
            if st in (COMPLETED, EARLY):
                done_t = -(t.get_completed().timestamp() if t.get_completed() else 0)
                return (1, done_t)
            prio = -(t.priority or 0)
            return (0, prio, t.get_due() or __import__("datetime").datetime.max)
        results.sort(key=key)

        for t in results:
            self._add_item(t)
        self.lbl_count.setText(f"{len(results)} 项")

    def _add_item(self, t: Task):
        """添加一条结果到列表"""
        st = t.get_status()
        # 状态图标
        if st == OVERDUE:
            icon = "⚠️"
        elif st == COMPLETED:
            icon = "✅"
        elif st == EARLY:
            icon = "🎁"
        else:
            icon = "📌"
        # 优先级徽章
        prio_badge = {3: "🟥", 2: "🟧", 1: "🟦"}.get(t.priority, "")
        # 截止
        due = t.get_due()
        due_str = f"  ⏰ {due.strftime('%m-%d %H:%M')}" if due else ""
        # 标签
        tags_str = f"  {t.tags_str()}" if t.tags else ""
        # 标题(已完成的加删除线)
        if st in (COMPLETED, EARLY):
            title_html = f"<s>{t.title}</s>"
        else:
            title_html = t.title
        # 分类
        cat = f"  [{t.category}]" if t.category else ""

        text = f"{icon} {prio_badge} {title_html}{cat}{due_str}{tags_str}"
        item = QListWidgetItem(text)
        item.setData(Qt.ItemDataRole.UserRole, t.id)
        # 字体
        f = QFont("Microsoft YaHei", 12)
        item.setFont(f)
        self.list_widget.addItem(item)

    def _on_enter(self):
        """回车跳到第一个"""
        item = self.list_widget.currentItem()
        if not item and self.list_widget.count() > 0:
            item = self.list_widget.item(0)
        if item:
            self._on_item_activated(item)

    def _on_item_activated(self, item: QListWidgetItem):
        task_id = item.data(Qt.ItemDataRole.UserRole)
        if task_id:
            self.task_selected.emit(task_id)
            self.accept()

    def set_tasks(self, tasks: List[Task]):
        """外部更新任务列表(主程序可能新加了任务)"""
        self._tasks = list(tasks)
        self._refresh()
