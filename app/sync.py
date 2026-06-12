"""
V2.2.0 WebDAV 同步
- 走标准 WebDAV 协议（PROPFIND/PUT/GET）
- 适用坚果云、Nextcloud、自建 WebDAV（百度网盘不支持标准 WebDAV）
- 单文件同步：把整个 tasks.json 推上去
- 双向合并：本地 + 远端 → 冲突解决（远端优先 + completed 优先）
"""
import json
import time
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urljoin, quote

import requests
from requests.auth import HTTPBasicAuth

from .models import Task
from .backup import merge_tasks
from .storage import tasks_file


class WebDAVError(Exception):
    pass


class WebDAVClient:
    """轻量 WebDAV 客户端 - 走标准 PROPFIND + GET + PUT"""

    def __init__(self, url: str, username: str = "", password: str = "",
                 timeout: int = 15):
        """
        url: 形如 https://dav.jianguoyun.com/dav/DayPlan/  （必须以 / 结尾）
        """
        if not url.endswith("/"):
            url += "/"
        self.url = url
        self.username = username
        self.password = password
        self.timeout = timeout
        self._session = requests.Session()
        if username or password:
            self._session.auth = HTTPBasicAuth(username, password)

    def _path(self, name: str) -> str:
        return urljoin(self.url, quote(name, safe="/"))

    def test_connection(self) -> Tuple[bool, str]:
        """PROPFIND 测连接"""
        try:
            r = self._session.request(
                "PROPFIND", self.url,
                headers={"Depth": "0"},
                timeout=self.timeout,
            )
            if r.status_code in (207, 200, 301, 302):
                return True, f"连接成功（HTTP {r.status_code}）"
            return False, f"HTTP {r.status_code}: {r.text[:100]}"
        except requests.exceptions.SSLError as e:
            return False, f"SSL 错误：{e}"
        except requests.exceptions.ConnectionError as e:
            return False, f"连接失败：{e}"
        except requests.exceptions.Timeout:
            return False, f"连接超时（>{self.timeout}s）"
        except Exception as e:
            return False, f"未知错误：{e}"

    def ensure_dir(self) -> Tuple[bool, str]:
        """MKCOL 创建目录（如果不存在）"""
        try:
            r = self._session.request("MKCOL", self.url, timeout=self.timeout)
            if r.status_code in (201, 301, 302, 405):  # 405 = 已存在
                return True, "目录就绪"
            return False, f"创建目录失败 HTTP {r.status_code}"
        except Exception as e:
            return False, f"创建目录失败：{e}"

    def download(self, name: str = "dayplan_tasks.json") -> Tuple[bool, str, Optional[bytes]]:
        """GET 下载文件"""
        try:
            r = self._session.get(self._path(name), timeout=self.timeout)
            if r.status_code == 200:
                return True, f"下载成功（{len(r.content)} 字节）", r.content
            elif r.status_code == 404:
                return True, "云端无文件（首次同步）", None
            return False, f"下载失败 HTTP {r.status_code}", None
        except Exception as e:
            return False, f"下载失败：{e}", None

    def upload(self, data: bytes, name: str = "dayplan_tasks.json") -> Tuple[bool, str]:
        """PUT 上传文件"""
        try:
            r = self._session.put(
                self._path(name),
                data=data,
                headers={"Content-Type": "application/json; charset=utf-8"},
                timeout=self.timeout,
            )
            if r.status_code in (200, 201, 204):
                return True, f"上传成功（{len(data)} 字节）"
            return False, f"上传失败 HTTP {r.status_code}: {r.text[:100]}"
        except Exception as e:
            return False, f"上传失败：{e}"


# =================== 同步逻辑 ===================

def sync_now(tasks: List[Task], url: str, username: str, password: str,
             strategy: str = "merge") -> Tuple[bool, str, List[Task]]:
    """
    双向同步
    strategy: "merge"=合并（推荐）/"local"=本地覆盖云端/"remote"=云端覆盖本地

    返回 (success, message, merged_tasks)
    """
    if not url:
        return False, "请先在设置中配置 WebDAV URL", tasks

    client = WebDAVClient(url, username, password)

    # 1. 测连接
    ok, msg = client.test_connection()
    if not ok:
        return False, f"连接失败：{msg}", tasks

    # 2. 确保目录存在
    ok, msg = client.ensure_dir()
    if not ok:
        return False, f"目录错误：{msg}", tasks

    # 3. 拉远端
    ok, msg, remote_bytes = client.download()
    if not ok:
        return False, f"下载失败：{msg}", tasks

    remote_tasks: List[Task] = []
    if remote_bytes:
        try:
            remote_raw = json.loads(remote_bytes.decode("utf-8"))
            remote_tasks = [Task.from_dict(t) for t in remote_raw.get("tasks", [])]
        except Exception as e:
            return False, f"云端 JSON 解析失败：{e}", tasks

    # 4. 合并 or 覆盖
    if strategy == "remote":
        merged = remote_tasks
        added = 0
        updated = len(remote_tasks)
    elif strategy == "local":
        merged = list(tasks)
        added = 0
        updated = 0
    else:  # merge
        merged, added, updated = merge_tasks(tasks, remote_tasks)

    # 5. 推回云端
    payload = {
        "schema_version": 1,
        "app": "DayPlan",
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "task_count": len(merged),
        "tasks": [t.to_dict() for t in merged],
    }
    data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    ok, msg = client.upload(data)
    if not ok:
        return False, f"上传失败：{msg}", merged

    return True, f"同步完成：+{added} 新增 / ~{updated} 更新 / 共 {len(merged)} 条", merged
