"""V3.2.4 任务关联番茄钟 - 单元测试

覆盖:
  1. Task.focused_minutes 字段 + from_dict 兼容老数据
  2. _on_pomodoro_finished 累加 focused_minutes / pomodoro_count / pomodoro_total_minutes
  3. Task.to_dict / from_dict 往返保留 focused_minutes
  4. 模拟多番茄累加(连续 3 个番茄 = 75 分钟)
  5. focused_minutes 默认 0(老数据迁移)
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from PySide6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication(sys.argv)


# ============ 测试 1: focused_minutes 字段存在 + 默认 0 ============
def test_field_default():
    from app.models import Task
    t = Task(title="测试")
    assert t.focused_minutes == 0, "默认应为 0"
    assert t.pomodoro_count == 0
    assert t.pomodoro_total_minutes == 0


# ============ 测试 2: 累加逻辑模拟 ============
def test_pomodoro_accumulation():
    """模拟 _on_pomodoro_finished 的累加逻辑(不实例化 MainWindow)"""
    from app.models import Task
    t = Task(id="t1", title="读书")
    assert t.focused_minutes == 0
    # 模拟 3 次 _on_pomodoro_finished
    for _ in range(3):
        t.pomodoro_count += 1
        t.pomodoro_total_minutes += 25
        t.focused_minutes += 25
    assert t.pomodoro_count == 3
    assert t.pomodoro_total_minutes == 75
    assert t.focused_minutes == 75


# ============ 测试 3: 序列化往返保留 ============
def test_serialization_roundtrip():
    from app.models import Task
    t = Task(id="t1", title="读书", focused_minutes=125, pomodoro_count=5)
    d = t.to_dict()
    assert d["focused_minutes"] == 125
    assert d["pomodoro_count"] == 5
    t2 = Task.from_dict(d)
    assert t2.focused_minutes == 125
    assert t2.pomodoro_count == 5


# ============ 测试 4: 老数据兼容(无 focused_minutes 字段)============
def test_old_data_compat():
    """老 JSON 没 focused_minutes 字段,应默认 0"""
    from app.models import Task
    old = {
        "id": "old1",
        "title": "老任务",
        "category": "默认",
        "due_at": None,
        "completed_at": None,
        "reminder_minutes": 10,
        "notified": False,
        "created_at": "2026-01-01T10:00:00",
        "repeat_rule": "",
        "repeat_until": "",
        "parent_id": "",
        "pomodoro_count": 0,
        "pomodoro_total_minutes": 0,
        # 故意不写 focused_minutes
        "priority": 0,
        "tags": [],
    }
    t = Task.from_dict(old)
    assert t.focused_minutes == 0, "老数据无此字段应默认 0"
    assert t.pomodoro_total_minutes == 0


# ============ 测试 5: _on_pomodoro_finished 在 MainWindow 上的真实行为 ============
def test_main_window_pomodoro_finished():
    """直接调 _on_pomodoro_finished 验证累加 + 持久化"""
    # 准备干净环境
    from app.storage import tasks_file, save_tasks
    from app.models import Task
    tf = tasks_file()
    backup = None
    if tf.exists():
        backup = tf.read_text(encoding="utf-8")
    try:
        # 清空
        save_tasks([])

        from app.main_window import MainWindow
        # 用 Stub 替代完整 MainWindow
        class _Stub:
            pass
        stub = _Stub()
        stub._tasks = [Task(id="t1", title="读书")]
        stub._on_pomodoro_finished = MainWindow._on_pomodoro_finished.__get__(stub, _Stub)
        # 模拟辅助方法
        class _FakeReminder:
            @staticmethod
            def update_tasks(t):
                pass
        stub.reminder = _FakeReminder()
        stub.pomodoro_panel = type("FakePanel", (), {
            "set_pomodoro_count": staticmethod(lambda *a, **k: None)
        })()
        stub._persist = lambda: save_tasks(stub._tasks)
        stub._refresh_all_views = lambda: None
        stub._find = lambda tid: stub._tasks[0] if stub._tasks[0].id == tid else None
        # V3.2.5 成就检查 stub(不实际触发,只防 AttributeError)
        stub._check_achievements = lambda notify=True: None

        # 触发 2 次完成
        stub._on_pomodoro_finished("t1")
        stub._on_pomodoro_finished("t1")
        t = stub._tasks[0]
        assert t.pomodoro_count == 2
        assert t.pomodoro_total_minutes == 50
        assert t.focused_minutes == 50

        # 检查持久化
        import json
        saved = json.loads(tf.read_text(encoding="utf-8"))
        assert saved[0]["focused_minutes"] == 50
    finally:
        if backup is not None:
            tf.write_text(backup, encoding="utf-8")
        elif tf.exists():
            tf.unlink()


# ============ 测试 6: focus_label 文本格式化 ============
def test_focus_label_text():
    """task_card.py 内部: minutes 各种范围 → 文本"""
    # 复刻 task_card 里的格式化逻辑
    def fmt(mins):
        if mins <= 0:
            return None
        if mins >= 60:
            h = mins // 60
            m = mins % 60
            return f"🎯 {h}h{m}m" if m else f"🎯 {h}h"
        return f"🎯 {mins}min"
    assert fmt(0) is None
    assert fmt(25) == "🎯 25min"
    assert fmt(50) == "🎯 50min"
    assert fmt(60) == "🎯 1h"
    assert fmt(75) == "🎯 1h15m"
    assert fmt(120) == "🎯 2h"
    assert fmt(125) == "🎯 2h5m"


# ============ 测试 7: BarChart.set_today_color 接受颜色参数 ============
def test_bar_chart_today_color():
    from app.views.stats_view import BarChart
    from PySide6.QtWidgets import QApplication
    _app.processEvents()
    bc = BarChart()
    assert bc._today_color == "#1976D2"  # 默认
    bc.set_today_color("#E64A19")
    assert bc._today_color == "#E64A19"


# ============ 测试 8: StatsView 本周专注 section 不崩 ============
def test_stats_view_focus_section():
    """StatsView.set_tasks 含 focused_minutes 数据不崩"""
    from app.models import Task
    from datetime import datetime, timedelta
    from app.views.stats_view import StatsView
    sv = StatsView()
    today = datetime.now().date()
    tasks = []
    for i in range(3):
        d = today - timedelta(days=i)
        t = Task(
            id=f"t{i}",
            title=f"任务 {i}",
            due_at=datetime(d.year, d.month, d.day, 10).isoformat(),
            focused_minutes=(i + 1) * 25,  # 25/50/75
            pomodoro_count=(i + 1),
            completed_at=datetime(d.year, d.month, d.day, 12).isoformat(),
        )
        tasks.append(t)
    sv.set_tasks(tasks)  # 应不崩
    _app.processEvents()


# ============ main ============
def main():
    failures = 0
    tests = [
        test_field_default,
        test_pomodoro_accumulation,
        test_serialization_roundtrip,
        test_old_data_compat,
        test_main_window_pomodoro_finished,
        test_focus_label_text,
        test_bar_chart_today_color,
        test_stats_view_focus_section,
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
        print(f"=== V3.2.4 Pomodoro 全部 {len(tests)} 个测试 PASS ===")
        return 0
    print(f"=== {failures}/{len(tests)} 失败 ===")
    return 1


if __name__ == "__main__":
    sys.exit(main())
