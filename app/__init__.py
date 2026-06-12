"""DayPlan - 你的工作计划小助手"""
import json
import os
from pathlib import Path

APP_NAME = "DayPlan"
APP_VERSION = "3.3.1"


# ============ V3.1 启动日志(供 main_window 密码诊断)============
def _app_log_startup(msg: str) -> None:
    """V3.1 把启动日志写到与 main.py 同一文件(~/dayplan_startup.log)"""
    try:
        from datetime import datetime
        with open(os.path.expanduser("~/dayplan_startup.log"), "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {msg}\n")
    except Exception:
        pass


# ============ V2.8 主题模式(全局变量)============
_current_mode = "light"  # 默认明亮
_mode_listeners = []  # 主题切换监听器列表


def theme_mode() -> str:
    """获取当前主题模式(明亮/暗夜)"""
    return _current_mode


def set_theme_mode(mode: str) -> None:
    """设置主题模式,触发监听器"""
    global _current_mode
    if mode not in ("light", "dark"):
        return
    if mode == _current_mode:
        return
    _current_mode = mode
    for fn in list(_mode_listeners):
        try:
            fn(mode)
        except Exception:
            pass


def on_theme_change(fn):
    """注册主题切换监听器"""
    _mode_listeners.append(fn)
    return fn


# ============ V2.11 快捷键持久化 ============
def save_shortcuts(shortcuts_dict: dict) -> None:
    """V2.11 保存用户自定义快捷键到 user_prefs.json"""
    prefs = load_user_prefs()
    prefs["shortcuts"] = dict(shortcuts_dict or {})
    save_user_prefs(prefs)


def load_shortcuts() -> dict:
    """V2.11 读 user_prefs.shortcuts(返回 {action_id: key} 字典)"""
    from .shortcuts_config import get_default_dict
    prefs = load_user_prefs()
    user_dict = prefs.get("shortcuts", {}) or {}
    # 合并默认值,确保所有 action 都有
    default = get_default_dict()
    out = dict(default)
    for k, v in user_dict.items():
        if k in default and v:
            out[k] = v
    return out


def reset_shortcuts() -> None:
    """V2.11 重置为默认快捷键(从 user_prefs.json 删除 shortcuts)"""
    prefs = load_user_prefs()
    if "shortcuts" in prefs:
        del prefs["shortcuts"]
    save_user_prefs(prefs)


# ============ V2.12 浮窗位置 + 透明度持久化 ============
def save_floating_position(x: int, y: int) -> None:
    """V2.12 保存浮窗位置到 user_prefs.json"""
    prefs = load_user_prefs()
    prefs["floating_position"] = {"x": int(x), "y": int(y)}
    save_user_prefs(prefs)


def load_floating_position():
    """V2.12 读浮窗位置,返回 (x, y) 或 None(从未保存过)"""
    prefs = load_user_prefs()
    pos = prefs.get("floating_position")
    if not pos or not isinstance(pos, dict):
        return None
    if "x" not in pos or "y" not in pos:
        return None
    try:
        return (int(pos["x"]), int(pos["y"]))
    except (TypeError, ValueError):
        return None


def save_floating_opacity(opacity: int) -> None:
    """V2.12 保存浮窗透明度(50-100)到 user_prefs.json"""
    opacity = max(50, min(100, int(opacity)))
    prefs = load_user_prefs()
    prefs["floating_opacity"] = opacity
    save_user_prefs(prefs)


def load_floating_opacity() -> int:
    """V2.12 读浮窗透明度,默认 100(不透明)"""
    prefs = load_user_prefs()
    op = prefs.get("floating_opacity")
    try:
        op = int(op)
        return max(50, min(100, op))
    except (TypeError, ValueError):
        return 100


def reset_floating() -> None:
    """V2.12 重置浮窗位置和透明度(下次启动回到默认)"""
    prefs = load_user_prefs()
    changed = False
    if "floating_position" in prefs:
        del prefs["floating_position"]
        changed = True
    if "floating_opacity" in prefs:
        del prefs["floating_opacity"]
        changed = True
    if changed:
        save_user_prefs(prefs)


