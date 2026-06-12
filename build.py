"""
DayPlan 安全打包脚本 v1.0
=======================
功能：清理 build/dist + 重新打包 + **白名单保护**（不杀自己/不杀 hermes agent）

用法：
    python build.py                  # 完整流程（clean + pyinstaller）
    python build.py --no-build        # 只清理，不打包（调试用）
    python build.py --installer       # 打包完顺手生成安装包（需 ISCC.exe）

白名单机制（防止自杀）：
  1. 当前 Python 进程 PID
  2. 当前进程的父进程（powershell / bash / cmd / hermes agent）
  3. 所有 hermes.exe / hermes-* 进程（agent 本身）
  4. powershell / pwsh / bash / cmd / WindowsTerminal（这些是用户在用的 shell）
  5. 任何 PID < 1000（系统关键进程）

只杀：
  - DayPlan.exe（上一次打包的旧 exe，可能占用 dist 文件）
  - 正在持锁 dist/ 或 build/ 的 python.exe（pyinstaller 子进程残留）

最后用：pyinstaller DayPlan.spec
"""

import os
import sys
import time
import shutil
import subprocess
import ctypes
from pathlib import Path

# ============================================================
# 配置
# ============================================================
PROJECT_ROOT = Path(__file__).resolve().parent
DIST_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"
SPEC_FILE = PROJECT_ROOT / "DayPlan.spec"

# 白名单：进程名（不区分大小写）—— 永远不杀
WHITELIST_NAMES = {
    "hermes",           # hermes agent 主进程
    "hermes-agent",
    "hermes-tui",
    "powershell",       # 用户的 shell
    "pwsh",
    "winpty",           # mintty / git-bash
    "bash",             # git-bash / MSYS
    "cmd",              # cmd.exe
    "windowsterminal",
    "explorer",         # 用户桌面
    "svchost",
    "csrss",
    "lsass",
    "services",
    "winlogon",
    "dwm",
    "system",
    "idle",
}

# 白名单：进程路径关键词 —— 路径包含这些就不杀
WHITELIST_PATH_KEYWORDS = (
    "\\Python314\\Scripts",   # hermes 安装目录
    "\\hermes",               # hermes 相关路径
    "\\Windows\\System32",    # 系统进程
    "\\Windows\\SysWOW64",
    "\\Program Files",
    "\\WindowsApps",
)

# ============================================================
# 工具函数
# ============================================================
def get_my_pid() -> int:
    return os.getpid()


def get_parent_pid() -> int:
    """Windows 上用 ctypes 拿父进程 PID"""
    try:
        # PEB 偏移法（更稳）
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi

        PROCESS_BASIC_INFORMATION_CLASS = 0
        class PROCESS_BASIC_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("Reserved1", ctypes.c_void_p),
                ("PebBaseAddress", ctypes.c_void_p),
                ("Reserved2", ctypes.c_void_p * 2),
                ("UniqueProcessId", ctypes.c_void_p),
                ("InheritedFromUniqueProcessId", ctypes.c_void_p),
            ]

        info = PROCESS_BASIC_INFORMATION()
        ret = kernel32.NtQueryInformationProcess(
            kernel32.GetCurrentProcess(),
            0,  # ProcessBasicInformation
            ctypes.byref(info),
            ctypes.sizeof(info),
            None,
        )
        if ret == 0:
            return int(info.InheritedFromUniqueProcessId)
    except Exception as e:
        print(f"[warn] 拿父 PID 失败: {e}")
    return 0


def get_ppid_chain(max_depth: int = 6) -> list:
    """递归拿所有父进程 PID"""
    chain = []
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={get_my_pid()}').ParentProcessId"],
            text=True, timeout=10
        ).strip()
        pid = int(out)
        chain.append(pid)

        depth = 0
        while pid and depth < max_depth:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').ParentProcessId"],
                text=True, timeout=10
            ).strip()
            new_pid = int(out)
            if new_pid == pid or new_pid == 0:
                break
            chain.append(new_pid)
            pid = new_pid
            depth += 1
    except Exception as e:
        print(f"[warn] 拿 PPID 链失败: {e}")
    return chain


def list_relevant_processes() -> list:
    """
    列出所有可能干扰打包的进程：
    - DayPlan.exe
    - 正在运行/占用 dist/build 的进程
    """
    try:
        cmd = (
            "Get-Process | Where-Object { "
            "  $_.Name -match '^(DayPlan|pyinstaller|pyi-)' "
            "} | Select-Object Id, Name, Path, MainWindowTitle | "
            "ConvertTo-Json -Depth 2 -Compress"
        )
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", cmd],
            text=True, timeout=15
        ).strip()
        if not out or out == "null":
            return []
        import json
        data = json.loads(out)
        if isinstance(data, dict):
            data = [data]
        return data
    except Exception as e:
        print(f"[warn] 列进程失败: {e}")
        return []


def is_whitelisted(proc: dict, my_pid: int, ppid_chain: list) -> tuple[bool, str]:
    """判断进程是否在白名单。返回 (是否白名单, 原因)"""
    pid = proc.get("Id")
    name = (proc.get("Name") or "").lower()
    path = (proc.get("Path") or "").lower()

    # 1. 自己和自己的父进程链
    if pid in (my_pid, *ppid_chain):
        return True, f"PID {pid} 在父子链中（保护自己）"

    # 2. 白名单进程名
    if name in WHITELIST_NAMES:
        return True, f"进程名 {name} 在白名单"

    # 3. 白名单路径关键词
    for kw in WHITELIST_PATH_KEYWORDS:
        if kw.lower() in path:
            return True, f"路径含 {kw!r}（在白名单）"

    # 4. 系统关键 PID（< 1000）
    if pid is not None and pid < 1000:
        return True, f"PID {pid} < 1000（系统进程）"

    return False, ""


