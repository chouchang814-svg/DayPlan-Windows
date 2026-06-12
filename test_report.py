"""V3.2.2 月度回顾报告 - 单元测试

覆盖:
  1. ReportGenerator 构造 + 过滤本月任务
  2. KPI 统计正确(总数/完成/率/日均)
  3. 每日完成趋势数组
  4. 优先级分布
  5. 分类分布
  6. 任务清单排序
  7. HTML 渲染 - 必含关键元素(KPI/趋势/饼图/分类/表格)
  8. HTML 转义 - 标题里有 < > & 不破坏报告
  9. 空月份处理
 10. 写盘 + 文件存在
"""
import os
import sys
import json
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from datetime import datetime, date
from PySide6.QtWidgets import QApplication

_app = QApplication.instance() or QApplication(sys.argv)


def _mk_task(title, year, month, day, status="pending", priority=0,
             category="默认", completed_at=None):
    """快速构造 Task"""
    from app.models import Task, COMPLETED, EARLY, OVERDUE
    due = datetime(year, month, day, 10, 0).isoformat()
    t = Task(
        id=f"t_{title}_{day}",
        title=title,
        priority=priority,
        category=category,
        due_at=due,
    )
    if status == "completed":
        t.completed_at = completed_at or due
    elif status == "early":
        t.completed_at = completed_at or datetime(year, month, day, 8, 0).isoformat()
    elif status == "overdue":
        t.completed_at = None
    return t


# ============ 测试 1: 构造 + 过滤 ============
def test_construct_and_filter():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("本月", 2026, 6, 8, "completed"),
        _mk_task("上月", 2026, 5, 31, "completed"),
        _mk_task("下月", 2026, 7, 1, "pending"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    assert len(g.month_tasks) == 1, f"应过滤出 1 条 6 月任务, got {len(g.month_tasks)}"
    assert g.month_tasks[0].title == "本月"


# ============ 测试 2: KPI 统计 ============
def test_kpi_stats():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("a", 2026, 6, 1, "completed"),
        _mk_task("b", 2026, 6, 2, "completed"),
        _mk_task("c", 2026, 6, 3, "early"),
        _mk_task("d", 2026, 6, 20, "pending"),  # 未来:PENDING
        _mk_task("e", 2026, 6, 5, "overdue"),   # 已过期未完成
    ]
    g = ReportGenerator(tasks, 2026, 6)
    s = g._stats()
    assert s["total"] == 5
    assert s["completed"] == 3, f"completed+early 都算完成, got {s['completed']}"
    assert s["early"] == 1
    assert s["overdue"] == 1
    assert abs(s["rate"] - 60.0) < 0.1, f"rate 应 60%, got {s['rate']}"
    assert s["days"] == 30  # 6 月 30 天
    # 日均 = 3 / 30 = 0.1
    assert abs(s["avg"] - 0.1) < 0.01, f"avg 应 0.1, got {s['avg']}"


# ============ 测试 3: 每日完成趋势 ============
def test_daily_completion():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("a", 2026, 6, 1, "completed"),
        _mk_task("b", 2026, 6, 1, "early"),  # 同一天 2 个
        _mk_task("c", 2026, 6, 5, "completed"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    daily = g._daily_completion()
    assert len(daily) == 30
    assert daily[0] == 2, f"6/1 应 2 个, got {daily[0]}"
    assert daily[4] == 1, f"6/5 应 1 个, got {daily[4]}"
    assert sum(daily[5:]) == 0


# ============ 测试 4: 优先级分布 ============
def test_priority_distribution():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("a", 2026, 6, 1, priority=3),
        _mk_task("b", 2026, 6, 2, priority=3),
        _mk_task("c", 2026, 6, 3, priority=2),
        _mk_task("d", 2026, 6, 4, priority=0),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    prio = g._priority_distribution()
    prio_dict = dict(prio)
    assert prio_dict == {3: 2, 2: 1, 0: 1}, f"got {prio_dict}"


# ============ 测试 5: 分类分布 ============
def test_category_distribution():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("a", 2026, 6, 1, "completed", category="工作"),
        _mk_task("b", 2026, 6, 2, "completed", category="工作"),
        _mk_task("c", 2026, 6, 3, "early", category="学习"),
        _mk_task("d", 2026, 6, 4, "pending", category="生活"),  # 未完成不计入
    ]
    g = ReportGenerator(tasks, 2026, 6)
    cats = g._category_distribution()
    cats_dict = dict(cats)
    assert cats_dict == {"工作": 2, "学习": 1}, f"got {cats_dict}"
    # 排序:工作(2) > 学习(1)
    assert cats[0][0] == "工作"


# ============ 测试 6: 任务清单排序 ============
def test_completed_tasks_sorted():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("late", 2026, 6, 10, "completed",
                 completed_at=datetime(2026, 6, 10, 18, 0).isoformat()),
        _mk_task("early", 2026, 6, 5, "early",
                 completed_at=datetime(2026, 6, 5, 8, 0).isoformat()),
        _mk_task("mid", 2026, 6, 7, "completed",
                 completed_at=datetime(2026, 6, 7, 12, 0).isoformat()),
        _mk_task("pending", 2026, 6, 8, "pending"),  # 不应出现
    ]
    g = ReportGenerator(tasks, 2026, 6)
    done = g._completed_tasks_sorted()
    assert len(done) == 3
    # 排序按 completed_at 升序
    assert done[0].title == "early"
    assert done[1].title == "mid"
    assert done[2].title == "late"


