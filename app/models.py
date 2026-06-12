"""任务数据模型"""
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


# 状态常量
PENDING = "pending"      # 未完成
COMPLETED = "completed"  # 已完成
EARLY = "early"          # 提前完成（截止前完成的）
OVERDUE = "overdue"      # 已过期未完成


@dataclass
class Task:
    """任务数据"""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    title: str = ""
    description: str = ""
    category: str = "默认"
    due_at: Optional[str] = None        # ISO 格式字符串，便于 JSON 序列化
    completed_at: Optional[str] = None
    reminder_minutes: int = 10          # 提前多少分钟提醒
    notified: bool = False              # 是否已经提醒过
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    # ===== V2.0 重复规则字段 =====
    repeat_rule: str = ""               # ""=不重复 / "daily" / "weekly:1,3,5" / "monthly:1,15"
    repeat_until: str = ""              # ISO date 字符串，重复截止日
    parent_id: str = ""                 # 自动生成实例指向模板的 id
    # ===== V2.3 番茄钟字段 =====
    pomodoro_count: int = 0             # 累计完成的番茄数
    pomodoro_total_minutes: int = 0     # 累计专注分钟数
    # ===== V3.2.4 任务关联番茄钟 — 显式 focused_minutes 字段(语义化别名)=====
    # 设计: 与 pomodoro_total_minutes 同步累加,但命名更直观,便于 stats / API 读
    focused_minutes: int = 0            # 番茄累计专注分钟(V3.2.4 起对外用这个)
    # ===== V2.7 优先级 + 标签字段 =====
    priority: int = 0                   # 0=无 / 1=低 / 2=中 / 3=高
    tags: list = field(default_factory=list)  # 标签列表, 例: ["#工作", "#学习"]

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        # 兼容老字段 + V2.0 新字段
        return cls(
            id=d.get("id") or uuid.uuid4().hex[:8],
            title=d.get("title", ""),
            description=d.get("description", ""),
            category=d.get("category", "默认"),
            due_at=d.get("due_at"),
            completed_at=d.get("completed_at"),
            reminder_minutes=int(d.get("reminder_minutes", 10)),
            notified=bool(d.get("notified", False)),
            created_at=d.get("created_at", datetime.now().isoformat(timespec="seconds")),
            repeat_rule=d.get("repeat_rule", ""),
            repeat_until=d.get("repeat_until", ""),
            parent_id=d.get("parent_id", ""),
            pomodoro_count=int(d.get("pomodoro_count", 0)),
            pomodoro_total_minutes=int(d.get("pomodoro_total_minutes", 0)),
            # V3.2.4
            focused_minutes=int(d.get("focused_minutes", 0)),
            # V2.7
            priority=int(d.get("priority", 0)),
            tags=list(d.get("tags", [])) if d.get("tags") else [],
        )

    # ===== V2.0 重复规则辅助方法 =====
    def is_repeat_template(self) -> bool:
        """是否为重复模板（有重复规则且不是自动生成的实例）"""
        return bool(self.repeat_rule) and not self.parent_id

    def is_repeat_instance(self) -> bool:
        """是否为自动生成的重复实例"""
        return bool(self.parent_id)

    def repeat_summary(self) -> str:
        """人类可读的重复规则描述（用于卡片显示）"""
        if not self.repeat_rule:
            return ""
        if self.repeat_rule == "daily":
            base = "🔁 每天"
        elif self.repeat_rule.startswith("weekly:"):
            wd_map = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "日"}
            days = self.repeat_rule.split(":", 1)[1]
            try:
                wds = [wd_map[int(x)] for x in days.split(",") if x.strip().isdigit() and int(x) in wd_map]
                base = f"🔁 每周 {'/'.join(wds) if wds else '?'}"
            except Exception:
                base = "🔁 每周"
        elif self.repeat_rule.startswith("monthly:"):
            ds = self.repeat_rule.split(":", 1)[1]
            try:
                days = [x for x in ds.split(",") if x.strip().isdigit() and 1 <= int(x) <= 31]
                base = f"🔁 每月 {','.join(days) if days else '?'} 号"
            except Exception:
                base = "🔁 每月"
        else:
            base = "🔁 自定义"
        if self.repeat_until:
            base += f" · 到 {self.repeat_until[:10]}"
        return base

    def get_due(self) -> Optional[datetime]:
        if not self.due_at:
            return None
        try:
            return datetime.fromisoformat(self.due_at)
        except Exception:
            return None

    def get_completed(self) -> Optional[datetime]:
        if not self.completed_at:
            return None
        try:
            return datetime.fromisoformat(self.completed_at)
        except Exception:
            return None

    def get_status(self) -> str:
        """根据当前时间计算状态"""
        if self.completed_at:
            due = self.get_due()
            done = self.get_completed()
            if due and done and done < due:
                return EARLY
            return COMPLETED
        due = self.get_due()
        if due and datetime.now() > due:
            return OVERDUE
        return PENDING

    def is_imminent(self, hours: int = 24) -> bool:
        """是否临近（默认 24 小时内）未完成"""
        if self.completed_at:
            return False
        due = self.get_due()
        if not due:
            return False
        delta = (due - datetime.now()).total_seconds()
        return 0 <= delta <= hours * 3600

    def is_today(self) -> bool:
        due = self.get_due()
        if not due:
            return False
        return due.date() == datetime.now().date()

    def is_this_week(self) -> bool:
        due = self.get_due()
        if not due:
            return False
        now = datetime.now()
        # 周一到周日
        week_start = now.date() - __import__("datetime").timedelta(days=now.weekday())
        from datetime import timedelta, date
        week_end = week_start + timedelta(days=6)
        return week_start <= due.date() <= week_end

    def is_this_month(self) -> bool:
        due = self.get_due()
        if not due:
            return False
        now = datetime.now()
        return due.year == now.year and due.month == now.month

    def days_until_due(self) -> Optional[int]:
        """距离截止还有多少天（向下取整）。负数表示已过期。"""
        due = self.get_due()
        if not due:
            return None
        delta = (due - datetime.now()).total_seconds()
        return int(delta // 86400)

    def time_str(self) -> str:
        """人类可读的"距离/已过时间"显示"""
        due = self.get_due()
        if not due:
            return "未设截止"
        st = self.get_status()
        if st == COMPLETED or st == EARLY:
            d = self.get_completed()
            if d:
                return f"截止 {due.strftime('%m-%d %H:%M')} · 完成于 {d.strftime('%m-%d %H:%M')}"
            return f"截止 {due.strftime('%m-%d %H:%M')}"
        sec = (due - datetime.now()).total_seconds()
        if sec < 0:
            m = int(-sec // 60)
            if m < 60: return f"已过期 {m} 分钟"
            if m < 1440: return f"已过期 {m // 60} 小时"
            return f"已过期 {m // 1440} 天"
        if sec < 3600:
            return f"{max(1, int(sec // 60))} 分钟后到期"
        if sec < 86400:
            return f"{int(sec // 3600)} 小时后到期"
        return f"截止 {due.strftime('%m-%d %H:%M')}"

    # ===== V2.7 优先级 + 标签辅助 =====
    def priority_label(self) -> str:
        """优先级文字(短)"""
        return {0: "", 1: "低", 2: "中", 3: "高"}.get(self.priority, "")

    def priority_color(self) -> str:
        """优先级对应色条颜色(V2.7 baseline 改:低=蓝/中=浅绿/高=橙)"""
        return {0: "#9E9E9E", 1: "#1976D2", 2: "#66BB6A", 3: "#EF6C00"}.get(self.priority, "#9E9E9E")

    def priority_badge(self) -> str:
        """优先级徽章(用于卡片标题前) - V2.7 baseline 改成只返回实心圆点"""
        return {1: "●", 2: "●", 3: "●"}.get(self.priority, "")

    def tags_str(self) -> str:
        """把 tags 列表格式化成空格分隔的字符串"""
        if not self.tags:
            return ""
        # 保证每个 tag 以 # 开头
        normalized = []
        for t in self.tags:
            t = str(t).strip()
            if not t:
                continue
            if not t.startswith("#"):
                t = "#" + t
            normalized.append(t)
        return " ".join(normalized)

    def parse_tags_input(self, text: str) -> list:
        """从输入框文本解析 tags(支持逗号/空格/井号分隔, 自动加 # 前缀)"""
        if not text:
            return []
        # 替换各种分隔符为空格
        sep = text.replace(",", " ").replace("，", " ").replace("、", " ").replace("#", " ")
        result = []
        seen = set()
        for w in sep.split():
            w = w.strip()
            if not w:
                continue
            if not w.startswith("#"):
                w = "#" + w
            if w.lower() in seen:
                continue
            seen.add(w.lower())
            result.append(w)
        return result
