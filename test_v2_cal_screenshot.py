"""V2.0 日历视图截图 - 直接跑"""
import os, sys, json
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from datetime import date
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont
from PySide6.QtCore import QTimer

# 准备数据
from app.models import Task
from app.storage import data_dir
df = data_dir()
test_file = df / "tasks.json"
test_tasks = [
    Task(title="陪妈妈去医院", category="生活", due_at="2026-06-07T14:30:00"),
    Task(title="大扫除", category="生活", due_at="2026-06-07T10:00:00"),
    Task(id="tpl_fit", title="健身打卡", category="健康",
         due_at="2026-06-07T18:00:00",
         repeat_rule="daily", repeat_until="2026-09-30"),
    Task(id="tpl_meet", title="晨会", category="工作",
         due_at="2026-06-08T09:00:00",
         repeat_rule="weekly:1,3,5", repeat_until="2026-12-31"),
    Task(title="重要客户提案", category="工作", due_at="2026-06-15T15:00:00"),
    Task(title="家庭聚餐", category="生活", due_at="2026-06-20T18:00:00"),
]
from app.repeat_generator import generate_instances
insts = generate_instances(test_tasks, today=date(2026, 6, 7), look_ahead_days=30)
test_tasks.extend(insts)
test_file.write_text(
    json.dumps([t.to_dict() for t in test_tasks], ensure_ascii=False, indent=2),
    encoding="utf-8"
)
print(f"写入 {len(test_tasks)} 个任务", flush=True)

app = QApplication(sys.argv)
app.setFont(QFont("Microsoft YaHei", 10))

# 不让 reminders timer 启动（避免事件循环卡死）
import app.reminder as rem_mod
rem_mod.ReminderService.start = lambda self: None

# 启动 MainWindow
from app.main_window import MainWindow
w = MainWindow()
w.show()

# 给一个超时 watchdog
def quit_app():
    print("WATCHDOG: 强制退出", flush=True)
    app.quit()
QTimer.singleShot(15000, quit_app)  # 15s 后强制退出

# 截图
import time
time.sleep(0.3)
for _ in range(5):
    app.processEvents()

# 切到 calendar
w._switch_view("calendar")
for _ in range(3):
    app.processEvents()
w.calendar_view.grab().save("test_v2_cal_month.png")
print(f"  test_v2_cal_month.png: {os.path.getsize('test_v2_cal_month.png')} bytes", flush=True)

# 周
w.calendar_view._set_mode("week")
for _ in range(3):
    app.processEvents()
w.calendar_view.grab().save("test_v2_cal_week.png")
print(f"  test_v2_cal_week.png: {os.path.getsize('test_v2_cal_week.png')} bytes", flush=True)

# 日
w.calendar_view._set_mode("day")
for _ in range(3):
    app.processEvents()
w.calendar_view.grab().save("test_v2_cal_day.png")
print(f"  test_v2_cal_day.png: {os.path.getsize('test_v2_cal_day.png')} bytes", flush=True)

# 全部视图
for view_name in ["day", "week", "month", "all", "done"]:
    w._switch_view(view_name)
    for _ in range(3):
        app.processEvents()
    fname = f"test_v2_cal_{view_name}.png"
    w.stack.currentWidget().grab().save(fname)
    print(f"  {fname}: {os.path.getsize(fname)} bytes", flush=True)

# 清理
test_file.write_text("[]", encoding="utf-8")
print("✅ 完成", flush=True)
