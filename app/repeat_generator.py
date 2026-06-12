"""
V2.0 任务重复生成器
===================
扫描所有"重复模板"（有 repeat_rule 且不是自动生成的实例），
根据 repeat_rule 生成未来 N 天的实例，避免重复生成。

repeat_rule 格式:
- ""              → 不重复
- "daily"         → 每天
- "weekly:1,3,5"  → 每周一、三、五
- "monthly:1,15"  → 每月 1 号、15 号
"""
from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import List, Dict, Set, Tuple
import uuid

from .models import Task


# ---------- 规则解析 ----------

def parse_repeat_rule(rule: str) -> Tuple[str, list]:
    """
    把 repeat_rule 字符串解析为 (类型, 列表)
    例:
      "daily"           → ("daily", [])
      "weekly:1,3,5"    → ("weekly", [1, 3, 5])
      "monthly:1,15"    → ("monthly", [1, 15])
      ""                → ("none", [])
    解析失败一律返回 ("none", [])
    """
    if not rule:
        return ("none", [])
    if rule == "daily":
        return ("daily", [])
    if rule.startswith("weekly:"):
        try:
            days = [int(x) for x in rule.split(":", 1)[1].split(",") if x.strip()]
            days = [d for d in days if 1 <= d <= 7]
            return ("weekly", days) if days else ("none", [])
        except Exception:
            return ("none", [])
    if rule.startswith("monthly:"):
        try:
            days = [int(x) for x in rule.split(":", 1)[1].split(",") if x.strip()]
            days = [d for d in days if 1 <= d <= 31]
            return ("monthly", days) if days else ("none", [])
        except Exception:
            return ("none", [])
    return ("none", [])


# ---------- 日期迭代 ----------

def _template_due_time(tpl: Task) -> Tuple[int, int]:
    """取出模板 due_at 的 (时, 分)，缺省 (9, 0)。"""
    d = tpl.get_due()
    if d:
        return (d.hour, d.minute)
    return (9, 0)


def _make_datetime(d: date, hh: int, mm: int) -> datetime:
    return datetime(d.year, d.month, d.day, hh, mm)


def _instance_id(tpl_id: str, d: date) -> str:
    """根据模板 id + 日期生成稳定实例 id（16 字符 hex）。"""
    raw = f"{tpl_id}-{d.isoformat()}"
    return uuid.uuid5(uuid.NAMESPACE_DNS, raw).hex[:16]


def _instance_due_date(d: datetime) -> date:
    return d.date()


def iterate_due_dates(
    tpl: Task,
    start: date,
    end: date,
) -> List[date]:
    """
    给定一个模板 + 起始/结束日期，返回 [start, end] 范围内所有应生成的日期列表。
    受 repeat_until 限制。
    """
    rtype, rparams = parse_repeat_rule(tpl.repeat_rule)
    if rtype == "none":
        return []

    # 截止日
    if tpl.repeat_until:
        try:
            until = datetime.fromisoformat(tpl.repeat_until).date()
            if until < end:
                end = until
        except Exception:
            pass

    if end < start:
        return []

    dates: List[date] = []
    cur = start
    if rtype == "daily":
        while cur <= end:
            dates.append(cur)
            cur = cur + timedelta(days=1)
    elif rtype == "weekly":
        # rparams: [1..7] (1=周一, 7=周日)
        while cur <= end:
            # Python: weekday() 0=周一..6=周日，转成 1..7
            wd = cur.weekday() + 1
            if wd in rparams:
                dates.append(cur)
            cur = cur + timedelta(days=1)
    elif rtype == "monthly":
        # rparams: [1..31]
        while cur <= end:
            for day in rparams:
                try:
                    d = date(cur.year, cur.month, day)
                    if start <= d <= end:
                        dates.append(d)
                except ValueError:
                    # 例：2 月 30 号不存在
                    pass
            # 下个月
            if cur.month == 12:
                cur = date(cur.year + 1, 1, 1)
            else:
                cur = date(cur.year, cur.month + 1, 1)

    # 去重 + 排序
    return sorted(set(dates))


# ---------- 主入口 ----------

def generate_instances(
    tasks: List[Task],
    today: date | None = None,
    look_ahead_days: int = 60,
) -> List[Task]:
    """
    扫描 tasks 中所有"重复模板"，生成未来 look_ahead_days 天内应该出现但尚未生成的实例。
    返回要新增的实例列表（不修改原列表）。

    设计要点：
    - 模板本身保留（用户能看到自己创建的任务源）
    - 实例的 due_at = 模板的 (时, 分) + 目标日期
    - 实例 id 由 parent_id + 日期唯一确定（重复调用不会冲突）
    - 已存在的实例跳过（按 (parent_id, due_date) 去重）
    """
    if today is None:
        today = date.today()

    end = today + timedelta(days=look_ahead_days)

    # 收集现有实例的 (parent_id, due_date) 用于去重
    existing: Set[Tuple[str, date]] = set()
    for t in tasks:
        if t.is_repeat_instance():
            d = t.get_due()
            if d:
                existing.add((t.parent_id, _instance_due_date(d)))

    templates = [t for t in tasks if t.is_repeat_template()]

    new_instances: List[Task] = []
    for tpl in templates:
        hh, mm = _template_due_time(tpl)
        for d in iterate_due_dates(tpl, today, end):
            key = (tpl.id, d)
            if key in existing:
                continue
            # 生成实例
            inst = Task(
                id=_instance_id(tpl.id, d),
                title=tpl.title,
                description=tpl.description,
                category=tpl.category,
                due_at=_make_datetime(d, hh, mm).isoformat(timespec="seconds"),
                completed_at=None,
                reminder_minutes=tpl.reminder_minutes,
                notified=False,
                created_at=tpl.created_at,
                repeat_rule="",            # 实例不重复
                repeat_until="",
                parent_id=tpl.id,
            )
            new_instances.append(inst)
            existing.add(key)

    return new_instances


def sync_repeat_templates(tasks: List[Task]) -> List[Task]:
    """
    同步所有重复模板：
    - 返回一个新的 task 列表，原列表不变
    - 已生成 + 已完成的实例：保留
    - 模板 due_at 改了之后：旧的未完成实例自动作废（删除或标完成?）
      简化策略：不动历史实例，只生成新的
    """
    return generate_instances(tasks)


# ---------- 模板操作辅助 ----------

def propagate_template_change(
    tasks: List[Task],
    template_id: str,
) -> List[Task]:
    """
    当用户编辑模板（标题/分类/时间变了）时，删除该模板派生的所有未完成实例。
    下次 generate_instances 会按新模板重新生成。
    返回新的 task 列表。
    """
    return [
        t for t in tasks
        if not (t.parent_id == template_id and not t.completed_at)
    ]


def delete_template_and_instances(
    tasks: List[Task],
    template_id: str,
) -> List[Task]:
    """删除模板及其所有实例（含已完成）"""
    return [t for t in tasks if t.id != template_id and t.parent_id != template_id]
