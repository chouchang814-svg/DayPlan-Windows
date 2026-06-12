"""
V2.2.0 数据备份/恢复
- 导出：所有 tasks 序列化为带 schema_version 的 JSON
- 导入：解析 JSON → 弹"合并/替换"选择
- 自动备份：每天首次启动时把 tasks.json 复制到 backups/ 目录
"""
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from .models import Task
from .storage import tasks_file, data_dir


SCHEMA_VERSION = 1
APP_TAG = "DayPlan"


def export_to_file(tasks: List[Task], dest: Path) -> Tuple[bool, str]:
    """
    导出 tasks 到 dest 文件
    返回 (success, message)
    """
    try:
        payload = {
            "schema_version": SCHEMA_VERSION,
            "app": APP_TAG,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "task_count": len(tasks),
            "tasks": [t.to_dict() for t in tasks],
        }
        dest.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True, f"已导出 {len(tasks)} 条任务到\n{dest}"
    except Exception as e:
        return False, f"导出失败：{e}"


def import_from_file(src: Path) -> Tuple[bool, str, List[Task]]:
    """
    从 src 文件导入 tasks
    返回 (success, message, parsed_tasks)
    """
    try:
        raw = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return False, f"JSON 解析失败：{e}", []
    except Exception as e:
        return False, f"读取失败：{e}", []

    # 校验
    if not isinstance(raw, dict):
        return False, "文件格式错误：根必须是对象", []
    if raw.get("app") != APP_TAG:
        return False, f"文件不是 DayPlan 备份（app={raw.get('app')}）", []
    sv = raw.get("schema_version", 0)
    if sv > SCHEMA_VERSION:
        return False, f"备份版本过新（v{sv}），请升级 DayPlan", []
    tasks_raw = raw.get("tasks", [])
    if not isinstance(tasks_raw, list):
        return False, "文件格式错误：tasks 必须是数组", []

    try:
        tasks = [Task.from_dict(t) for t in tasks_raw]
    except Exception as e:
        return False, f"任务解析失败：{e}", []
    return True, f"成功解析 {len(tasks)} 条任务", tasks


def merge_tasks(local: List[Task], remote: List[Task]) -> Tuple[List[Task], int, int]:
    """
    合并本地和远端 tasks（按 id 去重）
    策略：远端优先（用户期望"云端是真相"）
    - 同 id → 远端覆盖
    - 新增 id → 加入
    - 远端没有但本地有 → 保留
    返回 (merged, added, updated)
    """
    local_by_id = {t.id: t for t in local}
    remote_by_id = {t.id: t for t in remote}
    added = 0
    updated = 0
    merged = []
    # 先放本地所有（按本地顺序）
    for t in local:
        if t.id in remote_by_id:
            # 同 id，用远端
            merged.append(remote_by_id[t.id])
            updated += 1
        else:
            merged.append(t)
    # 再加远端新增的
    for tid, t in remote_by_id.items():
        if tid not in local_by_id:
            merged.append(t)
            added += 1
    return merged, added, updated


# =================== 自动备份 ===================

def backups_dir() -> Path:
    d = data_dir() / "backups"
    d.mkdir(parents=True, exist_ok=True)
    return d


def auto_backup() -> Tuple[bool, str]:
    """
    把当前 tasks.json 复制到 backups/ 目录，文件名带日期
    每天只保留最新一份（避免堆积）
    """
    src = tasks_file()
    if not src.exists():
        return False, "没有 tasks.json 可备份"
    today = datetime.now().strftime("%Y-%m-%d")
    dest = backups_dir() / f"tasks_{today}.json"
    try:
        shutil.copy2(src, dest)
        return True, f"自动备份已保存到 {dest.name}"
    except Exception as e:
        return False, f"自动备份失败：{e}"


def list_backups() -> List[Path]:
    """列出所有自动备份，按日期倒序"""
    d = backups_dir()
    files = sorted(d.glob("tasks_*.json"), reverse=True)
    return files
