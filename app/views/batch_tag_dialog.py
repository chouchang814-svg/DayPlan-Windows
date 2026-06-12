"""V3.0 批量加标签对话框"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QDialogButtonBox
)


class BatchTagDialog(QDialog):
    """V3.0 批量加标签对话框

    - 输入框:支持空格/逗号/井号分隔多个标签(自动加 # 前缀)
    - 复用 task_editor 的 parse_tags_input 逻辑
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BatchTagDialog")
        self.setWindowTitle("🏷 批量添加标签")
        self.setModal(True)
        self.setMinimumWidth(360)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # 标题
        title = QLabel("为已选任务添加标签")
        title.setStyleSheet(
            "color: #1976D2; font-size: 16px; font-weight: 800; padding: 4px 0;"
        )
        layout.addWidget(title)

        # 说明
        hint = QLabel(
            "💡 输入标签,用空格或逗号分隔,例如:\n"
            "   重要 工作 学习\n"
            "   或:重要,工作,学习"
        )
        hint.setStyleSheet("color: #607D8B; font-size: 12px; padding: 0 4px 6px 4px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # 输入框
        self.edit_tags = QLineEdit()
        self.edit_tags.setObjectName("TagInput")
        self.edit_tags.setPlaceholderText("例如:重要 工作 学习")
        self.edit_tags.setStyleSheet(
            "QLineEdit {"
            "  padding: 10px 14px; font-size: 14px;"
            "  border: 2px solid #CFD8DC; border-radius: 8px;"
            "  color: #263238;"
            "}"
            "QLineEdit:focus { border: 2px solid #1976D2; background: #F5F9FF; }"
        )
        layout.addWidget(self.edit_tags)

        # 确认 / 取消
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

        btn_ok = QPushButton("✔ 添加")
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
        btn_ok.clicked.connect(self._on_ok)
        btn_row.addWidget(btn_ok)
        layout.addLayout(btn_row)

        # 回车确认
        self.edit_tags.returnPressed.connect(self._on_ok)

    def _on_ok(self):
        text = self.edit_tags.text().strip()
        if not text:
            return
        # 校验至少有一个有效标签
        from ..models import Task
        parsed = Task().parse_tags_input(text)
        if not parsed:
            return
        self.accept()

    def tag_text(self) -> str:
        """返回原始输入文本(由 main_window 端用 Task().parse_tags_input 解析)"""
        return self.edit_tags.text().strip()
