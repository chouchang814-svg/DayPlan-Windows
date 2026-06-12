"""V2.6 完成情况视图 - 拆"已完成"和"已过期"两区"""
from typing import List
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QSizePolicy
)

from ..models import Task, COMPLETED, EARLY, OVERDUE
from ..widgets.task_card import TaskCard
from .base_view import BaseView


class DoneView(BaseView):
    """
    V2.6 完成情况:
    - 上半区:✅ 已完成 + 提前完成(任务做完)
    - 下半区:⚠️ 已过期(任务过期未完成,可在这里补救完成 / 删除)
    """

    def __init__(self, parent=None):
        super().__init__("done", parent)
        # V2.6:改默认副标题
        self.subtitle_label.setText(
            "✨ 历史记录 · 已完成的任务在这里归档,过期未完成的可以补救或删除"
        )
        # V2.6:不加打印按钮(完成情况不需要打印)
        if hasattr(self, "btn_print"):
            self.btn_print.setVisible(False)
        # V2.6:在卡片列表上方加一个分组容器(在 scroll_content 里)
        self._build_done_layout()

    def _build_done_layout(self):
        """在 BaseView 已有 cards_layout 上,加 2 个分组标题 label"""
        # 占用位置:把 cards_layout 的第一个 stretch 前的 2 个标题 label
        # V2.6:两个分组 label(已完成 / 已过期)+ 分隔线
        # 用占位 widget 实现(BaseView 的 cards_layout 是 QVBoxLayout)
        # 把 stretch 移到最末,前面加 label
        # 1) 已完成组标题
        self.lbl_done_title = QLabel()
        self.lbl_done_title.setObjectName("DoneGroupTitle")
        self.lbl_done_title.setVisible(False)  # 初始隐藏,有数据时显示
        # 2) 已完成组列表 host
        self.done_host = QWidget()
        self.done_host.setObjectName("DoneGroup")
        self.done_layout = QVBoxLayout(self.done_host)
        self.done_layout.setContentsMargins(0, 0, 0, 0)
        self.done_layout.setSpacing(10)
        # 3) 分隔线
        self.sep_overdue = QFrame()
        self.sep_overdue.setFrameShape(QFrame.Shape.HLine)
        self.sep_overdue.setObjectName("DoneSeparator")
        self.sep_overdue.setFixedHeight(1)
        self.sep_overdue.setVisible(False)
        # 4) 已过期组标题
        self.lbl_overdue_title = QLabel()
        self.lbl_overdue_title.setObjectName("OverdueGroupTitle")
        self.lbl_overdue_title.setVisible(False)
        # 5) 已过期组列表 host
        self.overdue_host = QWidget()
        self.overdue_host.setObjectName("OverdueGroup")
        self.overdue_layout = QVBoxLayout(self.overdue_host)
        self.overdue_layout.setContentsMargins(0, 0, 0, 0)
        self.overdue_layout.setSpacing(10)
        # 不在 cards_layout 加东西(改用 main_layout 自己)
        # 因为 BaseView 的 cards_layout 是 scroll_content 的布局,我们直接在
        # scroll_content 外面套一层?太复杂。改用更简单的方案:
        # 重写 _rebuild,不用 cards_layout
        # 标记:让 _rebuild 走我们自己的版本
        self._use_custom_layout = True

    def _rebuild(self):
        """V2.6 重写:分组显示"""
        # 清空 3 个容器
        for layout in (self.done_layout, self.overdue_layout):
            while layout.count():
                it = layout.takeAt(0)
                w = it.widget()
                if w:
                    w.setParent(None)
                    w.deleteLater()

        # BaseView 原来的 _rebuild 先调(让它的 cards_layout 走空逻辑)
        # 但我们已经重写,所以自己控制整个 cards_layout
        # 清空 cards_layout
        while self.cards_layout.count():
            it = self.cards_layout.takeAt(0)
            w = it.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

        if not self._tasks:
            # 没数据时显示空提示
            empty = QLabel("🌱 还没有任何记录,先去做一个任务吧!")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #607D8B; font-size: 16px; padding: 60px 20px;")
            self.cards_layout.addWidget(empty)
            self.cards_layout.addStretch(1)
            return

        # 分两组
        done_list: List[Task] = []
        overdue_list: List[Task] = []
        for t in self._tasks:
            if t.get_status() in (COMPLETED, EARLY):
                done_list.append(t)
            elif t.get_status() == OVERDUE:
                overdue_list.append(t)
            # 其他(PENDING / 模板 / 实例)理论上不会出现在 done 视图,跳过

        # 按完成时间倒序(已完成)
        done_list.sort(key=lambda t: -(t.get_completed().timestamp() if t.get_completed() else 0))
        # 按过期时间正序(过期久的先)
        overdue_list.sort(key=lambda t: t.get_due() or datetime_min())

        # 1) 已完成组
        if done_list:
            title = QLabel(f"✅  已完成  ({len(done_list)} 项)")
            title.setObjectName("DoneGroupTitle")
            title.setStyleSheet(
                "color: #1B5E20; font-size: 14px; font-weight: 800; "
                "background: transparent; padding: 8px 4px 4px 4px; "
                "letter-spacing: 1px;"
            )
            self.cards_layout.addWidget(title)
            for i, t in enumerate(done_list, 1):
                card = TaskCard(t, i, self.view_key, self.scroll_content)
                card.completed_clicked.connect(self.completed.emit)
                card.delete_clicked.connect(self.deleted.emit)
                card.edit_clicked.connect(self.edit_requested.emit)
                card.reschedule_clicked.connect(self.reschedule.emit)
                self.cards_layout.addWidget(card)

        # 2) 分隔线
        if done_list and overdue_list:
            sep = QFrame()
            sep.setFrameShape(QFrame.Shape.HLine)
            sep.setObjectName("DoneSeparator")
            sep.setStyleSheet("color: #ECEFF1; background: #ECEFF1; max-height: 1px;")
            sep.setFixedHeight(1)
            self.cards_layout.addSpacing(8)
            self.cards_layout.addWidget(sep)
            self.cards_layout.addSpacing(8)

        # 3) 已过期组
        if overdue_list:
            title = QLabel(f"⚠️  已过期  ({len(overdue_list)} 项 · 可补完成或删除)")
            title.setObjectName("OverdueGroupTitle")
            title.setStyleSheet(
                "color: #B71C1C; font-size: 14px; font-weight: 800; "
                "background: transparent; padding: 8px 4px 4px 4px; "
                "letter-spacing: 1px;"
            )
            self.cards_layout.addWidget(title)
            tip = QLabel(
                '💡 在这里可以「补完成」(标记为已完成)或「删除」清理掉,'
                '未完成项计数才会清零'
            )
            tip.setObjectName("OverdueTip")
            tip.setStyleSheet(
                "color: #5D4037; font-size: 11px; font-weight: 600; "
                "background: #FFF3E0; padding: 6px 10px; "
                "border-left: 3px solid #FF6E40; border-radius: 4px; "
                "margin: 0 4px 6px 4px;"
            )
            tip.setWordWrap(True)
            self.cards_layout.addWidget(tip)
            for i, t in enumerate(overdue_list, 1):
                card = TaskCard(t, i, self.view_key, self.scroll_content)
                card.completed_clicked.connect(self.completed.emit)
                card.delete_clicked.connect(self.deleted.emit)
                card.edit_clicked.connect(self.edit_requested.emit)
                card.reschedule_clicked.connect(self.reschedule.emit)
                self.cards_layout.addWidget(card)

        # 都没(异常情况)
        if not done_list and not overdue_list:
            empty = QLabel("🌱 还没有任何记录,先去做一个任务吧!")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #607D8B; font-size: 16px; padding: 60px 20px;")
            self.cards_layout.addWidget(empty)

        self.cards_layout.addStretch(1)


def datetime_min():
    """返回一个最小 datetime,用于排序过期任务时让没时间的排最后"""
    from datetime import datetime
    return datetime.min
