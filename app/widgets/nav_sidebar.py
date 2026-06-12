"""左侧导航栏 - V2.2.0 加入底部操作按钮,V2.5 响应式,V2.6 全部响应式 + 改名"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QButtonGroup, QSizePolicy

from ..responsive import S, F


# V2.6:"已完成" → "完成情况"(含已完成 + 已过期);"全部项" → "全部计划"
NAV_ITEMS = [
    ("day",          "📅  日计划"),
    ("week",         "🗓  周计划"),
    ("month",        "📆  月计划"),
    ("calendar",     "🗓  日历视图"),
    ("all",          "🗂  全部计划"),
    ("done",         "✅  完成情况"),
    ("stats",        "📊  数据统计"),  # V3.0.6 9 饼图所在页
    ("templates",    "📋  我的模板"),  # V3.2.3 用户自定义模板
]


class NavSidebar(QFrame):
    view_changed = Signal(str)
    backup_requested = Signal()
    sync_requested = Signal()
    settings_requested = Signal()
    templates_requested = Signal()
    floating_requested = Signal()  # V2.9 桌面浮窗

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("NavSidebar")
        # V2.5/V2.6:小窗口可压到 200,大窗口 240
        # V2.7 baseline: 最小宽度加大到 200 防止 nav 文字被截断
        self.setMinimumWidth(200)
        self.setMaximumWidth(240)

        self._buttons: dict[str, QPushButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, S(4), 0, S(4))
        # V2.7 baseline: 收紧间距防止小窗时 nav 按钮挤在一起
        layout.setSpacing(2)

        # ===== 品牌:DayPlan logo(V2.6 全响应式 + V2.7 字号略小)=====
        brand = QLabel("DayPlan")
        brand.setObjectName("BrandLabel")
        brand.setFont(F(18, QFont.Weight.Black))
        # 颜色 + 间距用 S() 响应
        brand.setStyleSheet(
            "color: #E64A19; background: transparent; "
            f"padding: {S(4)}px {S(16)}px {S(0)}px {S(16)}px; "
            "letter-spacing: 2px;"
        )
        layout.addWidget(brand)

        sub = QLabel("让每一天都看得见")
        sub.setObjectName("BrandSubLabel")
        sub.setWordWrap(True)
        sub.setFont(F(10, QFont.Weight.Bold))
        sub.setStyleSheet(
            "color: #607D8B; background: transparent; "
            f"padding: 0 {S(16)}px {S(4)}px {S(16)}px; "
            "letter-spacing: 1px;"
        )
        layout.addWidget(sub)

        # ===== 视图按钮 =====
        # V3.0 原始:13pt 字号不缩放,setMinimumHeight(36) 让内容自适应
        nav_btn_font = QFont("Microsoft YaHei", 13, QFont.Weight.Bold)
        for key, label in NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFont(nav_btn_font)
            btn.setMinimumHeight(36)  # 改回 V3.0 原始
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.setMinimumWidth(180)
            btn.clicked.connect(lambda _checked=False, k=key: self.view_changed.emit(k))
            self._buttons[key] = btn
            self._group.addButton(btn)
            layout.addWidget(btn)

        # 中间留白
        layout.addStretch(1)

        # ===== V2.4 快捷操作区 =====
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setObjectName("NavSeparator")
        sep.setFixedHeight(1)
        layout.addSpacing(S(4))
        layout.addWidget(sep)
        layout.addSpacing(S(2))

        # 快捷按钮标题
        quick_title = QLabel("⚡ 快捷")
        quick_title.setFont(F(10, QFont.Weight.Black))
        quick_title.setStyleSheet(
            "color: #BF360C; background: transparent; "
            f"padding: {S(2)}px {S(16)}px {S(0)}px {S(16)}px; "
            "letter-spacing: 1px;"
        )
        layout.addWidget(quick_title)

        # V3.2.5 横排 2 个图标按钮(省垂直空间,让日/周/月/...都能展开)
        quick_row = QHBoxLayout()
        quick_row.setSpacing(6)
        quick_row.setContentsMargins(0, 0, 0, 0)

        # 模板库(V2.4) — 横向并排图标按钮 1
        self.btn_templates = QPushButton("📋\n模板库")
        self.btn_templates.setObjectName("ActionBtn")
        self.btn_templates.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_templates.setMinimumHeight(40)
        self.btn_templates.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_templates.clicked.connect(self.templates_requested.emit)
        quick_row.addWidget(self.btn_templates, 1)

        # V2.9 桌面浮窗 — 横向并排图标按钮 2
        self.btn_floating = QPushButton("📌\n浮窗")
        self.btn_floating.setObjectName("ActionBtn")
        self.btn_floating.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_floating.setMinimumHeight(40)
        self.btn_floating.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_floating.clicked.connect(self.floating_requested.emit)
        quick_row.addWidget(self.btn_floating, 1)

        layout.addLayout(quick_row)

        # ===== V2.2.0 底部操作区 =====
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setObjectName("NavSeparator")
        sep2.setFixedHeight(1)
        layout.addSpacing(S(4))
        layout.addWidget(sep2)
        layout.addSpacing(S(2))

        # 操作按钮标题
        op_title = QLabel("📦 数据管理")
        op_title.setFont(F(10, QFont.Weight.Black))
        op_title.setStyleSheet(
            "color: #455A64; background: transparent; "
            f"padding: {S(2)}px {S(16)}px {S(0)}px {S(16)}px; "
            "letter-spacing: 1px;"
        )
        layout.addWidget(op_title)

        # 备份导出
        self.btn_backup = QPushButton("💾  备份导出")
        self.btn_backup.setObjectName("ActionBtn")
        self.btn_backup.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_backup.setFont(nav_btn_font)
        self.btn_backup.setMinimumHeight(36)
        self.btn_backup.clicked.connect(self.backup_requested.emit)
        layout.addWidget(self.btn_backup)

        # 云同步
        self.btn_sync = QPushButton("🔄  云同步")
        self.btn_sync.setObjectName("ActionBtn")
        self.btn_sync.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sync.setFont(nav_btn_font)
        self.btn_sync.setMinimumHeight(36)
        self.btn_sync.clicked.connect(self.sync_requested.emit)
        layout.addWidget(self.btn_sync)

        # 设置
        self.btn_settings = QPushButton("⚙️  设置")
        self.btn_settings.setObjectName("ActionBtn")
        self.btn_settings.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_settings.setFont(nav_btn_font)
        self.btn_settings.setMinimumHeight(36)
        self.btn_settings.clicked.connect(self.settings_requested.emit)
        layout.addWidget(self.btn_settings)

    def set_view(self, key: str):
        btn = self._buttons.get(key)
        if btn:
            btn.setChecked(True)
