"""启动 V3.2.5 DayPlan.exe,截关键页面图 — 简化版"""
import subprocess
import time
import os
import sys
import ctypes
from ctypes import wintypes
from pathlib import Path
from PIL import Image

exe = r"C:\Users\Administrator\AI-Workspace\projects\dayplan\dist\DayPlan\DayPlan.exe"
shots_dir = Path(r"C:\Users\Administrator\AI-Workspace\projects\dayplan\screenshots_v325")
shots_dir.mkdir(exist_ok=True)

# 杀旧的
subprocess.run(["powershell", "-NoProfile", "-Command",
                "Get-Process | Where-Object {$_.Name -eq 'DayPlan'} | Stop-Process -Force"],
               capture_output=True)
time.sleep(2)

# 启动
print(f"启动: {exe}")
proc = subprocess.Popen(exe)
pid = proc.pid
print(f"PID: {pid}")
time.sleep(5)

# 用 PowerShell 拿 MainWindowHandle
import json
ps = subprocess.check_output([
    "powershell", "-NoProfile", "-Command",
    f"(Get-Process -Id {pid}).MainWindowHandle"
], text=True).strip()

print(f"MainWindowHandle: {ps}")
if not ps or ps == "0":
    # 没拿到 — 可能还在锁屏或没显示
    print("FAIL 没拿到主窗口句柄")
    proc.terminate()
    sys.exit(1)

hwnd = int(ps)

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
user32.SetProcessDPIAware()


def capture(hwnd, out_path):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    print(f"  窗口: {w}x{h}")

    hdc_window = user32.GetWindowDC(hwnd)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_window)
    hbitmap = gdi32.CreateCompatibleBitmap(hdc_window, w, h)
    gdi32.SelectObject(hdc_mem, hbitmap)
    user32.PrintWindow(hwnd, hdc_mem, 0x00000002)  # PW_RENDERFULLCONTENT

    class BMIH(ctypes.Structure):
        _fields_ = [
            ("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
            ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
            ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
            ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
            ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
            ("biClrImportant", ctypes.c_uint32),
        ]
    class BMI(ctypes.Structure):
        _fields_ = [("bmiHeader", BMIH), ("bmiColors", ctypes.c_uint32 * 3)]

    bmi = BMI()
    bmi.bmiHeader.biSize = ctypes.sizeof(BMIH)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0

    buf = (ctypes.c_uint8 * (w * h * 4))()
    gdi32.GetDIBits(hdc_mem, hbitmap, 0, h, buf, ctypes.byref(bmi), 0)
    img = Image.frombuffer("RGBA", (w, h), bytes(buf), "raw", "BGRA", 0, 1).convert("RGB")
    img.save(str(out_path), "PNG")

    gdi32.DeleteObject(hbitmap)
    gdi32.DeleteDC(hdc_mem)
    user32.ReleaseDC(hwnd, hdc_window)


# 截第 1 张: 主页
out1 = shots_dir / "01_main_with_achv_bar.png"
capture(hwnd, out1)
print(f"  ✓ {out1.name}")


# 切到不同视图 — 模拟点击 nav 区域
def click(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.1)
    user32.mouse_event(0x0002, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(0x0004, 0, 0, 0, 0)
    time.sleep(0.8)


rect = wintypes.RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rect))
win_x = rect.left
win_y = rect.top
print(f"\n窗口位置: ({win_x}, {win_y})")

# nav 中心 X(左侧 ~200px 宽)
nav_x = win_x + 110

# nav 按钮 Y 估算: brand(20) + sub(20) + padding + 8 按钮 (各 ~38px)
# 起始 Y ≈ 80,第 N 个 ≈ 80 + N*38
nav_views = {
    "stats": 6,         # 6
    "templates": 7,     # 7
    "achievements": 8,  # 8
    "all": 4,
}

for view, idx in nav_views.items():
    y = win_y + 80 + idx * 38
    print(f"  点 '{view}' @ ({nav_x}, {y})")
    click(nav_x, y)
    out = shots_dir / f"02_view_{view}.png"
    capture(hwnd, out)
    print(f"  ✓ {out.name}")

# 关闭
print("\n关闭 DayPlan...")
proc.terminate()
try:
    proc.wait(timeout=5)
except subprocess.TimeoutExpired:
    proc.kill()
print("OK")
print(f"\n截图: {shots_dir}")
