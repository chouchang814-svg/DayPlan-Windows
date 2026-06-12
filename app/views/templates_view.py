"""
V3.2.3 用户自定义模板视图
- 左侧:模板列表
- 右侧:详情 + "应用到今天"按钮
- 不做"新建/编辑"UI(那些先靠代码/API 调用,UI 后做)
- 不继承 BaseView(BaseView 是任务列表视图,这里完全不同)
"""
from __future__ import annotations
import os
from datetime import date
from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QListWidget, QListWidgetItem, QMessageBox, QFileDialog, QSizePolicy,
    QScrollArea,
)

from ..user_templates import UserTemplateStore, UserTemplate


def _esc(s: str) -> str:
    if not s:
        return ""
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class TemplatesView(QWidget):
    """V3.2.3 用户模板视图"""

    # 模板应用后,主窗口接收并入列
    tasks_applied = Signal(list)  # list[Task]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TemplatesView")
        self.store = UserTemplateStore()
        self._current: Optional[UserTemplate] = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # 顶部标题栏
        top = QHBoxLayout()
        top.setContentsMargins(20, 16, 20, 8)
        title = QLabel("📋 我的模板")
        title.setStyleSheet(
            "font-size: 22px; font-weight: 800; color: #BF360C; "
            "background: transparent; letter-spacing: 1px;"
        )
        sub = QLabel("一键创建一组相关任务(例:每日晨间流程)")
        sub.setStyleSheet("font-size: 12px; color: #78909C; background: transparent;")
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_col.addWidget(title)
        title_col.addWidget(sub)
        top.addLayout(title_col)
        top.addStretch(1)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addLayout(top)

        # 主布局:左 300px 列表 + 右详情
        main = QHBoxLayout()
        main.setContentsMargins(20, 8, 20, 20)
        main.setSpacing(16)

        # === 左侧:列表 ===
        left = QFrame()
        left.setObjectName("TemplateListPanel")
        left.setFixedWidth(300)
        left.setStyleSheet("""
            QFrame#TemplateListPanel {
                background: #FFFFFF;
                border: 1px solid #ECEFF1;
                border-radius: 10px;
            }
        """)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(12, 12, 12, 12)
        ll.setSpacing(8)

        lbl_list = QLabel("模板列表")
        lbl_list.setStyleSheet(
            "font-size: 12px; font-weight: 700; color: #5D4037; "
            "background: transparent; letter-spacing: 1px;"
        )
        ll.addWidget(lbl_list)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet("""
            QListWidget {
                background: #FAFAFA;
                border: 1px solid #ECEFF1;
                border-radius: 6px;
                font-size: 13px;
                outline: none;
            }
            QListWidget::item {
                padding: 10px 12px;
                border-bottom: 1px solid #F5F5F5;
            }
            QListWidget::item:selected {
                background: #FFE0B2;
                color: #BF360C;
            }
            QListWidget::item:hover {
                background: #FFF3E0;
            }
        """)
        self.list_widget.currentItemChanged.connect(self._on_select)
        ll.addWidget(self.list_widget, 1)

        # 列表底部按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_import = QPushButton("📥 导入")
        self.btn_import.clicked.connect(self._on_import)
        self.btn_export = QPushButton("📤 导出")
        self.btn_export.clicked.connect(self._on_export)
        for b in (self.btn_import, self.btn_export):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet("""
                QPushButton {
                    background: #FFF3E0;
                    color: #BF360C;
                    border: 1px solid #FFCC80;
                    border-radius: 5px;
                    padding: 7px 12px;
                    font-size: 12px;
                    font-weight: 600;
                }
                QPushButton:hover { background: #FFE0B2; }
                QPushButton:pressed { background: #FFCC80; }
            """)
        btn_row.addWidget(self.btn_import)
        btn_row.addWidget(self.btn_export)
        ll.addLayout(btn_row)

        main.addWidget(left)

        # === 右侧:详情 ===
        right = QFrame()
        right.setObjectName("TemplateDetailPanel")
        right.setStyleSheet("""
            QFrame#TemplateDetailPanel {
                background: #FFFFFF;
                border: 1px solid #ECEFF1;
                border-radius: 10px;
            }
        """)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(24, 20, 24, 20)
        rl.setSpacing(12)

        self.lbl_title = QLabel("👈 请从左侧选一个模板")
        self.lbl_title.setStyleSheet(
            "font-size: 20px; font-weight: 800; color: #263238; "
            "background: transparent;"
        )
        rl.addWidget(self.lbl_title)

        self.lbl_meta = QLabel("")
        self.lbl_meta.setStyleSheet("font-size: 12px; color: #78909C; background: transparent;")
        self.lbl_meta.setWordWrap(True)
        rl.addWidget(self.lbl_meta)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #ECEFF1; background: #ECEFF1;")
        sep.setFixedHeight(1)
        rl.addWidget(sep)

        # 滚动区 + 内容
        self.detail_scroll = QScrollArea()
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.detail_body = QLabel("（从左侧选一个模板查看详情）")
        self.detail_body.setWordWrap(True)
        self.detail_body.setTextFormat(Qt.TextFormat.RichText)
        self.detail_body.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #37474F;
                background: transparent;
                line-height: 1.6;
                padding: 4px;
            }
        """)
        self.detail_body.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.detail_scroll.setWidget(self.detail_body)
        rl.addWidget(self.detail_scroll, 1)

        # 操作按钮
        action_row = QHBoxLayout()
        action_row.setSpacing(10)
        self.btn_apply = QPushButton("✨ 应用到今天")
        self.btn_apply.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_apply.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #FF8A65, stop:1 #E64A19);
                color: white;
                font-size: 14px;
                font-weight: 700;
                border: none;
                border-radius: 6px;
                padding: 11px 22px;
            }
            QPushButton:hover { background: #FF7043; }
            QPushButton:pressed { background: #D84315; }
            QPushButton:disabled { background: #BDBDBD; }
        """)
        self.btn_apply.clicked.connect(self._on_apply)
        self.btn_apply.setEnabled(False)
        action_row.addWidget(self.btn_apply)

        self.btn_delete = QPushButton("🗑 删除模板")
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.setStyleSheet("""
            QPushButton {
                background: #FFEBEE;
                color: #C62828;
                font-size: 13px;
                font-weight: 600;
                border: 1px solid #FFCDD2;
                border-radius: 6px;
                padding: 10px 18px;
            }
            QPushButton:hover { background: #FFCDD2; }
            QPushButton:pressed { background: #EF9A9A; }
            QPushButton:disabled { background: #F5F5F5; color: #BDBDBD; border-color: #E0E0E0; }
        """)
        self.btn_delete.clicked.connect(self._on_delete)
        self.btn_delete.setEnabled(False)
        action_row.addWidget(self.btn_delete)
        action_row.addStretch(1)

        rl.addLayout(action_row)
        main.addWidget(right, 1)

        outer.addLayout(main, 1)

        # 空状态提示(列表为空时显示)
        self.lbl_empty = QLabel(
            "💡 还没有任何自定义模板。\n\n"
            "创建方式:\n"
            "  1. 全部项视图批量选中任务 → 右键 → 保存为模板\n"
            "  2. 点「📥 导入」加载 .json 模板文件\n"
            "  3. 用代码 API 创建(开发者)"
        )
        self.lbl_empty.setStyleSheet(
            "font-size: 13px; color: #5D4037; background: #FFF8E1; "
            "padding: 20px 24px; border-radius: 8px; line-height: 1.7;"
        )
        self.lbl_empty.setWordWrap(True)
        # 默认隐藏(主区已有提示)
        self.lbl_empty.hide()

    # ============ 刷新 ============
    def refresh(self):
        """从 store 重新加载列表"""
        self.list_widget.clear()
        templates = self.store.list_all()
        if not templates:
            self.lbl_empty.show()
            self.lbl_title.setText("👈 还没有模板,先创建或导入一个")
            self.detail_body.setText(
                "<p style='color:#5D4037;'>你可以通过以下方式开始:</p>"
                "<ul>"
                "<li><b>📥 导入</b> - 加载已有的 .json 模板文件</li>"
                "<li><b>API 创建</b> - 用 Python 代码 "
                "<code style='background:#FFF3E0;padding:2px 5px;'>UserTemplateStore</code> "
                "添加自定义模板</li>"
                "</ul>"
                "<p style='color:#90A4AE;'>更多创建方式(右键保存为模板等)将在后续版本加入。</p>"
            )
            self.lbl_meta.setText("")
            self.btn_apply.setEnabled(False)
            self.btn_delete.setEnabled(False)
            return
        self.lbl_empty.hide()
        for t in templates:
            # 简单两行展示:名字 + 元信息
            item_text = f"{t.emoji}  {t.name}\n     {t.repeat_summary()} · {len(t.items)} 项 · {t.category or '默认'}"
            it = QListWidgetItem(item_text)
            it.setData(Qt.ItemDataRole.UserRole, t.id)
            self.list_widget.addItem(it)
        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

    # ============ 事件 ============
    def _on_select(self, current, previous):
        if not current:
            self._current = None
            self.btn_apply.setEnabled(False)
            self.btn_delete.setEnabled(False)
            return
        tid = current.data(Qt.ItemDataRole.UserRole)
        t = self.store.get(tid)
        if not t:
            return
        self._current = t
        self.lbl_title.setText(f"{t.emoji}  {t.name}")
        self.lbl_meta.setText(
            f"分类: {t.category or '默认'}    {t.repeat_summary()}\n"
            f"创建于: {t.created_at or '-'}"
        )
        # 详情 HTML
        lines = []
        if t.description:
            lines.append(f"<p style='color:#5D4037;'><b>说明：</b>{_esc(t.description)}</p>")
        lines.append(f"<p style='color:#5D4037;'><b>共 {len(t.items)} 个子任务：</b></p>")
        lines.append("<ol>")
        for it in t.items:
            time_str = f"{it.hour:02d}:{it.minute:02d}"
            desc = f" — <i>{_esc(it.description)}</i>" if it.description else ""
            lines.append(
                f"<li><b>{_esc(it.title)}</b> "
                f"<span style='color:#FF6E40;'>[{time_str}]</span>{desc}</li>"
            )
        lines.append("</ol>")
        if not t.items:
            lines.append("<p style='color:#90A4AE;'>（空模板）</p>")
        self.detail_body.setText("\n".join(lines))
        self.btn_apply.setEnabled(bool(t.items))
        self.btn_delete.setEnabled(True)

    def _on_apply(self):
        if not self._current or not self._current.items:
            return
        tasks = self._current.apply_to(date.today())
        n = len(tasks)
        ret = QMessageBox.question(
            self,
            "应用模板",
            f"将「{self._current.name}」应用到今天(共 {n} 个任务)?\n\n"
            f"任务会出现在所有视图里,并按模板设置自动重复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        self.tasks_applied.emit(tasks)
        QMessageBox.information(
            self, "已应用",
            f"已添加 {n} 个任务到今天！\n"
            f"打开「全部项」或「今天」视图就能看到。",
        )

    def _on_delete(self):
        if not self._current:
            return
        ret = QMessageBox.question(
            self, "确认删除",
            f"确定删除模板「{self._current.name}」?\n\n"
            f"（已通过此模板添加的任务不会被删除）",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ret != QMessageBox.StandardButton.Yes:
            return
        self.store.delete(self._current.id)
        self.refresh()

    def _on_export(self):
        if len(self.store) == 0:
            QMessageBox.information(self, "无模板", "当前没有任何模板可导出。")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出模板",
            os.path.join(os.path.expanduser("~"), f"dayplan-templates-{date.today().isoformat()}.json"),
            "JSON 文件 (*.json)",
        )
        if not path:
            return
        if self.store.export_to_file(path):
            QMessageBox.information(self, "导出成功", f"已导出 {len(self.store)} 个模板到:\n{path}")
        else:
            QMessageBox.warning(self, "导出失败", "写文件失败,看权限/磁盘空间。")

    def _on_import(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "导入模板",
            os.path.expanduser("~"),
            "JSON 文件 (*.json)",
        )
        if not path:
            return
        added = self.store.import_from_file(path, merge=True)
        if added > 0:
            QMessageBox.information(self, "导入成功", f"成功导入 {added} 个模板！")
            self.refresh()
        else:
            QMessageBox.warning(self, "导入失败", "文件格式错误或没有可导入的模板。")