# ============ 测试 7: HTML 渲染关键元素 ============
def test_html_has_key_elements():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("开会", 2026, 6, 1, "completed", priority=3, category="工作"),
        _mk_task("写文档", 2026, 6, 5, "early", priority=2, category="工作"),
        _mk_task("买猫粮", 2026, 6, 8, "completed", priority=1, category="生活"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    html = g.generate_html()
    # 标题
    assert "2026 年 6月" in html or "2026 年 6 月" in html, "缺月份标题"
    # KPI
    assert "总任务数" in html
    assert "已完成" in html
    assert "完成率" in html
    assert "日均完成" in html
    # 趋势
    assert "每日完成趋势" in html
    assert 'class="day-bar"' in html
    assert html.count('class="day-bar"') == 30, f"6 月应 30 个柱, got {html.count('class=\"day-bar\"')}"
    # 饼图
    assert "优先级分布" in html
    assert "<svg" in html
    assert "<path" in html
    # 分类
    assert "分类完成排行" in html
    assert "工作" in html
    assert "生活" in html
    # 清单
    assert "本月已完成任务" in html
    assert "开会" in html
    assert "买猫粮" in html.split("本月已完成任务")[1], "已完成的买猫粮应在清单"
    # pending 不应出现在清单里(测试用例里没有 pending 了,但验证逻辑)
    # footer
    assert "DayPlan" in html
    # 任务完成时间
    assert "06-01" in html or "06-05" in html


# ============ 测试 8: HTML 转义 ============
def test_html_escape():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("<script>alert(1)</script> & 'quote'", 2026, 6, 1, "completed"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    html = g.generate_html()
    # 不应含未转义的 <script>
    assert "<script>alert" not in html, "任务标题里的 < 应被转义"
    # 应含转义后的实体
    assert "&lt;script&gt;" in html
    assert "&amp;" in html


# ============ 测试 9: 空月份 ============
def test_empty_month():
    from app.report import ReportGenerator
    g = ReportGenerator([], 2026, 6)
    html = g.generate_html()
    # KPI 全 0
    assert "0.0%" in html or "0%" in html
    # 不崩就行
    assert "<!DOCTYPE html>" in html
    assert "DayPlan" in html


# ============ 测试 10: 写盘 + 文件存在 ============
def test_write_to_file():
    from app.report import ReportGenerator
    tasks = [
        _mk_task("a", 2026, 6, 1, "completed"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    html = g.generate_html()
    # 写临时文件
    with tempfile.NamedTemporaryFile(mode="w", suffix=".html",
                                     delete=False, encoding="utf-8") as f:
        f.write(html)
        tmp = f.name
    try:
        assert os.path.exists(tmp)
        with open(tmp, encoding="utf-8") as f:
            content = f.read()
        assert len(content) > 1000, f"HTML 应 > 1KB, got {len(content)}"
        assert "<!DOCTYPE html>" in content
    finally:
        os.unlink(tmp)


# ============ 测试 11: 跨月边界 ============
def test_cross_month_boundary():
    """验证:1 月 / 12 月边界日期计算正确"""
    from app.report import ReportGenerator
    # 1 月(31 天)
    g1 = ReportGenerator([], 2026, 1)
    assert g1._stats()["days"] == 31
    # 2 月非闰年(28 天)
    g2 = ReportGenerator([], 2026, 2)
    assert g2._stats()["days"] == 28
    # 2 月闰年(29 天)
    g2l = ReportGenerator([], 2024, 2)
    assert g2l._stats()["days"] == 29
    # 12 月(31 天,边界)
    g12 = ReportGenerator([], 2026, 12)
    assert g12._stats()["days"] == 31
    # 12 月日均 = N / 31
    tasks = [_mk_task(f"t{i}", 2026, 12, i + 1, "completed") for i in range(31)]
    g12b = ReportGenerator(tasks, 2026, 12)
    assert g12b._stats()["days"] == 31
    assert g12b._stats()["completed"] == 31
    assert abs(g12b._stats()["avg"] - 1.0) < 0.01


# ============ 测试 12: SVG 圆环无 0 任务崩 ============
def test_priority_svg_with_single():
    """所有任务同优先级时 SVG 仍正常"""
    from app.report import ReportGenerator
    tasks = [_mk_task("a", 2026, 6, 1, "completed", priority=2)]
    g = ReportGenerator(tasks, 2026, 6)
    html = g.generate_html()
    # 不崩 + SVG 含
    assert "<svg" in html
    assert "<path" in html


# ============ 测试 13: 报告生成可用日期非本月 ============
def test_other_month():
    """上个月数据不应出现在本月报告里"""
    from app.report import ReportGenerator
    tasks = [
        _mk_task("5月任务", 2026, 5, 31, "completed"),
        _mk_task("6月任务", 2026, 6, 1, "completed"),
    ]
    g = ReportGenerator(tasks, 2026, 6)
    html = g.generate_html()
    assert "5月任务" not in html, "5 月任务不应在 6 月报告里"
    assert "6月任务" in html


# ============ main ============
def main():
    failures = 0
    tests = [
        test_construct_and_filter,
        test_kpi_stats,
        test_daily_completion,
        test_priority_distribution,
        test_category_distribution,
        test_completed_tasks_sorted,
        test_html_has_key_elements,
        test_html_escape,
        test_empty_month,
        test_write_to_file,
        test_cross_month_boundary,
        test_priority_svg_with_single,
        test_other_month,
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
        print(f"=== V3.2.2 Report 全部 {len(tests)} 个测试 PASS ===")
        return 0
    print(f"=== {failures}/{len(tests)} 失败 ===")
    return 1


if __name__ == "__main__":
    sys.exit(main())
