"""V2.11 快捷键帮助弹窗 - 读用户实际配置动态生成"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QGridLayout
)

from .. import load_shortcuts
from ..shortcuts_config import (
    SHORTCUTS_CONFIG, get_action_label, get_action_category, get_action_description,
)


def _format_key(key: str) -> str:
    """V2.11 把 'Ctrl+N' 格式化成 'Ctrl + N' 给帮助弹窗看(更醒目)"""
    if not key:
        return "(未设置)"
    out = key
    for mod in ("Ctrl", "Shift", "Alt", "Meta"):
        out = out.replace(f"{mod}+", f"{mod} + ")
    return out


class HelpDialog(QDialog):
    """V2.11 快捷键帮助 - 按 F1 弹出,显示用户当前实际绑定的快捷键"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HelpDialog")
        self.setWindowTitle("❓ 快捷键帮助")
        self.setMinimumSize(520, 480)
        self.setModal(True)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # 标题
        title = QLabel("⌨️  DayPlan 快捷键")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #1565C0;")
        layout.addWidget(title)

        sub = QLabel("用键盘快速操作,提高效率")
        sub.setStyleSheet("color: #607D8B; font-size: 12px;")
        layout.addWidget(sub)

        # 分隔
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #CFD8DC; background: #CFD8DC; max-height: 1px;")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # V2.11 读用户实际配置 + 按分类分组
        user_sc = load_shortcuts()  # {action_id: key}
        # 按 category 顺序遍历,保持原顺序
        grouped: dict = {}  # category -> [(key, label), ...]
        for action_id, default_key, category, label, desc in SHORTCUTS_CONFIG:
            grouped.setdefault(category, []).append(
                (_format_key(user_sc.get(action_id, default_key)), label)
            )

        for cat, items in grouped.items():
            cat_lbl = QLabel(cat)
            cat_lbl.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
            cat_lbl.setStyleSheet("color: #D84315; padding: 4px 0 2px 0;")
            layout.addWidget(cat_lbl)

            grid = QGridLayout()
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(4)
            for i, (key, desc) in enumerate(items):
                k = QLabel(key)
                k.setFont(QFont("Consolas, Microsoft YaHei", 11, QFont.Weight.Bold))
                k.setStyleSheet(
                    "color: #37474F; background: #ECEFF1; "
                    "padding: 3px 8px; border-radius: 4px;"
                )
                k.setMinimumWidth(160)
                d = QLabel(desc)
                d.setStyleSheet("color: #455A64; font-size: 12px;")
                grid.addWidget(k, i, 0, Qt.AlignmentFlag.AlignLeft)
                grid.addWidget(d, i, 1, Qt.AlignmentFlag.AlignLeft)
            layout.addLayout(grid)

        # V2.11 补充:始终显示几个不可改的内置快捷键
        extra_lbl = QLabel("🔒 内置(不可改)")
        extra_lbl.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold))
        extra_lbl.setStyleSheet("color: #6D4C41; padding: 4px 0 2px 0;")
        layout.addWidget(extra_lbl)
        grid2 = QGridLayout()
        grid2.setHorizontalSpacing(16)
        grid2.setVerticalSpacing(4)
        for i, (key, desc) in enumerate([
            ("Esc",  "关闭当前弹窗"),
            ("Enter","保存当前编辑"),
            ("Del",  "在卡片上删除任务"),
        ]):
            k = QLabel(key)
            k.setFont(QFont("Consolas, Microsoft YaHei", 11, QFont.Weight.Bold))
            k.setStyleSheet(
                "color: #37474F; background: #ECEFF1; "
                "padding: 3px 8px; border-radius: 4px;"
            )
            k.setMinimumWidth(160)
            d = QLabel(desc)
            d.setStyleSheet("color: #455A64; font-size: 12px;")
            grid2.addWidget(k, i, 0, Qt.AlignmentFlag.AlignLeft)
            grid2.addWidget(d, i, 1, Qt.AlignmentFlag.AlignLeft)
        layout.addLayout(grid2)

        # 底部
        layout.addStretch(1)
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color: #CFD8DC; background: #CFD8DC; max-height: 1px;")
        sep2.setFixedHeight(1)
        layout.addWidget(sep2)

        bottom_row = QHBoxLayout()
        bottom_row.addStretch(1)
        tip = QLabel("💡 提示:在 ⚙️ 设置里可以自定义这些快捷键")
        tip.setStyleSheet("color: #78909C; font-size: 11px;")
        bottom_row.addWidget(tip)
        bottom_row.addStretch(1)
        layout.addLayout(bottom_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_close = QPushButton("关闭")
        btn_close.setObjectName("PrimaryBtn")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setFixedHeight(32)
        btn_close.setMinimumWidth(80)
        btn_close.clicked.connect(self.accept)
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowCloseButtonHint)
