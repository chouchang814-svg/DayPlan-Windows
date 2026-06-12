"""V3.2.1 QuickAdd 全局快捷键快速添加 - 单元测试

覆盖:
  1. QuickAddDialog 构造 + 控件
  2. submitted 信号发射数据
  3. 空白不提交
  4. Esc 关闭
  5. 优先级/分类回填正确
  6. 默认 category 兜底
  7. _GlobalHotkey pynput 启动 + 停止
  8. MainWindow.add_quick_task 端到端入列
  9. 监听器停止后不能再触发
"""
import os
import sys
import subprocess

# 必须先设 offscreen 才能在没有显示器时跑
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QComboBox
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeyEvent

# 全局 app,pytest 多 case 共享
_app = QApplication.instance() or QApplication(sys.argv)


def test_dialog_construct():
    from app.quick_add import QuickAddDialog
    dlg = QuickAddDialog(categories=["默认", "工作", "生活", "学习"])
    dlg.show()
    QApplication.processEvents()
    # 关键元素
    labels = dlg.findChildren(QLabel)
    assert any("快速添加" in lbl.text() for lbl in labels), "缺标题"
    assert any("Ctrl+Shift+A" in lbl.text() for lbl in labels), "缺快捷键提示"
    # 1 个外部输入框(可编辑 combo 内部的 QLineEdit 不算)
    edits = [e for e in dlg.findChildren(QLineEdit) if e.placeholderText()]
    assert len(edits) == 1, f"应 1 个输入框, got {len(edits)}"
    assert edits[0].placeholderText()
    # 2 个下拉
    combos = dlg.findChildren(QComboBox)
    assert len(combos) == 2
    # 优先级 4 项 0/1/2/3
    prio = next(c for c in combos if c.count() == 4 and c.itemData(0) == 0)
    assert [prio.itemData(i) for i in range(4)] == [0, 1, 2, 3]
    # 分类含传入的所有 + 当前选中"默认"
    cat = next(cmb for cmb in combos if "工作" in [cmb.itemText(i) for i in range(cmb.count())])
    items = [cat.itemText(i) for i in range(cat.count())]
    for name in ["默认", "工作", "生活", "学习"]:
        assert name in items, f"分类缺 '{name}': {items}"
    assert cat.currentText() == "默认"
    dlg.close()


def test_submit_data():
    from app.quick_add import QuickAddDialog
    dlg = QuickAddDialog(categories=["默认", "工作", "生活"])
    dlg.show()
    QApplication.processEvents()
    result = []
    dlg.submitted.connect(lambda t, p, c: result.append((t, p, c)))
    dlg.edt_title.setText("买咖啡")
    dlg.cmb_pri.setCurrentIndex(3)
    dlg.cmb_cat.setCurrentText("生活")
    dlg._on_accept()
    QApplication.processEvents()
    assert result == [("买咖啡", 3, "生活")], f"got {result}"
    assert not dlg.isVisible(), "提交后应关闭"


def test_empty_title_no_submit():
    from app.quick_add import QuickAddDialog
    dlg = QuickAddDialog(categories=["默认"])
    dlg.show()
    QApplication.processEvents()
    result = []
    dlg.submitted.connect(lambda t, p, c: result.append((t, p, c)))
    dlg._on_accept()  # 空文本
    QApplication.processEvents()
    assert result == [], f"空白应不提交, got {result}"
    assert dlg.isVisible(), "空白应不关闭"
    dlg.close()


def test_esc_closes():
    from app.quick_add import QuickAddDialog
    dlg = QuickAddDialog(categories=["默认"])
    dlg.show()
    QApplication.processEvents()
    assert dlg.isVisible()
    dlg.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
    QApplication.processEvents()
    assert not dlg.isVisible()


def test_empty_categories_fallback():
    from app.quick_add import QuickAddDialog
    dlg = QuickAddDialog(categories=[])
    dlg.show()
    QApplication.processEvents()
    items = [dlg.cmb_cat.itemText(i) for i in range(dlg.cmb_cat.count())]
    assert "默认" in items, f"空分类列表也应兜底'默认': {items}"
    dlg.close()


