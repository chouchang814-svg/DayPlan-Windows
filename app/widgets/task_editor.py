"""任务编辑对话框 - V2.0 加重复规则,V2.7 加优先级 + 标签"""
from datetime import datetime, timedelta, date
from PySide6.QtCore import Qt, QDate
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QTextEdit,
    QComboBox, QDateTimeEdit, QSpinBox, QPushButton, QFormLayout, QMessageBox,
    QDateEdit, QCheckBox, QWidget, QFrame, QRadioButton, QButtonGroup
)

from ..models import Task
from ..repeat_generator import parse_repeat_rule


CATEGORIES = ["工作", "学习", "生活", "健康", "默认"]


# 重复类型的中文标签
REPEAT_LABELS = [
    ("", "不重复"),
    ("daily", "每天"),
    ("weekly", "每周（自定义星期几）"),
    ("monthly", "每月（自定义几号）"),
]

WEEKDAY_LABELS = [
    (1, "一"), (2, "二"), (3, "三"), (4, "四"),
    (5, "五"), (6, "六"), (7, "日"),
]

# V2.7 baseline 优先级选项(value, label, color)— 配色:低=蓝/中=浅绿/高=橙
PRIORITY_OPTIONS = [
    (1, "低",   "#1976D2"),
    (2, "中",   "#66BB6A"),
    (3, "高",   "#EF6C00"),
]


