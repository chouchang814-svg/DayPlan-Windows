"""
V3.2.3 用户自定义任务模板
=========================
区别于 templates.py 里的"预置 10 套",这是用户自建模板:
  - 数据存到 %APPDATA%/DayPlan/user_templates.json
  - 接口: 增/删/改/查/导入/导出
  - 模板 = 名字 + emoji + 分类 + (一组子任务)+ 重复规则

数据模型:
  {
    "version": 1,
    "templates": [
      {
        "id": "u_xxxxx",
        "name": "每日晨间流程",
        "emoji": "🌅",
        "description": "...",
        "category": "个人成长",
        "items": [{"title": "...", "hour": 7, "minute": 0, "description": "..."}],
        "repeat_rule": "daily",
        "created_at": "2026-06-08T12:00:00"
      }
    ]
  }
"""
from __future__ import annotations
import json
import os
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Optional

from .storage import data_dir
from .models import Task


@dataclass
class UserTemplateItem:
    """模板里的一个子任务"""
    title: str
    hour: int = 9
    minute: int = 0
    description: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "UserTemplateItem":
        return cls(
            title=d.get("title", ""),
            hour=int(d.get("hour", 9)),
            minute=int(d.get("minute", 0)),
            description=d.get("description", ""),
        )


@dataclass
class UserTemplate:
    """用户自建模板(可生成 N 个任务)"""
    name: str
    emoji: str = "📝"
    description: str = ""
    category: str = "默认"
    items: List[UserTemplateItem] = field(default_factory=list)
    repeat_rule: str = ""           # "daily" / "weekly:1,3,5" / "monthly:1" / ""
    id: str = field(default_factory=lambda: "u_" + uuid.uuid4().hex[:8])
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "emoji": self.emoji,
            "description": self.description,
            "category": self.category,
            "items": [it.to_dict() for it in self.items],
            "repeat_rule": self.repeat_rule,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "UserTemplate":
        return cls(
            id=d.get("id") or ("u_" + uuid.uuid4().hex[:8]),
            name=d.get("name", "未命名模板"),
            emoji=d.get("emoji", "📝"),
            description=d.get("description", ""),
            category=d.get("category", "默认"),
            items=[UserTemplateItem.from_dict(x) for x in d.get("items", [])],
            repeat_rule=d.get("repeat_rule", ""),
            created_at=d.get("created_at", datetime.now().isoformat(timespec="seconds")),
        )

    def repeat_summary(self) -> str:
        """人类可读的重复规则描述"""
        if not self.repeat_rule:
            return "一次性"
        if self.repeat_rule == "daily":
            return "🔁 每天"
        if self.repeat_rule.startswith("weekly:"):
            wd_map = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "日"}
            days = self.repeat_rule.split(":", 1)[1]
            try:
                wds = [f"周{wd_map[int(x)]}" for x in days.split(",") if x.strip().isdigit() and int(x) in wd_map]
                return f"🔁 每周 {'/'.join(wds) if wds else '?'}"
            except Exception:
                return "🔁 每周"
        if self.repeat_rule.startswith("monthly:"):
            ds = self.repeat_rule.split(":", 1)[1]
            return f"🔁 每月 {ds} 号"
        return "🔁 自定义"

    def apply_to(self, target_date: Optional[date] = None) -> List[Task]:
        """把模板展开成 Task 列表(给那一天生成所有子任务)"""
        if target_date is None:
            target_date = date.today()
        tasks: List[Task] = []
        for item in self.items:
            t = Task()
            t.title = item.title
            t.category = self.category
            t.description = item.description
            t.due_at = datetime(
                target_date.year, target_date.month, target_date.day,
                item.hour, item.minute
            ).isoformat(timespec="seconds")
            t.repeat_rule = self.repeat_rule
            # 重复到 90 天后(简单起见,固定)
            if self.repeat_rule:
                t.repeat_until = (target_date + timedelta(days=90)).isoformat()
            tasks.append(t)
        return tasks


class UserTemplateStore:
    """V3.2.3 用户模板存储"""

    FILE_NAME = "user_templates.json"
    SCHEMA_VERSION = 1

    def __init__(self):
        self.file_path: Path = data_dir() / self.FILE_NAME
        self._templates: List[UserTemplate] = []
        self._load()

    # ============ 文件 IO ============
    def _load(self):
        if not self.file_path.exists():
            self._templates = []
            return
        try:
            raw = json.loads(self.file_path.read_text(encoding="utf-8"))
            self._templates = [UserTemplate.from_dict(x) for x in raw.get("templates", [])]
        except Exception:
            # 文件损坏:备份并重置(避免反复抛错)
            try:
                bak = self.file_path.with_suffix(".json.bak")
                self.file_path.replace(bak)
            except Exception:
                pass
            self._templates = []

    def _save(self) -> bool:
        """写盘。返回 True 成功"""
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": self.SCHEMA_VERSION,
                "templates": [t.to_dict() for t in self._templates],
            }
            self.file_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return True
        except Exception as e:
            print(f"[UserTemplateStore] 保存失败: {e}")
            return False

    # ============ CRUD ============
    def list_all(self) -> List[UserTemplate]:
        """返回所有用户模板(副本,排序:最新创建在前)"""
        return sorted(self._templates, key=lambda t: t.created_at, reverse=True)

    def get(self, template_id: str) -> Optional[UserTemplate]:
        for t in self._templates:
            if t.id == template_id:
                return t
        return None

    def add(self, template: UserTemplate) -> bool:
        """新增。返回是否成功"""
        if not template.name.strip():
            return False
        if not template.items:
            return False  # 空模板不允许
        # 防止 id 重复
        if any(t.id == template.id for t in self._templates):
            template.id = "u_" + uuid.uuid4().hex[:8]
        self._templates.append(template)
        return self._save()

    def update(self, template: UserTemplate) -> bool:
        for i, t in enumerate(self._templates):
            if t.id == template.id:
                self._templates[i] = template
                return self._save()
        return False

    def delete(self, template_id: str) -> bool:
        before = len(self._templates)
        self._templates = [t for t in self._templates if t.id != template_id]
        if len(self._templates) < before:
            return self._save()
        return False

    def clear(self) -> bool:
        """清空所有(谨慎使用)"""
        self._templates = []
        return self._save()

    # ============ 导入/导出 ============
    def export_to_file(self, path: str) -> bool:
        """导出全部模板到 JSON 文件"""
        try:
            payload = {
                "version": self.SCHEMA_VERSION,
                "exported_at": datetime.now().isoformat(timespec="seconds"),
                "templates": [t.to_dict() for t in self._templates],
            }
            Path(path).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return True
        except Exception as e:
            print(f"[UserTemplateStore] 导出失败: {e}")
            return False

    def import_from_file(self, path: str, merge: bool = True) -> int:
        """
        从 JSON 文件导入模板。
          - merge=True:  追加(同 id 跳过)
          - merge=False: 替换全部
        返回成功导入的数量
        """
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            incoming = [UserTemplate.from_dict(x) for x in raw.get("templates", [])]
            if not merge:
                self._templates = []
            existing_ids = {t.id for t in self._templates}
            added = 0
            for t in incoming:
                if t.id in existing_ids:
                    # 重生 id 避免冲突
                    t.id = "u_" + uuid.uuid4().hex[:8]
                self._templates.append(t)
                added += 1
            if added:
                self._save()
            return added
        except Exception as e:
            print(f"[UserTemplateStore] 导入失败: {e}")
            return 0

    def __len__(self) -> int:
        return len(self._templates)