def test_global_hotkey_start_stop():
    from app.quick_add import _GlobalHotkey
    hk = _GlobalHotkey("<ctrl>+<shift>+a")
    ok = hk.start()
    assert ok, "pynput GlobalHotKey 启动失败(可能缺管理员权限)"
    assert hk.is_enabled()
    # 手动触发(模拟 pynput 回调)
    count = [0]
    hk.triggered.connect(lambda: count.__setitem__(0, count[0] + 1))
    hk._on_activate()
    QApplication.processEvents()
    assert count[0] == 1
    # 停止
    hk.stop()
    assert not hk.is_enabled()
    # 停止后再触发应该不抛
    hk._on_activate()
    QApplication.processEvents()
    assert count[0] == 1, "停止后不应再触发"


def test_add_quick_task_endtoend():
    """MainWindow.add_quick_task 真的能入列 + 写盘"""
    # 清空环境
    from app.storage import settings_file, tasks_file, save_tasks, load_tasks
    settings_file().write_text("{}", encoding="utf-8")
    tf = tasks_file()
    if tf.exists():
        tf.unlink()

    from app.models import Task
    # 复制 add_quick_task 到 Stub(避免实例化整个 MainWindow)
    from app.main_window import MainWindow

    class _Stub:
        pass

    stub = _Stub()
    stub._tasks = []
    stub.add_quick_task = MainWindow.add_quick_task.__get__(stub, _Stub)

    class _FakeReminder:
        @staticmethod
        def update_tasks(t):
            pass

    stub.reminder = _FakeReminder()
    class _FakeTray:
        class MessageIcon:
            Information = None

        @staticmethod
        def showMessage(*a, **k):
            pass

    stub.tray = _FakeTray()
    stub._persist = lambda: save_tasks(stub._tasks)
    stub._refresh_all_views = lambda: None
    stub._refresh_streak = lambda: None

    stub.add_quick_task("任务 A", 2, "学习")
    stub.add_quick_task("任务 B", 0, "默认")
    assert len(stub._tasks) == 2
    assert stub._tasks[0].title == "任务 A"
    assert stub._tasks[0].priority == 2
    assert stub._tasks[0].category == "学习"

    import json
    saved = json.loads(tasks_file().read_text(encoding="utf-8"))
    assert len(saved) == 2
    assert saved[0]["title"] == "任务 A"
    assert saved[1]["title"] == "任务 B"

    # 清理
    tf.unlink()


def test_tray_menu_has_quick_add():
    """托盘菜单应有 '快速添加' 项"""
    from app.tray import TrayIcon
    tray = TrayIcon(
        on_show=lambda: None,
        on_quit=lambda: None,
        on_quick_add=lambda: None,
    )
    actions = [a.text() for a in tray.menu_widget.actions() if a.text()]
    assert any("快速添加" in a for a in actions), f"托盘菜单缺'快速添加': {actions}"


def test_tray_menu_no_quick_add_if_none():
    """不传 on_quick_add 时,菜单不显示该项(向后兼容)"""
    from app.tray import TrayIcon
    tray = TrayIcon(
        on_show=lambda: None,
        on_quit=lambda: None,
    )
    actions = [a.text() for a in tray.menu_widget.actions() if a.text()]
    assert not any("快速添加" in a for a in actions), "不传 on_quick_add 时不应有该项"


# ============ main ============
def main():
    failures = 0
    tests = [
        test_dialog_construct,
        test_submit_data,
        test_empty_title_no_submit,
        test_esc_closes,
        test_empty_categories_fallback,
        test_global_hotkey_start_stop,
        test_add_quick_task_endtoend,
        test_tray_menu_has_quick_add,
        test_tray_menu_no_quick_add_if_none,
    ]
    for t in tests:
        name = t.__name__
        try:
            t()
            print(f"  ✓ {name}")
        except Exception as e:
            print(f"  ✗ {name}: {e}")
            import traceback
            traceback.print_exc()
            failures += 1
    print()
    if failures == 0:
        print(f"=== V3.2.1 QuickAdd 全部 {len(tests)} 个测试 PASS ===")
        return 0
    print(f"=== {failures}/{len(tests)} 失败 ===")
    return 1


if __name__ == "__main__":
    sys.exit(main())
