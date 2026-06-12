"""V3.1 隐私锁 - 密码哈希 / 验证 / 存 / 读

设计:
- 用 PBKDF2-HMAC-SHA256 + 16 字节随机盐 + 100k 迭代
- 密码 + 盐 存 settings.json(password_hash + salt)
- 不存明文,不可逆
- 忘记密码 → 只能重置(会清空任务)→ 由调用方处理
"""
import os
import hashlib
import hmac
import secrets
from typing import Optional, Tuple

from . import storage


# 迭代次数(OWASP 2023 推荐 ≥ 600k,但 desktop app 速度考虑用 100k,验证时间 ~50ms)
_PBKDF2_ITERATIONS = 100_000
_SALT_BYTES = 16
_HASH_BYTES = 32


def _derive_hash(password: str, salt: bytes) -> bytes:
    """PBKDF2 派生 32 字节 hash"""
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
        dklen=_HASH_BYTES,
    )


def make_password_record(password: str) -> dict:
    """新建密码记录(随机盐 + 派生 hash),返回 {password_hash, salt}"""
    salt = secrets.token_bytes(_SALT_BYTES)
    h = _derive_hash(password, salt)
    return {
        "password_hash": h.hex(),
        "salt": salt.hex(),
    }


def verify_password(password: str, record: dict) -> bool:
    """验证密码 vs 存好的 hash,用 hmac.compare_digest 防时序攻击"""
    if not record or "password_hash" not in record or "salt" not in record:
        return False
    try:
        salt = bytes.fromhex(record["salt"])
        expected = bytes.fromhex(record["password_hash"])
    except (ValueError, TypeError):
        return False
    h = _derive_hash(password, salt)
    return hmac.compare_digest(h, expected)


def is_password_enabled() -> bool:
    """密码锁是否启用(settings.json 里有 password_hash 字段)"""
    s = storage.load_settings()
    return bool(s.get("password_hash"))


def set_password(password: str) -> None:
    """设置/重置密码。空字符串 = 关闭密码锁"""
    s = storage.load_settings()
    if not password:
        s.pop("password_hash", None)
        s.pop("salt", None)
    else:
        rec = make_password_record(password)
        s["password_hash"] = rec["password_hash"]
        s["salt"] = rec["salt"]
    storage.save_settings(s)


def check_password(password: str) -> bool:
    """检查输入密码是否正确"""
    s = storage.load_settings()
    if not s.get("password_hash"):
        return True  # 未设密码 = 永远通过
    return verify_password(password, s)


def get_auto_lock_minutes() -> int:
    """自动锁屏时长(分钟),0 = 不自动锁,默认 5"""
    s = storage.load_settings()
    v = s.get("auto_lock_minutes", 5)
    try:
        return int(v)
    except (TypeError, ValueError):
        return 5


def set_auto_lock_minutes(minutes: int) -> None:
    """设置自动锁屏时长,0 = 不自动锁"""
    s = storage.load_settings()
    s["auto_lock_minutes"] = int(minutes)
    storage.save_settings(s)


def reset_password_and_wipe_tasks() -> None:
    """忘记密码时的兜底:清空 tasks,清密码(等同全新用户)

    用户原话: 忘记密码 = 没办法找回(无云端),只能重置
    """
    storage.save_tasks([])
    s = storage.load_settings()
    s.pop("password_hash", None)
    s.pop("salt", None)
    storage.save_settings(s)