class TaskEditor(QDialog):
    """添加/编辑任务 - V2.0 加重复规则"""
    def __init__(self, task: Task | None = None, parent=None):
        super().__init__(parent)
        self.setObjectName("TaskEditor")
        self.setWindowTitle("添加任务" if task is None else "编辑任务")
        self.setModal(True)
        self.setMinimumWidth(460)
        self.task = task or Task()

        # V2.0：避免编辑"重复实例"时把模板改坏了
        if self.task.is_repeat_instance():
            # 实例的标题/时间编辑只影响这一条，但不能再设置重复规则
            self._editing_instance = True
        else:
            self._editing_instance = False

        self._build_ui()
        if task:
            self._load_task(task)

        # 初始化时根据 repeat_rule 更新子选项可见性
        self._on_repeat_type_changed(self.combo_repeat_type.currentText())

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("📝 任务详情")
        title.setObjectName("EditorTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.edit_title = QLineEdit()
        self.edit_title.setPlaceholderText("比如：完成项目方案")
        form.addRow("标题 *", self.edit_title)

        self.combo_category = QComboBox()
        self.combo_category.setEditable(True)
        self.combo_category.addItems(CATEGORIES)
        form.addRow("分类", self.combo_category)

        # ===== V2.7 baseline 优先级(纯文字 + 颜色,不要 radio 圆点)=====
        priority_row = QWidget()
        pr_layout = QHBoxLayout(priority_row)
        pr_layout.setContentsMargins(0, 0, 0, 0)
        pr_layout.setSpacing(10)
        self.priority_group = QButtonGroup(self)
        self.priority_radios: list[QRadioButton] = []
        for value, label, color in PRIORITY_OPTIONS:
            # V2.7 baseline: 用 QPushButton (checkable) 替代 QRadioButton
            # 取消 radio indicator,只在文字前加颜色方块
            rb = QPushButton(f"  {label}")
            rb.setCheckable(True)
            rb.setCursor(Qt.CursorShape.PointingHandCursor)
            rb.setProperty("priority_value", value)
            rb.setFixedHeight(30)
            rb.setMinimumWidth(72)
            # 颜色方块 + 文字(unselected: 灰边白底 / selected: 实色填充)
            rb.setStyleSheet(
                f"QPushButton {{"
                f"  font-size: 13px; font-weight: 700;"
                f"  color: {color};"
                f"  background: white;"
                f"  border: 2px solid {color};"
                f"  border-radius: 6px;"
                f"  padding: 0 14px 0 24px;"
                f"  text-align: center;"
                f"}}"
                f"QPushButton:hover {{"
                f"  background: {color}20;"  # 20 hex = 12% 透明
                f"}}"
                f"QPushButton:checked {{"
                f"  color: white;"
                f"  background: {color};"
                f"  border: 2px solid {color};"
                f"}}"
                f"QPushButton:checked:hover {{"
                f"  background: {color};"
                f"  filter: brightness(0.9);"
                f"}}"
            )
            self.priority_group.addButton(rb)
            self.priority_radios.append(rb)
            pr_layout.addWidget(rb)
        pr_layout.addStretch(1)
        # V2.7 baseline: 默认选"低"（不再有"无"）
        self.priority_radios[0].setChecked(True)
        form.addRow("优先级", priority_row)

        # ===== V2.7 标签 =====
        self.edit_tags = QLineEdit()
        self.edit_tags.setPlaceholderText("用空格/逗号分隔,例如:工作, 学习, 重要")
        tags_tip = QLabel("💡 标签会自动加 # 前缀,最多显示 8 个不同标签")
        tags_tip.setStyleSheet("color: #78909C; font-size: 11px; padding: 0 4px;")
        tags_container = QWidget()
        tc_layout = QVBoxLayout(tags_container)
        tc_layout.setContentsMargins(0, 0, 0, 0)
        tc_layout.setSpacing(2)
        tc_layout.addWidget(self.edit_tags)
        tc_layout.addWidget(tags_tip)
        form.addRow("🏷 标签", tags_container)

        self.dt_due = QDateTimeEdit()
        self.dt_due.setCalendarPopup(True)
        self.dt_due.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.dt_due.setDateTime(datetime.now() + timedelta(hours=1))
        form.addRow("截止时间", self.dt_due)

        self.spin_remind = QSpinBox()
        self.spin_remind.setRange(0, 1440)  # 0 = 不提醒
        self.spin_remind.setSuffix(" 分钟前")
        self.spin_remind.setValue(10)
        form.addRow("提前提醒", self.spin_remind)

        # ===== V2.0 重复规则 =====
        self.combo_repeat_type = QComboBox()
        for value, label in REPEAT_LABELS:
            self.combo_repeat_type.addItem(label, userData=value)
        self.combo_repeat_type.currentTextChanged.connect(self._on_repeat_type_changed)
        form.addRow("重复", self.combo_repeat_type)

        # 每周：星期几多选（默认隐藏）
        self.weekly_widget = QWidget()
        weekly_layout = QHBoxLayout(self.weekly_widget)
        weekly_layout.setContentsMargins(0, 0, 0, 0)
        weekly_layout.setSpacing(4)
        weekly_layout.addWidget(QLabel("  选星期:"))
        self.weekly_checks: list[QCheckBox] = []
        for wd_num, wd_label in WEEKDAY_LABELS:
            cb = QCheckBox(wd_label)
            cb.setProperty("wd_num", wd_num)
            weekly_layout.addWidget(cb)
            self.weekly_checks.append(cb)
        weekly_layout.addStretch(1)
        form.addRow("", self.weekly_widget)
        self.weekly_widget.setVisible(False)

        # 每月：几号多选（默认隐藏）
        self.monthly_widget = QWidget()
        monthly_layout = QHBoxLayout(self.monthly_widget)
        monthly_layout.setContentsMargins(0, 0, 0, 0)
        monthly_layout.setSpacing(4)
        monthly_layout.addWidget(QLabel("  选日期:"))
        self.monthly_checks: list[QCheckBox] = []
        for day in [1, 5, 10, 15, 20, 25, 30]:
            cb = QCheckBox(f"{day}号")
            cb.setProperty("day", day)
            monthly_layout.addWidget(cb)
            self.monthly_checks.append(cb)
        monthly_layout.addStretch(1)
        form.addRow("", self.monthly_widget)
        self.monthly_widget.setVisible(False)

        # 重复到：可选截止日
        self.dt_repeat_until = QDateEdit()
        self.dt_repeat_until.setCalendarPopup(True)
        self.dt_repeat_until.setDisplayFormat("yyyy-MM-dd")
        self.dt_repeat_until.setDate(date.today() + timedelta(days=90))
        self.dt_repeat_until.setSpecialValueText("  (不限制)")
        self.dt_repeat_until.setMinimumDate(self.dt_repeat_until.minimumDate())
        form.addRow("重复到", self.dt_repeat_until)

        # ===== 备注 =====
        self.edit_desc = QTextEdit()
        self.edit_desc.setPlaceholderText("可选，写点详细说明")
        self.edit_desc.setMaximumHeight(80)
        form.addRow("备注", self.edit_desc)

        # V2.0 实例提示
        if self._editing_instance:
            tip = QLabel("ℹ️ 这是一条重复任务实例。编辑后只影响这一条，不会改其他实例或模板。")
            tip.setStyleSheet("color: #1565C0; font-size: 11px; padding: 4px;")
            tip.setWordWrap(True)
            form.addRow("", tip)

        layout.addLayout(form)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self.btn_cancel)
        self.btn_save = QPushButton("💾 保存")
        self.btn_save.setObjectName("PrimaryBtn")
        self.btn_save.setDefault(True)
        self.btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

    def _on_repeat_type_changed(self, _text: str):
        """重复类型切换时，控制子选项可见性"""
        rtype = self.combo_repeat_type.currentData()
        self.weekly_widget.setVisible(rtype == "weekly")
        self.monthly_widget.setVisible(rtype == "monthly")
        # 重复到：选了任何重复类型才显示
        self.dt_repeat_until.parent().setVisible(rtype in ("daily", "weekly", "monthly"))

    def _load_task(self, t: Task):
        self.edit_title.setText(t.title)
        self.combo_category.setCurrentText(t.category)
        # V2.7 优先级
        for rb in self.priority_radios:
            if rb.property("priority_value") == t.priority:
                rb.setChecked(True)
                break
        # V2.7 标签(列表 → 空格分隔)
        if t.tags:
            self.edit_tags.setText(" ".join(t.tags))
        if t.due_at:
            try:
                dt = datetime.fromisoformat(t.due_at)
                self.dt_due.setDateTime(dt)
            except Exception:
                pass
        self.spin_remind.setValue(t.reminder_minutes)
        self.edit_desc.setPlainText(t.description)

        # 加载重复规则
        rtype, rparams = parse_repeat_rule(t.repeat_rule)
        for i in range(self.combo_repeat_type.count()):
            if self.combo_repeat_type.itemData(i) == rtype:
                self.combo_repeat_type.setCurrentIndex(i)
                break

        # 每周多选
        if rtype == "weekly":
            for cb in self.weekly_checks:
                cb.setChecked(cb.property("wd_num") in rparams)
        # 每月多选
        elif rtype == "monthly":
            for cb in self.monthly_checks:
                cb.setChecked(cb.property("day") in rparams)

        # 重复到
        if t.repeat_until:
            try:
                self.dt_repeat_until.setDate(datetime.fromisoformat(t.repeat_until).date())
            except Exception:
                pass

    def _build_repeat_rule(self) -> str:
        """根据 UI 状态生成 repeat_rule 字符串"""
        rtype = self.combo_repeat_type.currentData()
        if rtype == "daily":
            return "daily"
        if rtype == "weekly":
            days = sorted([cb.property("wd_num") for cb in self.weekly_checks if cb.isChecked()])
            if not days:
                return ""  # 没选星期 → 当作不重复
            return f"weekly:{','.join(str(d) for d in days)}"
        if rtype == "monthly":
            days = sorted([cb.property("day") for cb in self.monthly_checks if cb.isChecked()])
            if not days:
                return ""
            return f"monthly:{','.join(str(d) for d in days)}"
        return ""

    def _on_save(self):
        title = self.edit_title.text().strip()
        if not title:
            QMessageBox.warning(self, "提示", "请填写任务标题")
            return
        self.task.title = title
        self.task.category = self.combo_category.currentText().strip() or "默认"
        # V2.7 优先级
        for rb in self.priority_radios:
            if rb.isChecked():
                self.task.priority = int(rb.property("priority_value") or 0)
                break
        # V2.7 标签(从输入框解析)
        tags_text = self.edit_tags.text().strip()
        self.task.tags = self.task.parse_tags_input(tags_text) if hasattr(self.task, 'parse_tags_input') else []
        self.task.due_at = self.dt_due.dateTime().toPython().isoformat(timespec="seconds")
        self.task.reminder_minutes = self.spin_remind.value()
        self.task.description = self.edit_desc.toPlainText().strip()
        # 编辑老任务时，如果改动了时间，重置 notified
        self.task.notified = False

        # V2.0 重复规则：编辑实例时不改规则（实例不能改规则）
        if not self._editing_instance:
            self.task.repeat_rule = self._build_repeat_rule()
            # 重复到
            rtype = self.combo_repeat_type.currentData()
            if rtype in ("daily", "weekly", "monthly"):
                self.task.repeat_until = self.dt_repeat_until.date().toString("yyyy-MM-dd")
            else:
                self.task.repeat_until = ""

        self.accept()

    def get_task(self) -> Task:
        return self.task
