"""截图 V3.2.1.1 月视图 - 验证"今天"格样式"""
import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

import sys
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from datetime import date, datetime, timedelta
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSize

from app.views.calendar_grids import MonthGrid, WeekGrid
from app.models import Task, PENDING, COMPLETED, OVERDUE

_app = QApplication.instance() or QApplication(sys.argv)

# === 月视图截图 ===
today = date.today()
# 构造 6 月 8 号的任务
tasks = [
    Task(title="开周会", priority=2, category="工作",
         due_at=datetime(today.year, today.month, 8, 10, 0).isoformat()),
    Task(title="写月度回顾", priority=3, category="工作",
         due_at=datetime(today.year, today.month, 8, 14, 0).isoformat()),
    Task(title="买猫粮", priority=1, category="生活",
         due_at=datetime(today.year, today.month, 8, 19, 0).isoformat()),
    Task(title="跑步 5km", priority=0, category="健康",
         due_at=datetime(today.year, today.month, 9, 7, 0).isoformat()),
    Task(title="读代码大全", priority=1, category="学习",
         due_at=datetime(today.year, today.month, 10, 21, 0).isoformat()),
    Task(title="复盘本周", priority=2, category="工作",
         due_at=datetime(today.year, today.month, 12, 18, 0).isoformat()),
]

mg = MonthGrid()
mg.setFixedSize(QSize(1000, 700))
mg.set_reference_date(today.replace(day=1))
mg.set_selected(today)
mg.set_tasks(tasks)
mg.show()
_app.processEvents()
mg.repaint()
_app.processEvents()

mg.grab().save(r"C:\Users\Administrator\AI-Workspace\projects\dayplan\verify_month_pink.png")
print("OK 月视图截图 -> verify_month_pink.png")

# === 周视图截图 ===
wg = WeekGrid()
wg.setFixedSize(QSize(1100, 500))
wg.set_reference_date(today)
wg.set_selected(today)
wg.set_tasks(tasks)
wg.show()
_app.processEvents()
wg.repaint()
_app.processEvents()

wg.grab().save(r"C:\Users\Administrator\AI-Workspace\projects\dayplan\verify_week_pink.png")
print("OK 周视图截图 -> verify_week_pink.png")

print(f"今天 = {today}")
