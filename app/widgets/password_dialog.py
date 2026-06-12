"""V3.1 密码对话框 - 启动验证 / 设置密码 / 改密码 / 忘记密码"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QMessageBox, QSpacerItem, QSizePolicy
)

from .. import security


class PasswordDialog(QDialog):
    """
    模式 1: 启动验证(existing password)
    模式 2: 首次设置(set new password, 二次确认)
    模式 3: 修改密码(输旧 + 输新 + 二次确认)

    返回: QDialog.Accepted = 验证通过(属性 new_password 可读)
    """
    def __init__(self, mode: str = "verify", parent=None):
        """
        mode: "verify" (启动输密码) / "set" (首次设密码) / "change" (改密码)
        """
        super().__init__(parent)
        self._mode = mode
        self._verified = False
        self._new_password: str = ""

        self.setWindowTitle({
            "verify": "🔒 DayPlan 已锁定",
            "set":    "🔒 设置隐私密码",
            "change": "🔒 修改密码",
        }[mode])
        self.setModal(True)
        self.setFixedSize(420, 360)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.CustomizeWindowHint
            | Qt.WindowType.WindowTitleHint
        )
        # 拦截 ESC 关闭(启动时必须输密码,不能 ESC 跳过)
        # 这里靠 QDialog 默认行为,closeEvent 会忽略 reject

        self._build()
        # 默认聚焦第一个输入框
        if hasattr(self, "ed_old"):
            self.ed_old.setFocus()
        elif hasattr(self, "ed_new"):
            self.ed_new.setFocus()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        # 标题
        title = QLabel({
            "verify": "🔒  请输入密码解锁",
            "set":    "🔒  为 DayPlan 设置密码",
            "change": "🔒  修改你的密码",
        }[self._mode])
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #1976D2; background: transparent;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(title)

        # 副标题
        if self._mode == "verify":
            sub = QLabel("保护你的计划不被别人看到")
        elif self._mode == "set":
            sub = QLabel("首次启动,设一个至少 4 位的密码")
        else:
            sub = QLabel("先输旧密码,再设新密码")
        sub.setStyleSheet("color: #607D8B; font-size: 12px; background: transparent;")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setWordWrap(True)
        root.addWidget(sub)

        # 输入框区
        form = QVBoxLayout()
        form.setSpacing(10)

        if self._mode == "change":
            lbl = QLabel("当前密码")
            lbl.setStyleSheet("color: #37474F; font-size: 12px; font-weight: 700; background: transparent;")
            form.addWidget(lbl)
            self.ed_old = self._make_pw_edit()
            form.addWidget(self.ed_old)

        lbl_new = QLabel("新密码" if self._mode == "change" else "密码")
        lbl_new.setStyleSheet("color: #37474F; font-size: 12px; font-weight: 700; background: transparent;")
        form.addWidget(lbl_new)
        self.ed_new = self._make_pw_edit()
        form.addWidget(self.ed_new)

        if self._mode != "verify":
            lbl_cfm = QLabel("再次输入新密码")
            lbl_cfm.setStyleSheet("color: #37474F; font-size: 12px; font-weight: 700; background: transparent;")
            form.addWidget(lbl_cfm)
            self.ed_confirm = self._make_pw_edit()
            form.addWidget(self.ed_confirm)

        root.addLayout(form)

        # 错误提示
        self.lbl_err = QLabel("")
        self.lbl_err.setStyleSheet(
            "color: #D32F2F; font-size: 12px; font-weight: 700; "
            "background: transparent; min-height: 18px;"
        )
        self.lbl_err.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.lbl_err)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        if self._mode == "verify":
            btn_forgot = QPushButton("忘记密码")
            btn_forgot.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_forgot.setStyleSheet(self._btn_style("#FAFAFA", "#546E7A", "#B0BEC5"))
            btn_forgot.clicked.connect(self._on_forgot)
            btn_row.addWidget(btn_forgot)
            btn_row.addStretch(1)

        btn_ok = QPushButton("确认")
        btn_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ok.setStyleSheet(self._btn_style("#1976D2", "white", "#1976D2", primary=True))
        btn_ok.setDefault(True)
        btn_ok.setAutoDefault(True)
        btn_ok.clicked.connect(self._on_ok)
        btn_row.addWidget(btn_ok)

        if self._mode == "verify":
            btn_cancel = QPushButton("退出")
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cancel.setStyleSheet(self._btn_style("#FAFAFA", "#546E7A", "#B0BEC5"))
            btn_cancel.clicked.connect(self.reject)
            btn_row.addWidget(btn_cancel)
        else:
            btn_cancel = QPushButton("取消")
            btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_cancel.setStyleSheet(self._btn_style("#FAFAFA", "#546E7A", "#B0BEC5"))
            btn_cancel.clicked.connect(self.reject)
            btn_row.addWidget(btn_cancel)

        root.addLayout(btn_row)
        root.addStretch(1)

    def _make_pw_edit(self) -> QLineEdit:
        e = QLineEdit()
        e.setEchoMode(QLineEdit.EchoMode.Password)
        e.setMinimumHeight(38)
        e.setFont(QFont("Microsoft YaHei", 13))
        e.setStyleSheet(
            "QLineEdit { padding: 8px 12px; border: 2px solid #B0BEC5; "
            "border-radius: 6px; background: white; color: #212121; }"
            "QLineEdit:focus { border: 2px solid #1976D2; }"
        )
        return e

    def _btn_style(self, bg, fg, border, primary=False):
        if primary:
            return (
                f"QPushButton {{ background: {bg}; color: {fg}; "
                f"border: 2px solid {border}; border-radius: 6px; "
                f"padding: 8px 20px; font-size: 13px; font-weight: 700; }}"
                f"QPushButton:hover {{ background: #1565C0; }}"
                f"QPushButton:pressed {{ background: #0D47A1; }}"
            )
        return (
            f"QPushButton {{ background: {bg}; color: {fg}; "
            f"border: 1px solid {border}; border-radius: 6px; "
            f"padding: 8px 16px; font-size: 12px; font-weight: 700; }}"
            f"QPushButton:hover {{ background: #ECEFF1; }}"
        )

    def _show_err(self, msg: str):
        self.lbl_err.setText(msg)

    def _on_ok(self):
        if self._mode == "verify":
            pwd = self.ed_new.text()
            if not pwd:
                self._show_err("⚠️ 请输入密码")
                return
            if security.check_password(pwd):
                self._verified = True
                self.accept()
            else:
                self._show_err("❌ 密码错误,请重试")
                self.ed_new.clear()
                self.ed_new.setFocus()
            return

        if self._mode == "change":
            old = self.ed_old.text()
            if not security.check_password(old):
                self._show_err("❌ 当前密码错误")
                self.ed_old.clear()
                self.ed_old.setFocus()
                return

        new = self.ed_new.text()
        confirm = self.ed_confirm.text()
        if len(new) < 4:
            self._show_err("⚠️ 密码至少 4 位")
            self.ed_new.setFocus()
            return
        if new != confirm:
            self._show_err("⚠️ 两次输入的密码不一致")
            self.ed_confirm.clear()
            self.ed_confirm.setFocus()
            return
        # 通过
        self._new_password = new
        self._verified = True
        self.accept()

    def _on_forgot(self):
        ret = QMessageBox.warning(
            self,
            "⚠️ 忘记密码",
            "忘记密码后,无法找回任何数据。\n\n"
            "重置密码会清空所有计划数据(等同全新用户)。\n\n"
            "确定要重置吗?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ret == QMessageBox.StandardButton.Yes:
            security.reset_password_and_wipe_tasks()
            QMessageBox.information(
                self, "✅ 已重置",
                "密码已清除,所有计划已清空。\n\n"
                "关闭后重新打开 DayPlan,即可重新设置密码。",
            )
            # 返回特殊结果让 main_window 退出
            self._verified = False
            self._new_password = "__RESET__"
            self.accept()

    def closeEvent(self, ev):
        """启动验证模式下,用户点 X 不让关闭(必须输密码或重置)"""
        if self._mode == "verify":
            ev.ignore()
            return
        super().closeEvent(ev)

    def keyPressEvent(self, ev: QKeyEvent):
        """回车直接确认"""
        if ev.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._on_ok()
        elif ev.key() == Qt.Key.Key_Escape and self._mode == "verify":
            # 启动时按 ESC = 退出程序
            self.reject()
        else:
            super().keyPressEvent(ev)

    @property
    def verified(self) -> bool:
        return self._verified

    @property
    def new_password(self) -> str:
        return self._new_password
