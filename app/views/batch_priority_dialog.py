"""V3.0 批量改优先级对话框 - V2.7 baseline 只显示圆点"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton
)


class BatchPriorityDialog(QDialog):
    """V3.0 批量改优先级

    - 3 选 1:● (低/中/高),只显示彩色圆点
    - 默认"低" (priority=1)
    - 标题处有图例:🔵低 🟠中 🔴高
    """

    # (priority, dot_color) - V2.7 baseline:低=蓝/中=浅绿/高=橙
    _OPTIONS = [
        (1, "#1976D2"),  # 低 - 蓝
        (2, "#66BB6A"),  # 中 - 浅绿
        (3, "#EF6C00"),  # 高 - 橙
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BatchPriorityDialog")
        self.setWindowTitle("🎯 批量修改优先级")
        self.setModal(True)
        self.setMinimumWidth(340)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # 标题
        title = QLabel("为已选任务设置优先级")
        title.setStyleSheet(
            "color: #1976D2; font-size: 16px; font-weight: 800; padding: 4px 0;"
        )
        layout.addWidget(title)

        # V2.7 baseline 图例:说明每个圆点颜色代表的优先级
        legend = QLabel("图例:🔵 低   🟢 中   🟠 高")
        legend.setStyleSheet("color: #455A64; font-size: 12px; padding: 0 4px 4px 4px;")
        layout.addWidget(legend)

        # 说明
        hint = QLabel("💡 选择一个圆点颜色,所有已选任务都会改为对应优先级。")
        hint.setStyleSheet("color: #607D8B; font-size: 12px; padding: 0 4px 6px 4px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # 下拉框 - 用 QStandardItem 染色(每个 item 自己的颜色)
        self.cmb_priority = QComboBox()
        self.cmb_priority.setObjectName("PriorityCombo")
        self.cmb_priority.setStyleSheet(
            "QComboBox {"
            "  padding: 12px 14px; font-size: 20px; font-weight: 900;"
            "  border: 2px solid #CFD8DC; border-radius: 8px;"
            "  color: #263238; background: white;"
            "}"
            "QComboBox:focus { border: 2px solid #1976D2; }"
            "QComboBox::drop-down { border: none; width: 30px; }"
        )
        # 用 QStandardItem 给每个 item 自己的颜色 + 加大圆点
        model = QStandardItemModel()
        for value, dot_color in self._OPTIONS:
            item = QStandardItem("●")
            item.setData(value, Qt.ItemDataRole.UserRole)
            item.setForeground(QBrush(QColor(dot_color)))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            model.appendRow(item)
        self.cmb_priority.setModel(model)
        # 默认"低"
        self.cmb_priority.setCurrentIndex(0)
        layout.addWidget(self.cmb_priority)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch(1)

        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("DialogCancelBtn")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setStyleSheet(
            "QPushButton {"
            "  padding: 8px 22px; border-radius: 8px;"
            "  background: #ECEFF1; color: #37474F; font-weight: 600;"
            "  border: 1px solid #CFD8DC;"
            "}"
            "QPushButton:hover { background: #CFD8DC; }"
        )
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_ok = QPushButton("✔ 确定")
        btn_ok.setObjectName("DialogOkBtn")
        btn_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ok.setDefault(True)
        btn_ok.setStyleSheet(
            "QPushButton {"
            "  padding: 8px 22px; border-radius: 8px;"
            "  background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #42A5F5, stop:1 #1976D2);"
            "  color: white; font-weight: 700; border: none;"
            "}"
            "QPushButton:hover {"
            "  background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #64B5F6, stop:1 #1E88E5);"
            "}"
            "QPushButton:pressed { background: #1565C0; }"
        )
        btn_ok.clicked.connect(self.accept)
        btn_row.addWidget(btn_ok)
        layout.addLayout(btn_row)

    def priority_value(self) -> int:
        """返回选中的优先级数值(0=无 / 1=低 / 2=中 / 3=高)"""
        return int(self.cmb_priority.currentData() or 0)
