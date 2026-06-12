"""任务模板库对话框 - V2.4"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QPushButton, QFrame, QWidget, QTextEdit, QSizePolicy
)

from ..templates import TEMPLATES, TaskTemplate


class TemplateDialog(QDialog):
    """模板选择对话框 - 左侧列表 + 右侧预览 + 底部使用按钮"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TemplateDialog")
        self.setWindowTitle("📋 任务模板库")
        self.setModal(True)
        self.setMinimumSize(720, 500)
        self.resize(760, 540)

        self._selected: TaskTemplate = None  # 用户最终确认选中的模板

        self._build_ui()
        self._wire()
        # 默认选中第一项
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ===== 顶部标题栏 =====
        header = QFrame()
        header.setObjectName("TplHeader")
        header.setFixedHeight(72)
        header.setStyleSheet("""
            QFrame#TplHeader {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF8A65, stop:1 #FFB74D);
                border-bottom: 2px solid #E64A19;
            }
        """)
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(20, 10, 20, 10)
        h_layout.setSpacing(2)

        title = QLabel("📋 任务模板库")
        title.setStyleSheet(
            "color: white; font-size: 20px; font-weight: 800; background: transparent;"
        )
        h_layout.addWidget(title)

        sub = QLabel("选一套模板,一键生成多个相关任务,重复规则自动配好")
        sub.setStyleSheet(
            "color: rgba(255,255,255,220); font-size: 12px; background: transparent;"
        )
        h_layout.addWidget(sub)
        root.addWidget(header)

        # ===== 中间主体(左列表 + 右预览)=====
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # 左侧列表
        left_panel = QFrame()
        left_panel.setObjectName("TplLeftPanel")
        left_panel.setFixedWidth(220)
        left_panel.setStyleSheet("""
            QFrame#TplLeftPanel {
                background: #FFF8E1;
                border-right: 1px solid #FFE0B2;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(8, 12, 8, 8)
        left_layout.setSpacing(6)

        list_title = QLabel("📦 10 套精选模板")
        list_title.setStyleSheet(
            "color: #BF360C; font-size: 12px; font-weight: 800; "
            "background: transparent; padding: 0 4px 4px 4px;"
        )
        left_layout.addWidget(list_title)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("TplList")
        self.list_widget.setStyleSheet("""
            QListWidget#TplList {
                background: transparent;
                border: none;
                outline: none;
            }
            QListWidget#TplList::item {
                color: #37474F;
                font-size: 13px;
                font-weight: 600;
                padding: 10px 8px;
                border-radius: 8px;
                margin: 2px 0;
            }
            QListWidget#TplList::item:hover {
                background: rgba(255, 183, 77, 0.25);
            }
            QListWidget#TplList::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF8A65, stop:1 #FFB74D);
                color: white;
            }
        """)
        for t in TEMPLATES:
            item = QListWidgetItem(f"  {t.emoji}  {t.name}")
            item.setData(Qt.ItemDataRole.UserRole, t.key)
            self.list_widget.addItem(item)
        left_layout.addWidget(self.list_widget, 1)
        body_layout.addWidget(left_panel)

        # 右侧预览
        right_panel = QFrame()
        right_panel.setObjectName("TplRightPanel")
        right_panel.setStyleSheet("""
            QFrame#TplRightPanel {
                background: white;
            }
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(24, 20, 24, 16)
        right_layout.setSpacing(12)

        self.lbl_name = QLabel()
        self.lbl_name.setObjectName("TplName")
        self.lbl_name.setStyleSheet(
            "color: #263238; font-size: 22px; font-weight: 800; background: transparent;"
        )
        right_layout.addWidget(self.lbl_name)

        # 分类 + 重复规则(行内 chip)
        self.lbl_meta = QLabel()
        self.lbl_meta.setObjectName("TplMeta")
        self.lbl_meta.setStyleSheet(
            "color: #1565C0; font-size: 12px; font-weight: 700; background: transparent;"
        )
        right_layout.addWidget(self.lbl_meta)

        # 描述
        self.lbl_desc = QLabel()
        self.lbl_desc.setObjectName("TplDesc")
        self.lbl_desc.setWordWrap(True)
        self.lbl_desc.setStyleSheet(
            "color: #546E7A; font-size: 13px; background: transparent; "
            "padding: 6px 0;"
        )
        right_layout.addWidget(self.lbl_desc)

        # 分隔线
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #ECEFF1; background: #ECEFF1; max-height: 1px;")
        right_layout.addWidget(sep)

        sub_title = QLabel("📝 包含的任务(首次触发后自动重复)")
        sub_title.setStyleSheet(
            "color: #455A64; font-size: 12px; font-weight: 700; background: transparent;"
        )
        right_layout.addWidget(sub_title)

        # 任务列表
        self.txt_items = QTextEdit()
        self.txt_items.setObjectName("TplItems")
        self.txt_items.setReadOnly(True)
        self.txt_items.setStyleSheet("""
            QTextEdit#TplItems {
                background: #FFFDE7;
                border: 1px solid #FFE082;
                border-radius: 8px;
                padding: 10px 12px;
                color: #37474F;
                font-size: 13px;
                selection-background-color: #FFB74D;
            }
        """)
        right_layout.addWidget(self.txt_items, 1)

        body_layout.addWidget(right_panel, 1)
        root.addWidget(body, 1)

        # ===== 底部按钮 =====
        footer = QFrame()
        footer.setObjectName("TplFooter")
        footer.setFixedHeight(64)
        footer.setStyleSheet("""
            QFrame#TplFooter {
                background: #FAFAFA;
                border-top: 1px solid #ECEFF1;
            }
        """)
        f_layout = QHBoxLayout(footer)
        f_layout.setContentsMargins(20, 12, 20, 12)
        f_layout.setSpacing(8)

        self.lbl_hint = QLabel("💡 选好后点右下角\"使用此模板\"")
        self.lbl_hint.setStyleSheet(
            "color: #78909C; font-size: 11px; background: transparent;"
        )
        f_layout.addWidget(self.lbl_hint)
        f_layout.addStretch(1)

        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cancel.setFixedHeight(34)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background: white;
                color: #455A64;
                border: 1px solid #CFD8DC;
                border-radius: 6px;
                padding: 0 18px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover { background: #ECEFF1; }
        """)
        self.btn_cancel.clicked.connect(self.reject)
        f_layout.addWidget(self.btn_cancel)

        self.btn_use = QPushButton("📌 使用此模板")
        self.btn_use.setObjectName("PrimaryBtn")
        self.btn_use.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_use.setFixedHeight(34)
        self.btn_use.setStyleSheet("""
            QPushButton#PrimaryBtn {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF8A65, stop:1 #FFB74D);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 0 22px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton#PrimaryBtn:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #FF7043, stop:1 #FFA726);
            }
            QPushButton#PrimaryBtn:disabled {
                background: #B0BEC5;
                color: #ECEFF1;
            }
        """)
        self.btn_use.setDefault(True)
        self.btn_use.clicked.connect(self._on_use)
        f_layout.addWidget(self.btn_use)

        root.addWidget(footer)

    def _wire(self):
        self.list_widget.currentRowChanged.connect(self._refresh_preview)

    def _refresh_preview(self, row: int):
        if row < 0 or row >= len(TEMPLATES):
            return
        t = TEMPLATES[row]
        self.lbl_name.setText(f"{t.emoji}  {t.name}")
        meta_parts = [f"📂 {t.category}", t.repeat_summary()]
        self.lbl_meta.setText("  ·  ".join(meta_parts))
        self.lbl_desc.setText(t.description)

        lines = []
        for i, it in enumerate(t.items, 1):
            time_str = f"{it.hour:02d}:{it.minute:02d}"
            lines.append(
                f"  {i}. <b>{it.title}</b>  <span style='color:#1565C0'>[{time_str}]</span>"
            )
            if it.description:
                lines.append(f"     <span style='color:#78909C'>{it.description}</span>")
        lines.append("")
        lines.append(
            f"<span style='color:#BF360C'>{t.repeat_summary()}</span>  ·  "
            f"<span style='color:#78909C'>从今天开始,自动生成 {t.repeat_until_days} 天</span>"
        )
        self.txt_items.setHtml("<br>".join(lines))

    def _on_use(self):
        row = self.list_widget.currentRow()
        if row < 0 or row >= len(TEMPLATES):
            return
        self._selected = TEMPLATES[row]
        self.accept()

    def selected_template(self) -> TaskTemplate:
        """返回用户选中的模板(对话框 accepted 之后)"""
        return self._selected
