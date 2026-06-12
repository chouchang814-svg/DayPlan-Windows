"""V2.11 快捷键集中配置 - 默认值 + 动作名 + 校验"""
from typing import Dict, List, Tuple

# V2.11 全部快捷键配置
# 格式: (action_id, default_key, category, label, description)
# action_id: 唯一标识
# default_key: 默认快捷键(QKeySequence 字符串)
# category: 分类(帮助弹窗分组用)
# label: 中文动作名
# description: 详细说明

SHORTCUTS_CONFIG: List[Tuple[str, str, str, str, str]] = [
    # === V2.7 baseline: 精简到 4 个核心快捷键 ===
    ("new_task",      "Ctrl+N", "📝 任务操作", "新建任务",     "在任何视图打开新建任务对话框"),
    ("search",        "Ctrl+F", "📝 任务操作", "搜索任务",     "打开搜索对话框,按标题/标签/分类"),
    ("view_done",     "Ctrl+6", "🔀 视图切换", "完成情况",     "切到完成情况(含已完成+已过期)"),
    ("view_calendar", "Ctrl+4", "🔀 视图切换", "日历视图",     "切到日历视图"),
]


# V2.11 F1 和 ? 都触发 help(为了方便不同用户习惯,? 永远是 help 备用)
# 不允许改的固定快捷键(系统级 + UI 标准)
RESERVED_KEYS = {"Esc", "Tab", "Enter", "Return", "Delete",
                 "Ctrl+C", "Ctrl+V", "Ctrl+X", "Ctrl+A", "Ctrl+Z"}


def get_default_key(action_id: str) -> str:
    """获取动作的默认快捷键"""
    for aid, key, *_ in SHORTCUTS_CONFIG:
        if aid == action_id:
            return key
    return ""


def get_action_label(action_id: str) -> str:
    """获取动作的中文名"""
    for aid, _, _, label, _ in SHORTCUTS_CONFIG:
        if aid == action_id:
            return label
    return action_id


def get_action_category(action_id: str) -> str:
    """获取动作的分类"""
    for aid, _, cat, _, _ in SHORTCUTS_CONFIG:
        if aid == action_id:
            return cat
    return ""


def get_action_description(action_id: str) -> str:
    """获取动作的详细说明"""
    for aid, _, _, _, desc in SHORTCUTS_CONFIG:
        if aid == action_id:
            return desc
    return ""


def get_default_dict() -> Dict[str, str]:
    """返回 {action_id: default_key} 字典"""
    return {aid: key for aid, key, *_ in SHORTCUTS_CONFIG}


def merge_with_defaults(user_dict: Dict[str, str]) -> Dict[str, str]:
    """
    V2.11 合并用户配置 + 默认值:
    - 用户字典里的覆盖默认
    - 缺失的用默认填充(新加动作时兼容老数据)
    - 不在 SHORTCUTS_CONFIG 里的 action_id 丢弃
    """
    out = get_default_dict()
    for k, v in (user_dict or {}).items():
        if k in out and v:
            out[k] = v
    return out


def check_conflicts(user_dict: Dict[str, str]) -> List[Tuple[str, str, str]]:
    """
    V2.11 检查冲突:
    返回 [(action_id_1, action_id_2, conflicting_key), ...] 列表
    """
    seen: Dict[str, str] = {}  # key -> action_id
    conflicts = []
    for aid, key in user_dict.items():
        if not key:
            continue
        if key in seen:
            conflicts.append((seen[key], aid, key))
        else:
            seen[key] = aid
    return conflicts


def check_reserved(key: str) -> bool:
    """检查快捷键是否在保留列表(系统级)"""
    # 简化:大小写不敏感比较
    return key.lower().strip() in {k.lower() for k in RESERVED_KEYS}


def get_all_actions() -> List[str]:
    """返回所有 action_id"""
    return [aid for aid, *_ in SHORTCUTS_CONFIG]
