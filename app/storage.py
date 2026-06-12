"""JSON 持久化存储"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import List
from .models import Task


def data_dir() -> Path:
    """获取数据目录：%APPDATA%/DayPlan"""
    appdata = os.environ.get("APPDATA")
    if appdata:
        d = Path(appdata) / "DayPlan"
    else:
        d = Path.home() / ".dayplan"
    d.mkdir(parents=True, exist_ok=True)
    return d


def tasks_file() -> Path:
    return data_dir() / "tasks.json"


def _make_seed_tasks() -> List[Task]:
    """V3.0.6 首次启动示例任务(覆盖 9 饼 3 维,部分完成部分未完成)

    设计: 9 个任务均匀分布在 (日/周/月) × (高/中/低)
    - 让首次启动就能看到 9 饼都有数据,有视觉效果
    - 用户清空后(tasks.json 存在但=[])不会自动加回
    """
    now = datetime.now().replace(hour=10, minute=0, second=0, microsecond=0)
    today = now.date()
    monday = today - timedelta(days=today.weekday())
    # 周末的下周一
    next_monday = monday + timedelta(days=7)
    # 下下周一(用于月视图的下周)
    after_monday = next_monday + timedelta(days=7)

    seeds = [
        # 日 + 高
        ("晨跑 30 分钟", 3, today, False),
        ("写周报", 3, today, True),
        # 日 + 中
        ("整理会议纪要", 2, today, False),
        # 日 + 低
        ("回邮件 3 封", 1, today, True),
        # 周 + 高
        ("完成项目设计稿", 3, next_monday, False),
        ("看 1 本书前 3 章", 3, monday + timedelta(days=4), True),
        # 周 + 中
        ("学英语 30 分钟", 2, monday + timedelta(days=2), True),
        ("整理书架", 2, monday + timedelta(days=5), False),
        # 周 + 低
        ("买生日礼物", 1, monday + timedelta(days=3), False),
        # 月 + 高
        ("体检预约", 3, after_monday + timedelta(days=2), False),
        # 月 + 中
        ("月度复盘", 2, after_monday + timedelta(days=5), False),
        # 月 + 低
        ("看一部电影", 1, after_monday + timedelta(days=10), True),
    ]
    out = []
    for title, prio, d, completed in seeds:
        due_dt = datetime.combine(d, datetime.min.time()).replace(hour=10)
        t = Task(
            id=f"seed_{title[:4]}_{prio}_{d.day}",
            title=title,
            priority=prio,
            category="示例",
            due_at=due_dt.isoformat(),
        )
        if completed:
            t.completed_at = due_dt.isoformat()
        out.append(t)
    return out


def load_tasks() -> List[Task]:
    """加载任务。V3.0.6:文件不存在时(全新用户)自动写示例任务"""
    p = tasks_file()
    if not p.exists():
        # 全新用户 → 写 12 个示例任务,让 9 饼首次启动就有数据
        seed = _make_seed_tasks()
        save_tasks(seed)
        return seed
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        return [Task.from_dict(t) for t in raw]
    except Exception:
        return []


def save_tasks(tasks: List[Task]) -> None:
    p = tasks_file()
    p.write_text(
        json.dumps([t.to_dict() for t in tasks], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def settings_file() -> Path:
    return data_dir() / "settings.json"


def load_settings() -> dict:
    p = settings_file()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    p = settings_file()
    p.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
