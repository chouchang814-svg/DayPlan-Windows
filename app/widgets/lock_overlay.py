"""V3.1 自动锁屏遮罩 - 主窗口全屏黑 + 中央密码框"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QGraphicsDropShadowEffect
)
from PySide6.QtGui import QColor

from .. import security


class LockOverlay(QFrame):
    """全屏锁屏遮罩(放在 MainWindow 上,resize 时跟随)

    - 半透明深色背景 + 中央锁屏卡片
    - 输对密码 → unlock() 触发
    - 输错 → 抖动 + 清空
    - "忘记密码" 按钮 → 走 reset 流程
    """
    unlocked = False  # 是否已解锁(类级,供 main_window 监听)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LockOverlay")
        # 全屏覆盖
        self.setStyleSheet("""
            QFrame#LockOverlay {
                background: rgba(13, 27, 42, 235);
            }
        """)
        self._build()
        # 阴影
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 180))
        self.card.setGraphicsEffect(shadow)

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # 中央卡片
        self.card = QFrame()
        self.card.setObjectName("LockCard")
        self.card.setFixedSize(420, 360)
        self.card.setStyleSheet("""
            QFrame#LockCard {
                background: white;
                border-radius: 16px;
                border: 1px solid #E0E0E0;
            }
        """)
        cl = QVBoxLayout(self.card)
        cl.setContentsMargins(32, 28, 32, 28)
        cl.setSpacing(12)

        # 锁图标
        lock = QLabel("🔒")
        lock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lock.setStyleSheet("font-size: 48px; background: transparent;")
        cl.addWidget(lock)

        # 标题
        title = QLabel("DayPlan 已锁定")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setFont(QFont("Microsoft YaHei", 18, QFont.Weight.Bold))
        title.setStyleSheet("color: #1976D2; background: transparent;")
        cl.addWidget(title)

        sub = QLabel("为了保护你的隐私,请输入密码")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #607D8B; font-size: 12px; background: transparent;")
        cl.addWidget(sub)

        # 密码输入
        self.ed_pw = QLineEdit()
        self.ed_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.ed_pw.setMinimumHeight(42)
        self.ed_pw.setFont(QFont("Microsoft YaHei", 14))
        self.ed_pw.setPlaceholderText("请输入密码")
        self.ed_pw.setStyleSheet(
            "QLineEdit { padding: 10px 14px; border: 2px solid #B0BEC5; "
            "border-radius: 8px; background: white; color: #212121; }"
            "QLineEdit:focus { border: 2px solid #1976D2; }"
        )
        self.ed_pw.returnPressed.connect(self._on_unlock_clicked)
        cl.addWidget(self.ed_pw)

        # 错误提示
        self.lbl_err = QLabel("")
        self.lbl_err.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_err.setStyleSheet(
            "color: #D32F2F; font-size: 12px; font-weight: 700; "
            "background: transparent; min-height: 18px;"
        )
        cl.addWidget(self.lbl_err)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_forgot = QPushButton("忘记密码")
        btn_forgot.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_forgot.setStyleSheet(
            "QPushButton { background: transparent; color: #1976D2; "
            "border: none; padding: 8px 12px; font-size: 12px; }"
            "QPushButton:hover { color: #0D47A1; text-decoration: underline; }"
        )
        btn_forgot.clicked.connect(self._on_forgot)
        btn_row.addWidget(btn_forgot)
        btn_row.addStretch(1)

        btn_unlock = QPushButton("🔓 解锁")
        btn_unlock.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_unlock.setMinimumHeight(38)
        btn_unlock.setStyleSheet(
            "QPushButton { background: #1976D2; color: white; "
            "border: 2px solid #1976D2; border-radius: 6px; "
            "padding: 8px 24px; font-size: 13px; font-weight: 700; }"
            "QPushButton:hover { background: #1565C0; }"
            "QPushButton:pressed { background: #0D47A1; }"
        )
        btn_unlock.clicked.connect(self._on_unlock_clicked)
        btn_row.addWidget(btn_unlock)

        cl.addLayout(btn_row)
        cl.addStretch(1)

        root.addWidget(self.card, 0, Qt.AlignmentFlag.AlignCenter)

    def show_lock(self):
        """显示遮罩 + 聚焦密码框"""
        self.show()
        self.raise_()
        self.ed_pw.clear()
        self.lbl_err.setText("")
        self.ed_pw.setFocus()
        LockOverlay.unlocked = False

    def hide_lock(self):
        """隐藏遮罩"""
        self.hide()
        LockOverlay.unlocked = True

    def _on_unlock_clicked(self):
        pwd = self.ed_pw.text()
        if not pwd:
            self._show_err("⚠️ 请输入密码")
            return
        if security.check_password(pwd):
            self.hide_lock()
        else:
            self._show_err("❌ 密码错误")
            self.ed_pw.clear()
            self.ed_pw.setFocus()
            # 抖动
            self._shake()

    def _show_err(self, msg):
        self.lbl_err.setText(msg)

    def _shake(self):
        """左右抖动 3 下"""
        try:
            from PySide6.QtCore import QPropertyAnimation
            anim = QPropertyAnimation(self.card, b"pos")
            anim.setDuration(300)
            anim.setLoopCount(1)
            cx, cy = self.card.x(), self.card.y()
            anim.setKeyValueAt(0,    (cx, cy))
            anim.setKeyValueAt(0.15, (cx - 12, cy))
            anim.setKeyValueAt(0.30, (cx + 12, cy))
            anim.setKeyValueAt(0.45, (cx - 8, cy))
            anim.setKeyValueAt(0.60, (cx + 8, cy))
            anim.setKeyValueAt(0.75, (cx - 4, cy))
            anim.setKeyValueAt(1.0,  (cx, cy))
            anim.start()
        except Exception:
            pass

    def _on_forgot(self):
        from PySide6.QtWidgets import QMessageBox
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
                "请重新打开 DayPlan,即可重新设置密码。",
            )
            # 退出整个程序(让用户重启)
            from PySide6.QtWidgets import QApplication
            QApplication.instance().quit()

    def keyPressEvent(self, ev: QKeyEvent):
        if ev.key() == Qt.Key.Key_Escape:
            # 锁屏时 ESC = 隐藏窗口(不能解锁,等同最小化)
            if self.parent():
                self.parent().hide()
        else:
            super().keyPressEvent(ev)