# ============ V2.16 任务手动排序(拖拽)持久化 ============
def save_task_order(view_key: str, ordered_ids: list) -> None:
    """V2.16 保存用户在某视图的任务顺序(ordered_ids 是任务 id 列表)"""
    prefs = load_user_prefs()
    if "task_order" not in prefs or not isinstance(prefs.get("task_order"), dict):
        prefs["task_order"] = {}
    prefs["task_order"][view_key] = list(ordered_ids or [])
    save_user_prefs(prefs)


def load_task_order(view_key: str) -> list:
    """V2.16 读某视图的任务顺序,返回 id 列表(无则空列表)"""
    prefs = load_user_prefs()
    order = prefs.get("task_order", {}) or {}
    if not isinstance(order, dict):
        return []
    return list(order.get(view_key, []) or [])


def reset_task_order() -> None:
    """V2.16 重置所有视图的任务手动排序(回到默认按时间排序)"""
    prefs = load_user_prefs()
    if "task_order" in prefs:
        del prefs["task_order"]
        save_user_prefs(prefs)


# ============ V2.17 排序模式持久化 ============
SORT_MODE_DEFAULT = "auto"     # 默认(按紧急度+截止时间)
SORT_MODE_MANUAL = "manual"    # 手动(用 V2.16 task_order)
SORT_MODE_DUE = "due"          # 按截止时间正方向
SORT_MODE_ALPHA = "alpha"      # 按标题字母


def save_sort_mode(mode: str) -> None:
    """V2.17 保存全部项视图的排序方式"""
    prefs = load_user_prefs()
    prefs["sort_mode"] = str(mode or SORT_MODE_DEFAULT)
    save_user_prefs(prefs)


def load_sort_mode() -> str:
    """V2.17 读排序方式,默认 auto"""
    prefs = load_user_prefs()
    return str(prefs.get("sort_mode", SORT_MODE_DEFAULT) or SORT_MODE_DEFAULT)


# ============ V2.18 任务完成提示偏好 ============
def save_notify_pref(key: str, value) -> None:
    """V2.18 保存提示偏好(完成音 / 标题闪 / 全局开关)"""
    prefs = load_user_prefs()
    if "notify" not in prefs or not isinstance(prefs.get("notify"), dict):
        prefs["notify"] = {}
    prefs["notify"][key] = value
    save_user_prefs(prefs)


def load_notify_pref(key: str, default=None):
    """V2.18 读提示偏好"""
    prefs = load_user_prefs()
    n = prefs.get("notify", {})
    if not isinstance(n, dict) or key not in n:
        return default
    return n[key]


# V2.18 默认值
NOTIFY_SOUND_DEFAULT = True    # 默认开声音
NOTIFY_FLASH_DEFAULT = True    # 默认开标题闪
NOTIFY_SOUND_FREQ_DEFAULT = 1200  # Hz(Windows MessageBeep)


# ============ V2.8 用户偏好(主题名/浮窗开关)============
def _user_prefs_path() -> Path:
    from .storage import data_dir
    return data_dir() / "user_prefs.json"


def load_user_prefs() -> dict:
    """读 user_prefs.json(主题/浮窗等)"""
    p = _user_prefs_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_user_prefs(prefs: dict) -> None:
    """写 user_prefs.json"""
    p = _user_prefs_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(prefs, ensure_ascii=False, indent=2),
                 encoding="utf-8")


__all__ = [
    "APP_NAME", "APP_VERSION",
    "theme_mode", "set_theme_mode", "on_theme_change",
    "load_user_prefs", "save_user_prefs",
    "save_shortcuts", "load_shortcuts", "reset_shortcuts",
    "save_floating_position", "load_floating_position",
    "save_floating_opacity", "load_floating_opacity",
    "reset_floating",
    "save_task_order", "load_task_order", "reset_task_order",
    "save_sort_mode", "load_sort_mode",
    "SORT_MODE_DEFAULT", "SORT_MODE_MANUAL", "SORT_MODE_DUE", "SORT_MODE_ALPHA",
    "save_notify_pref", "load_notify_pref",
    "NOTIFY_SOUND_DEFAULT", "NOTIFY_FLASH_DEFAULT", "NOTIFY_SOUND_FREQ_DEFAULT",
]