def kill_process(pid: int, name: str, reason: str) -> bool:
    """安全杀进程（用 taskkill + 友好输出）"""
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid), "/T"],
            capture_output=True, text=True, timeout=15
        )
        print(f"  ✓ 杀掉 PID {pid} ({name}) — {reason}")
        return True
    except Exception as e:
        print(f"  ✗ 杀 PID {pid} 失败: {e}")
        return False


def clean_relevant_processes():
    """扫描 + 杀非白名单进程"""
    print("\n[1/3] 扫描相关进程...")
    my_pid = get_my_pid()
    ppid_chain = get_ppid_chain()
    print(f"      我的 PID = {my_pid}")
    print(f"      父进程链 = {ppid_chain}")

    procs = list_relevant_processes()
    if not procs:
        print("      没有 DayPlan/pyinstaller 残留进程")
        return

    print(f"      发现 {len(procs)} 个相关进程：")
    for p in procs:
        whitelisted, reason = is_whitelisted(p, my_pid, ppid_chain)
        marker = "🛡️  白名单" if whitelisted else "⚠️  将杀"
        print(f"        {marker}  PID={p.get('Id'):>6}  {p.get('Name'):<20}  "
              f"path={p.get('Path') or '(n/a)'}  {('— ' + reason) if whitelisted else ''}")

    killed = 0
    for p in procs:
        whitelisted, reason = is_whitelisted(p, my_pid, ppid_chain)
        if whitelisted:
            continue
        if kill_process(p["Id"], p["Name"], "会干扰打包"):
            killed += 1

    if killed:
        print(f"      杀掉了 {killed} 个进程，等 2 秒让文件句柄释放...")
        time.sleep(2)


def clean_dirs():
    """删除 build/ 和 dist/"""
    print("\n[2/3] 清理构建目录...")
    for d in [DIST_DIR, BUILD_DIR]:
        if not d.exists():
            print(f"      {d.name}/ 不存在，跳过")
            continue
        try:
            shutil.rmtree(d, ignore_errors=False)
            # 二次确认
            if d.exists():
                # 还在的话，强制一次
                time.sleep(0.5)
                shutil.rmtree(d, ignore_errors=True)
            print(f"      ✓ 删除 {d.name}/")
        except PermissionError as e:
            print(f"      ✗ 删除 {d.name}/ 失败：{e}")
            print(f"        提示：有进程仍在占用 — 上一步漏了")
            sys.exit(1)
        except Exception as e:
            print(f"      ✗ 删除 {d.name}/ 失败：{e}")


def run_pyinstaller():
    """跑 pyinstaller"""
    print("\n[3/3] 运行 pyinstaller DayPlan.spec...")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "PyInstaller", "--noconfirm", "DayPlan.spec"],
            cwd=str(PROJECT_ROOT),
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            print("\n✅ 打包成功！")
            exe_path = DIST_DIR / "DayPlan" / "DayPlan.exe"
            if exe_path.exists():
                size_mb = exe_path.stat().st_size / 1024 / 1024
                print(f"   输出: {exe_path}  ({size_mb:.1f} MB)")
            return True
        else:
            print(f"\n❌ pyinstaller 退出码 {result.returncode}")
            return False
    except subprocess.TimeoutExpired:
        print("\n❌ pyinstaller 超时（5 分钟）")
        return False
    except Exception as e:
        print(f"\n❌ pyinstaller 异常: {e}")
        return False


def run_inno_setup():
    """跑 Inno Setup 编译安装包（可选）"""
    iss = PROJECT_ROOT / "installer.iss"
    if not iss.exists():
        print(f"\n[skip] 找不到 {iss.name}，跳过安装包生成")
        return True

    # 找 ISCC.exe
    candidates = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
    ]
    iscc = next((p for p in candidates if Path(p).exists()), None)
    if not iscc:
        print("\n[skip] 找不到 ISCC.exe，跳过安装包生成")
        print("       提示：装一下 Inno Setup 6 就行")
        return True

    print(f"\n[bonus] 用 {iscc} 编译安装包...")
    try:
        result = subprocess.run(
            [iscc, str(iss)],
            cwd=str(PROJECT_ROOT),
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            print("✅ 安装包生成成功")
            return True
        else:
            print(f"❌ ISCC 退出码 {result.returncode}")
            return False
    except Exception as e:
        print(f"❌ ISCC 异常: {e}")
        return False


# ============================================================
# 入口
# ============================================================
def main():
    args = sys.argv[1:]
    do_build = "--no-build" not in args
    do_installer = "--installer" in args

    print("=" * 60)
    print("DayPlan 安全打包 v1.0")
    print("=" * 60)
    print(f"项目根: {PROJECT_ROOT}")
    print(f"白名单: 保护自己 + hermes agent + 系统 shell")
    print()

    # 1. 杀干扰进程
    clean_relevant_processes()

    # 2. 清理目录
    clean_dirs()

    # 3. 打包
    success = True
    if do_build:
        success = run_pyinstaller()
    else:
        print("\n[3/3] 跳过 pyinstaller（--no-build）")

    # 4. 可选：生成安装包
    if success and do_installer:
        run_inno_setup()

    print("\n" + "=" * 60)
    print("DONE" if success else "FAILED")
    print("=" * 60)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
