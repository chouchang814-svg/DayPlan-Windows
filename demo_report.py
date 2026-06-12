"""生成 V3.2.2 月度报告 HTML 示例, 用于 visual verification"""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import sys
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from datetime import datetime, timedelta
import random
from PySide6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication(sys.argv)

from app.models import Task
from app.report import ReportGenerator

# 构造 6 月数据: 30 个任务
random.seed(42)
today = datetime(2026, 6, 8)
tasks = []
for d in range(1, 31):
    n = random.choice([0, 1, 2, 3])  # 每天 0-3 个
    for i in range(n):
        due = datetime(2026, 6, d, 10 + i, 0)
        t = Task(
            id=f"demo_{d}_{i}",
            title=f"6月{d}日任务 #{i+1}",
            priority=random.choice([0, 1, 2, 2, 3, 3]),
            category=random.choice(["工作", "工作", "学习", "生活", "健康", "副业"]),
            due_at=due.isoformat(),
        )
        # 60% 完成率
        if random.random() < 0.6:
            # 80% 提前完成, 20% 准点
            if random.random() < 0.8:
                t.completed_at = (due - timedelta(hours=random.randint(1, 8))).isoformat()
            else:
                t.completed_at = (due + timedelta(hours=random.randint(0, 2))).isoformat()
        tasks.append(t)

# 再加一些"今天"高优先级任务(展示多样性)
tasks.append(Task(id="today1", title="开周会", priority=3, category="工作",
                  due_at=datetime(2026, 6, 8, 10, 0).isoformat(),
                  completed_at=datetime(2026, 6, 8, 9, 30).isoformat()))
tasks.append(Task(id="today2", title="月度回顾", priority=3, category="工作",
                  due_at=datetime(2026, 6, 8, 14, 0).isoformat()))
tasks.append(Task(id="today3", title="写 F3 PRD", priority=2, category="副业",
                  due_at=datetime(2026, 6, 8, 20, 0).isoformat()))

# 导出
gen = ReportGenerator(tasks, 2026, 6)
html = gen.generate_html()
out = r"C:\Users\Administrator\AI-Workspace\projects\dayplan\reports\2026-06.html"
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print(f"OK 报告已生成: {out}  ({len(html)//1024} KB)")
print(f"包含: {html.count('class=\"day-bar\"')} 个日柱, {html.count('<tr>')} 行任务表")
