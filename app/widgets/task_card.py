"""任务卡片控件 - 新版设计"""
from datetime import datetime
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QFrame, QLabel, QHBoxLayout, QVBoxLayout, QPushButton,
    QSizePolicy, QSpacerItem, QWidget, QGraphicsDropShadowEffect,
    QMenu, QCheckBox
)

from ..models import Task
from .. import styles


# 表情图标（按状态）
STATUS_ICON = {
    "pending":   "📌",
    "imminent":  "🔥",
    "overdue":   "⏰",
    "completed": "✅",
    "early":     "🎉",
}


def urgency_label(task: Task) -> str:
    """计算临期标签文本。返回 '' 表示无标签。"""
    if task.completed_at:
        return ""
    days = task.days_until_due()
    if days is None:
        return ""
    if days < 0:
        overdue = -days
        if overdue == 1:
            return "⚠️ 已过期 1 天"
        return f"⚠️ 已过期 {overdue} 天"
    if days == 0:
        return "⏰ 今日到期"
    if days == 1:
        return "⏰ 明天到期"
    if days == 2:
        return "⏰ 2 天内"
    return ""


class TaskCard(QFrame):
    """任务卡片 - 主题色背景 + 状态色条 + 临期标签"""

    completed_clicked = Signal(str)   # task id
    edit_clicked = Signal(str)
    delete_clicked = Signal(str)
    reschedule_clicked = Signal(str)  # 仅过期任务显示"重设时间"
    duplicate_clicked = Signal(str)   # V2.15 右键"复制任务"
    move_up_clicked = Signal(str)     # V2.16 右键"↑ 上移"
    move_down_clicked = Signal(str)   # V2.16 右键"↓ 下移"
    selection_toggled = Signal(str, bool)  # V3.0 多选模式切换(task id, 选中状态)

    # V2.13 高亮属性名
    HIGHLIGHT_PROP = "highlighted"
    # V3.0 选中属性名
    SELECTED_PROP = "selected"

    def __init__(self, task: Task, number: int, view: str, parent=None):
        super().__init__(parent)
        self.task = task
        self.number = number
        self.view = view
        self.setObjectName("TaskCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setProperty(self.HIGHLIGHT_PROP, False)  # V2.13 默认不高亮
        self.setProperty(self.SELECTED_PROP, False)  # V3.0 默认未选中
        self._multi_mode = False                       # V3.0 多选模式
        self._checkbox = None                          # V3.0 多选 checkbox
        self._build_ui()
        self.refresh()

    def set_highlighted(self, on: bool):
        """V2.13 切换高亮(蓝色边框 + 浅蓝底),用于浮窗跳转定位"""
        self.setProperty(self.HIGHLIGHT_PROP, bool(on))
        # 触发 Qt 重新读取样式
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_multi_mode(self, on: bool, selected: bool = False):
        """V3.0 进入/退出多选模式;进入时显示 checkbox,显示/隐藏行内按钮"""
        self._multi_mode = bool(on)
        if self._checkbox is not None:
            self._checkbox.setVisible(bool(on))
            # 同步 checkbox 状态
            self._checkbox.setChecked(bool(selected))
            # 多选模式下隐藏行内操作按钮（避免误触）
            self._set_actions_visible(not on)
        self.setProperty(self.SELECTED_PROP, bool(selected))
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_selected(self, on: bool):
        """V3.0 设置选中状态(多选模式下用)
        只更新 card 的 Qt 属性 + 样式,不动 checkbox 真实状态(避免 PySide6 6.11 blockSignals 不生效的 bug)
        checkbox 状态在 _on_checkbox_toggled 路径里已经同步过
        """
        self.setProperty(self.SELECTED_PROP, bool(on))
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def is_selected(self) -> bool:
        return bool(self.property(self.SELECTED_PROP))

    def _set_actions_visible(self, on: bool):
        """V3.0 多选模式下隐藏行内完成/编辑/删除按钮(避免误触)"""
        for i in range(self.actions_row.count()):
            it = self.actions_row.itemAt(i)
            w = it.widget() if it else None
            if w is not None:
                w.setVisible(on)

    def _build_ui(self):
        # 3D 阴影
        try:
            from PySide6.QtGui import QColor
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(20)
            shadow.setOffset(0, 6)
            shadow.setColor(QColor(0, 0, 0, 38))
            self.setGraphicsEffect(shadow)
        except Exception:
            pass

        # 左侧 7px 优先级+状态色条(V2.7 加宽 + 支持优先级色) + 卡片容器
        self.outer = QHBoxLayout(self)
        self.outer.setContentsMargins(0, 6, 6, 6)
        self.outer.setSpacing(0)

        self.stripe = QFrame(self)
        self.stripe.setFixedWidth(7)  # V2.7:5 → 7,更明显
        self.stripe.setStyleSheet("background: transparent; border-radius: 3px;")
        self.outer.addWidget(self.stripe)

        # V3.0 多选模式 checkbox(默认隐藏,进入多选模式时显示)
        self._checkbox = QCheckBox(self)
        self._checkbox.setObjectName("CardMultiCheck")
        self._checkbox.setFixedWidth(28)
        self._checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checkbox.setVisible(False)
        self._checkbox.toggled.connect(self._on_checkbox_toggled)
        self.outer.addWidget(self._checkbox, 0, Qt.AlignmentFlag.AlignVCenter)

        self.body = QFrame(self)
        self.body.setObjectName("TaskCardBody")
        self.body.setStyleSheet("background: transparent;")
        self.outer.addWidget(self.body, 1)

        bl = QVBoxLayout(self.body)
        bl.setContentsMargins(10, 8, 8, 8)
        bl.setSpacing(4)

        # 第一行：编号 + 表情 + 优先级徽章 + 标题 + 临期标签 + 分类
        row1 = QHBoxLayout()
        row1.setSpacing(6)

        self.num_label = QLabel()
        self.num_label.setObjectName("CardNumber")
        row1.addWidget(self.num_label)

        self.icon_label = QLabel()
        self.icon_label.setFixedWidth(22)
        self.icon_label.setStyleSheet("background: transparent;")
        row1.addWidget(self.icon_label)

        # V3.0.1 优先级圆点 - 用 QFrame 自绘实心圆(不用 QLabel+字符,避免空心)
        self.priority_badge_label = QFrame()
        self.priority_badge_label.setObjectName("CardPriorityBadge")
        self.priority_badge_label.setFixedSize(16, 16)
        self.priority_badge_label.setVisible(False)
        row1.addWidget(self.priority_badge_label)

        self.title_label = QLabel()
        self.title_label.setObjectName("CardTitle")
        self.title_label.setWordWrap(True)
        row1.addWidget(self.title_label, 1)

        self.urgent_label = QLabel()
        self.urgent_label.setObjectName("CardUrgentTag")
        self.urgent_label.setVisible(False)
        row1.addWidget(self.urgent_label)

        self.category_label = QLabel()
        self.category_label.setObjectName("CardCategory")
        row1.addWidget(self.category_label)

        # V3.2.4 番茄专注时长徽章(显示"🎯 1.5h"等)
        self.focus_label = QLabel()
        self.focus_label.setObjectName("CardFocusBadge")
        self.focus_label.setStyleSheet("""
            QLabel#CardFocusBadge {
                background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
                    stop:0 #FF8A65, stop:1 #E64A19);
                color: white;
                font-size: 11px;
                font-weight: 700;
                padding: 2px 7px;
                border-radius: 8px;
            }
        """)
        self.focus_label.setVisible(False)
        self.focus_label.setToolTip("番茄累计专注时长")
        row1.addWidget(self.focus_label)

        bl.addLayout(row1)

        # V2.7 标签行(单独一行,标签用浅灰底 + # 前缀,徽章样式)
        self.tags_label = QLabel()
        self.tags_label.setObjectName("CardTags")
        self.tags_label.setWordWrap(True)
        self.tags_label.setVisible(False)
        bl.addWidget(self.tags_label)

        # 第二行：时间
        self.time_label = QLabel()
        self.time_label.setObjectName("CardTime")
        bl.addWidget(self.time_label)

        # V2.0 重复规则行（模板显示规则、实例显示来源）
        self.repeat_label = QLabel()
        self.repeat_label.setObjectName("CardRepeat")
        self.repeat_label.setVisible(False)
        bl.addWidget(self.repeat_label)

        # 第三行：描述（可选）
        self.desc_label = QLabel()
        self.desc_label.setObjectName("CardDesc")
        self.desc_label.setWordWrap(True)
        self.desc_label.setVisible(False)
        bl.addWidget(self.desc_label)

        # 第四行：徽章（已过期/提前完成/临近）
        self.badge_label = QLabel()
        self.badge_label.setObjectName("CardBadge")
        self.badge_label.setVisible(False)
        bl.addWidget(self.badge_label)

        # 第五行：操作按钮
        self.actions_row = QHBoxLayout()
        self.actions_row.setSpacing(4)
        bl.addLayout(self.actions_row)

    def _make_action_btn(self, text: str) -> QPushButton:
        b = QPushButton(text)
        b.setObjectName("CardAction")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def refresh(self):
        """根据当前任务状态和视图主题刷新卡片"""
        t = self.task
        status = t.get_status()
        is_imminent = t.is_imminent() and status == "pending"
        is_overdue = status == "overdue"
        is_early = status == "early"
        is_completed = status == "completed"

        # 主题(V2.8 暗色模式)
        from .. import theme_mode
        mode = theme_mode()
        theme = styles.theme_for(self.view, mode)
        # 状态色
        from ..styles import STATUS_STRIPE, URGENT_BG, URGENT_BG_DANGER

        # 状态 key（用于色条/徽章/边框）
        if is_overdue:
            state_key = "overdue"
        elif is_imminent:
            state_key = "imminent"
        else:
            state_key = status

        # 基础样式(V2.8 用 card_qss 函数 + mode)
        style = styles.card_qss(theme, mode)
        self.setStyleSheet(style)

        # 状态属性（用于边框特殊样式）
        self.setProperty("overdue", "true" if is_overdue else "false")
        self.setProperty("imminent", "true" if is_imminent else "false")
        # 重新触发样式
        self.style().unpolish(self)
        self.style().polish(self)

        # 左侧色条颜色(V2.7:优先级 > 状态)
        if t.priority and t.priority > 0:
            stripe_color = t.priority_color()
        else:
            stripe_color = STATUS_STRIPE[state_key]
        stripe_dark = QColor(stripe_color).darker(115).name()
        self.stripe.setStyleSheet(
            f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
            f"stop:0 {stripe_color}, stop:0.5 {stripe_color}, stop:1 {stripe_dark}); "
            f"border-radius: 3px;"
        )

        # 编号
        self.num_label.setText(f"#{self.number}")

        # 表情
        self.icon_label.setText(STATUS_ICON[state_key])

        # V3.0.1 优先级圆点 - QFrame 实心圆(无 border,纯色 background)
        if t.priority and t.priority > 0:
            color = t.priority_color()
            self.priority_badge_label.setStyleSheet(
                f"background-color: {color}; border: none; border-radius: 8px;"
            )
            self.priority_badge_label.setVisible(True)
        else:
            self.priority_badge_label.setVisible(False)

        # 标题
        if is_early:
            title_text = f"🎉 提前完成！{t.title}"
        elif is_overdue:
            title_text = t.title
        else:
            title_text = t.title
        self.title_label.setText(title_text)
        f = QFont()
        f.setBold(True)
        self.title_label.setFont(f)

        # V2.7 标签徽章(单独一行)
        ts = t.tags_str()
        if ts:
            # 把每个 tag 渲染成彩色徽章(Qt QLabel HTML 子集)
            tag_chips = []
            color_palette = ["#5E35B1", "#00897B", "#D81B60", "#3949AB",
                             "#7CB342", "#F4511E", "#8E24AA", "#0277BD"]
            for i, tag in enumerate(ts.split()):
                color = color_palette[i % len(color_palette)]
                # 简化 QLabel HTML(只支持部分 CSS,不要 box-shadow / text-shadow)
                tag_chips.append(
                    f'<span style="background-color:{color};color:white;'
                    f'padding:1px 8px;border-radius:8px;'
                    f'font-size:11px;font-weight:700;'
                    f'margin-right:4px;">{tag}</span>'
                )
            self.tags_label.setText(" ".join(tag_chips))
            # QLabel 自动识别 HTML(以 < 开头)
            self.tags_label.setVisible(True)
        else:
            self.tags_label.setVisible(False)

        # 临期标签
        ul = urgency_label(t)
        if ul and not is_completed:
            self.urgent_label.setText(ul)
            self.urgent_label.setVisible(True)
            # 颜色按紧急度
            if is_overdue or ul.startswith("⏰ 今日"):
                self.urgent_label.setStyleSheet(
                    f"color: white; background: {URGENT_BG_DANGER}; "
                    f"padding: 2px 7px; border-radius: 8px; font-size: 11px; font-weight: 700;"
                )
            else:
                self.urgent_label.setStyleSheet(
                    f"color: #212121; background: {URGENT_BG}; "
                    f"padding: 2px 7px; border-radius: 8px; font-size: 11px; font-weight: 700;"
                )
        else:
            self.urgent_label.setVisible(False)

        # 分类
        if t.category:
            self.category_label.setText(t.category)
            self.category_label.setVisible(True)
        else:
            self.category_label.setVisible(False)

        # V3.2.4 番茄专注时长徽章(有数据才显示)
        mins = t.focused_minutes
        if mins > 0:
            if mins >= 60:
                h = mins // 60
                m = mins % 60
                focus_text = f"🎯 {h}h{m}m" if m else f"🎯 {h}h"
            else:
                focus_text = f"🎯 {mins}min"
            self.focus_label.setText(focus_text)
            self.focus_label.setVisible(True)
        else:
            self.focus_label.setVisible(False)

        # 时间
        self.time_label.setText("🕐 " + t.time_str())

        # V2.0 重复规则标签
        if t.is_repeat_template():
            summary = t.repeat_summary()
            if summary:
                self.repeat_label.setText(summary)
                self.repeat_label.setStyleSheet(
                    "color: #1565C0; background: #E3F2FD; "
                    "padding: 2px 8px; border-radius: 8px; "
                    "font-size: 11px; font-weight: 700;"
                )
                self.repeat_label.setVisible(True)
            else:
                self.repeat_label.setVisible(False)
        elif t.is_repeat_instance():
            self.repeat_label.setText("🔁 循环任务（来自模板）")
            self.repeat_label.setStyleSheet(
                "color: #6A1B9A; background: #F3E5F5; "
                "padding: 2px 8px; border-radius: 8px; "
                "font-size: 11px; font-weight: 600;"
            )
            self.repeat_label.setVisible(True)
        else:
            self.repeat_label.setVisible(False)

        # 描述
        if t.description:
            self.desc_label.setText(t.description)
            self.desc_label.setVisible(True)
        else:
            self.desc_label.setVisible(False)

        # 徽章
        if is_overdue:
            self.badge_label.setText("⚠️ 已过期")
            self.badge_label.setStyleSheet(
                f"color: #B71C1C; background: #FFCDD2; "
                f"padding: 3px 9px; border-radius: 10px; font-size: 11px; font-weight: 700;"
            )
            self.badge_label.setVisible(True)
        elif is_early:
            self.badge_label.setText("🎁 提前完成")
            self.badge_label.setStyleSheet(
                f"color: #5D4037; background: {STATUS_STRIPE['early']}; "
                f"padding: 3px 9px; border-radius: 10px; font-size: 11px; font-weight: 700;"
            )
            self.badge_label.setVisible(True)
        elif is_imminent:
            self.badge_label.setText("🔥 临近")
            self.badge_label.setStyleSheet(
                f"color: #E65100; background: #FFE0B2; "
                f"padding: 3px 9px; border-radius: 10px; font-size: 11px; font-weight: 700;"
            )
            self.badge_label.setVisible(True)
        elif is_completed:
            self.badge_label.setText("✔ 已完成")
            self.badge_label.setStyleSheet(
                f"color: #1B5E20; background: #C8E6C9; "
                f"padding: 3px 9px; border-radius: 10px; font-size: 11px; font-weight: 700;"
            )
            self.badge_label.setVisible(True)
        else:
            self.badge_label.setVisible(False)

        # 操作按钮
        self._clear_actions()
        if is_overdue:
            # 超期任务：主推"重设时间"
            b = self._make_action_btn("🔄 重设时间")
            b.clicked.connect(lambda: self.reschedule_clicked.emit(t.id))
            self.actions_row.addWidget(b)
            self.actions_row.addStretch(1)
        if is_completed or is_early:
            b = self._make_action_btn("↩ 撤销完成")
            b.clicked.connect(lambda: self.completed_clicked.emit(t.id))
            self.actions_row.addWidget(b)
        else:
            b = self._make_action_btn("✓ 完成")
            b.clicked.connect(lambda: self.completed_clicked.emit(t.id))
            self.actions_row.addWidget(b)

        b = self._make_action_btn("✎ 编辑")
        b.clicked.connect(lambda: self.edit_clicked.emit(t.id))
        self.actions_row.addWidget(b)

        b = self._make_action_btn("🗑 删除")
        b.setStyleSheet(
            "background: rgba(183, 28, 28, 200); color: white; border: none; "
            "border-radius: 12px; padding: 4px 10px; font-size: 12px; font-weight: 600;"
        )
        b.clicked.connect(lambda: self.delete_clicked.emit(t.id))
        self.actions_row.addWidget(b)
        self.actions_row.addStretch(1)

        # V2.14 鼠标 hover 提示完整信息(等 1.5s 自动显示,移开消失)
        self._refresh_tooltip(t, is_overdue, is_completed, is_imminent, is_early)

    def _refresh_tooltip(self, t: Task, is_overdue: bool, is_completed: bool,
                          is_imminent: bool, is_early: bool):
        """V2.14 构造 hover tooltip(纯文本,等 1.5s 显示)"""
        lines = [f"📌 {t.title}"]
        # 描述
        if t.description:
            lines.append(f"   {t.description}")
        # 时间
        lines.append(f"🕐 {t.time_str()}")
        # 状态
        if is_overdue:
            lines.append("⚠️ 已过期")
        elif is_imminent:
            lines.append("🔥 临近到期")
        elif is_completed:
            lines.append("✔ 已完成")
        elif is_early:
            lines.append("🎁 提前完成")
        # 分类
        if t.category:
            lines.append(f"📂 分类: {t.category}")
        # 标签
        if t.tags:
            lines.append(f"🏷 标签: {' '.join(t.tags)}")
        # 优先级
        if t.priority and t.priority > 0:
            prio_name = {1: "低", 2: "中", 3: "高"}.get(t.priority, "")
            lines.append(f"⭐ 优先级: {prio_name}")
        # 重复
        if t.is_repeat_template():
            summary = t.repeat_summary()
            if summary:
                lines.append(f"🔁 重复: {summary}")
        elif t.is_repeat_instance():
            lines.append("🔁 循环任务(来自模板)")
        # 番茄数
        if t.pomodoro_count > 0:
            lines.append(f"🍅 番茄: {t.pomodoro_count} 个 · {t.pomodoro_total_minutes} 分钟")
        # 创建时间
        try:
            created = datetime.fromisoformat(t.created_at)
            lines.append(f"📅 创建于: {created.strftime('%Y-%m-%d %H:%M')}")
        except Exception:
            pass
        # 多行 tooltip(空行分隔)
        tooltip_text = "\n".join(lines)
        self.setToolTip(tooltip_text)
        # 设置显示延迟(默认 Qt 是 700ms,V2.14 加到 1500ms 避免误触)
        # PySide6 没有直接 setToolTipDuration / setToolTipShowDelay,
        # 但可以用 eventFilter 改 — V2.14 先用默认值,后续可调

    def _on_checkbox_toggled(self, checked: bool):
        """V3.0 checkbox 切换时同步 selected 属性 + 发信号"""
        self.setProperty(self.SELECTED_PROP, bool(checked))
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()
        self.selection_toggled.emit(self.task.id, bool(checked))

    def mousePressEvent(self, event):
        """V3.0 多选模式下单击切换选中;普通模式照旧(V2.15 走 contextMenuEvent)"""
        if self._multi_mode and event.button() == Qt.MouseButton.LeftButton:
            # 多选模式:单击切换 checkbox
            self._checkbox.setChecked(not self._checkbox.isChecked())
            event.accept()
            return
        super().mousePressEvent(event)

    def _clear_actions(self):
        while self.actions_row.count():
            it = self.actions_row.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()

    def contextMenuEvent(self, event):
        """V2.15 右键菜单:完成/编辑/重设时间(过期)/复制/删除"""
        menu = self._build_context_menu()
        menu.exec(event.globalPos())

    def _build_context_menu(self) -> "QMenu":
        """V2.15 构造右键菜单(暴露给测试用)"""
        from PySide6.QtCore import QPoint
        menu = QMenu(self)
        # 状态(完成/撤销)
        st = self.task.get_status()
        if st in ("completed", "early"):
            act_done = menu.addAction("↩ 撤销完成")
        else:
            act_done = menu.addAction("✓ 标记完成")
        act_done.triggered.connect(lambda: self.completed_clicked.emit(self.task.id))
        # 重设时间(仅过期任务)
        is_overdue = (st == "overdue")
        if is_overdue:
            act_reschedule = menu.addAction("🔄 重设时间")
            act_reschedule.triggered.connect(
                lambda: self.reschedule_clicked.emit(self.task.id))
        # 编辑
        act_edit = menu.addAction("✎ 编辑任务")
        act_edit.triggered.connect(lambda: self.edit_clicked.emit(self.task.id))
        menu.addSeparator()
        # V2.16 排序(上移/下移)
        act_up = menu.addAction("↑ 上移一格")
        act_up.triggered.connect(lambda: self.move_up_clicked.emit(self.task.id))
        act_down = menu.addAction("↓ 下移一格")
        act_down.triggered.connect(lambda: self.move_down_clicked.emit(self.task.id))
        menu.addSeparator()
        # 复制
        act_dup = menu.addAction("📋 复制任务")
        act_dup.triggered.connect(lambda: self.duplicate_clicked.emit(self.task.id))
        menu.addSeparator()
        # 删除
        act_del = menu.addAction("🗑 删除任务")
        act_del.triggered.connect(lambda: self.delete_clicked.emit(self.task.id))
        return menu
