"""V3.2.1 全局快捷键快速添加任务
- 任意应用下按 Ctrl+Shift+A 弹小窗
- 输入标题(可选优先级/分类)+ Enter 直接入列
- Esc 取消
"""
from __future__ import annotations
from typing import List, Optional

# 顶层 import 确保 PyInstaller 静态分析能看到
import pynput  # noqa: F401
import pynput.keyboard  # noqa: F401

from PySide6.QtCore import Qt, QObject, Signal, QTimer
from PySide6.QtGui import QKeyEvent, QGuiApplication, QColor
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox,
    QFrame, QGraphicsDropShadowEffect,
)


# ============ 全局快捷键监听器(pynput) ============
class _GlobalHotkey(QObject):
    """pynput 监听 Ctrl+Shift+A → Signal(自动跨线程到 Qt 主线程)"""
    triggered = Signal()

    def __init__(self, hotkey_str: str = "<ctrl>+<shift>+a", parent=None):
        super().__init__(parent)
        self._hotkey_str = hotkey_str
        self._listener = None
        self._enabled = False

    def start(self) -> bool:
        """启动监听;返回 True 成功,False 失败(权限不足等)"""
        if self._listener is not None:
            return True
        try:
            from pynput import keyboard as _kb  # type: ignore
            self._listener = _kb.GlobalHotKeys({
                self._hotkey_str: self._on_activate
            })
            self._listener.daemon = True
            self._listener.start()
            self._enabled = True
            return True
        except Exception as e:
            # 启动失败(常见:被安全软件拦截/无管理员权限/无 GUI 会话)
            print(f"[QuickAdd] 全局热键启动失败: {e}")
            self._listener = None
            self._enabled = False
            return False

    def _on_activate(self):
        # pynput 在自己的线程触发,Signal.emit() 自动排队到 Qt 主线程
        if not self._enabled:
            return
        try:
            self.triggered.emit()
        except Exception:
            pass

    def stop(self):
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
        self._enabled = False

    def is_enabled(self) -> bool:
        return self._enabled


# ============ 快速添加弹窗 ============
class QuickAddDialog(QDialog):
    """无边框顶部小窗 - 输入 + Enter 入列"""

    # 信号:外部主窗口接收提交
    submitted = Signal(str, int, str)  # title, priority, category

    def __init__(self, categories: List[str], parent=None):
        super().__init__(parent)
        # 无边框 + 置顶 + 工具窗口(不在任务栏)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setModal(False)  # 非模态:不阻塞主窗口
        self.setFixedWidth(560)

        # 居中靠上
        self._center_top()

        self._build_ui(categories)
        # 自动聚焦输入框(0.05s 延迟,等窗口完全显示)
        QTimer.singleShot(50, self.edt_title.setFocus)

    def _center_top(self):
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        x = avail.x() + (avail.width() - self.width()) // 2
        y = avail.y() + 80
        self.move(x, y)

    def _build_ui(self, categories: List[str]):
        # 主卡片(带阴影)
        card = QFrame(self)
        card.setObjectName("QuickAddCard")
        card.setStyleSheet("""
            #QuickAddCard {
                background: #FFFFFF;
                border: 1px solid #E0E0E0;
                border-radius: 10px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 60))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        # 标题行
        title = QLabel("➕ 快速添加任务")
        title.setStyleSheet("font-size: 14px; font-weight: bold; color: #333; background: transparent; border: none;")
        layout.addWidget(title)

        # 输入框
        self.edt_title = QLineEdit()
        self.edt_title.setPlaceholderText("输入任务标题...  (Enter 入列 · Esc 取消)")
        self.edt_title.setStyleSheet("""
            QLineEdit {
                border: 2px solid #E0E0E0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
                background: #FAFAFA;
                color: #222;
            }
            QLineEdit:focus {
                border-color: #FF8A65;
                background: #FFFFFF;
            }
        """)
        self.edt_title.returnPressed.connect(self._on_accept)
        layout.addWidget(self.edt_title)

        # 优先级 + 分类
        opt_row = QHBoxLayout()
        opt_row.setSpacing(12)

        lbl_pri = QLabel("优先级:")
        lbl_pri.setStyleSheet("color: #666; font-size: 12px; background: transparent; border: none;")
        opt_row.addWidget(lbl_pri)
        self.cmb_pri = QComboBox()
        self.cmb_pri.addItem("无", 0)
        self.cmb_pri.addItem("● 低", 1)
        self.cmb_pri.addItem("● 中", 2)
        self.cmb_pri.addItem("● 高", 3)
        self.cmb_pri.setFixedWidth(90)
        self.cmb_pri.setStyleSheet("""
            QComboBox {
                border: 1px solid #DDD;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
                background: white;
            }
        """)
        opt_row.addWidget(self.cmb_pri)

        lbl_cat = QLabel("分类:")
        lbl_cat.setStyleSheet("color: #666; font-size: 12px; background: transparent; border: none;")
        opt_row.addWidget(lbl_cat)
        self.cmb_cat = QComboBox()
        # 加现有分类 + 默认
        seen = set()
        for c in categories:
            if c and c not in seen:
                self.cmb_cat.addItem(c)
                seen.add(c)
        if "默认" not in seen:
            self.cmb_cat.insertItem(0, "默认")
        if "默认" in [self.cmb_cat.itemText(i) for i in range(self.cmb_cat.count())]:
            self.cmb_cat.setCurrentText("默认")
        self.cmb_cat.setEditable(True)
        self.cmb_cat.setMinimumWidth(180)
        self.cmb_cat.setStyleSheet("""
            QComboBox {
                border: 1px solid #DDD;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 12px;
                background: white;
            }
            QComboBox::drop-down { border: none; }
        """)
        opt_row.addWidget(self.cmb_cat, 1)

        layout.addLayout(opt_row)

        # 提示
        hint = QLabel("💡 Ctrl+Shift+A 任意位置呼出 · Enter 入列 · Esc 取消")
        hint.setStyleSheet("color: #999; font-size: 11px; background: transparent; border: none;")
        layout.addWidget(hint)

        # 把卡片塞进 dialog(留 8px 阴影边距)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.addWidget(card)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)

    def _on_accept(self):
        title = self.edt_title.text().strip()
        if not title:
            return
        priority = int(self.cmb_pri.currentData() or 0)
        category = self.cmb_cat.currentText().strip() or "默认"
        self.submitted.emit(title, priority, category)
        self.accept()

    def get_data(self) -> Optional[dict]:
        """兼容旧式调用:返回 dict 或 None"""
        if self.result() != QDialog.DialogCode.Accepted:
            return None
        title = self.edt_title.text().strip()
        if not title:
            return None
        return {
            "title": title,
            "priority": int(self.cmb_pri.currentData() or 0),
            "category": self.cmb_cat.currentText().strip() or "默认",
        }
