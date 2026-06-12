"""V2.5 响应式工具 - 全局统一的缩放因子 + 字体/尺寸计算

核心思路:
- 监听 QApplication.primaryScreen() 变化 + 主窗口 resize
- 提供 scale(window) 函数,根据窗口宽度返回缩放因子(0.7~1.5)
- 提供 S(window, base) 工具,自动按比例返回像素
- 提供 F(window, base_pt) 工具,自动按比例返回 QFont

基准:窗口宽度 1100px = 1.0x 缩放
"""
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication, QWidget


# 全局缩放状态(由主窗口 resize 时更新,各 widget 读)
class _ScaleState(QObject):
    updated = Signal()

    def __init__(self):
        super().__init__()
        self._factor = 1.0
        self._base_width = 1100.0  # 基准宽度

    def set_factor(self, f: float):
        f = max(SCALE_MIN, min(SCALE_MAX, f))  # 限制最小 0.85x(防文字截断)
        if abs(f - self._factor) > 0.01:  # 1% 变化才触发刷新
            self._factor = f
            self.updated.emit()
        else:
            self._factor = f

    @property
    def factor(self) -> float:
        return self._factor


_STATE = _ScaleState()


# V2.6 baseline 缩放:限制最小 0.85x(防止文字被截断显示不全)
SCALE_MIN = 0.85
SCALE_MAX = 1.5
SCALE_BASE_WIDTH = 1100.0


def get_scale() -> float:
    """当前全局缩放因子"""
    return _STATE.factor


def update_scale(window_width: int):
    """主窗口 resize 时调用,更新全局缩放因子"""
    factor = window_width / SCALE_BASE_WIDTH
    _STATE.set_factor(factor)


def S(base: float) -> int:
    """按当前缩放返回整数像素: S(10) = 10 * scale
    用于 widget 尺寸、间距、圆角、笔画宽度等
    """
    return max(1, int(round(base * _STATE.factor)))


def F(base_pt: int, weight: QFont.Weight = QFont.Weight.Normal,
      family: str = "Microsoft YaHei") -> QFont:
    """按当前缩放返回 QFont: F(10) = 10pt
    所有 UI 字体都应该通过这个函数,而不是直接 QFont("...", 10)
    """
    pt = max(7, int(round(base_pt * _STATE.factor)))
    f = QFont(family, pt, weight)
    return f


def get_state() -> _ScaleState:
    """获取缩放状态对象(用于订阅 updated 信号)"""
    return _STATE
