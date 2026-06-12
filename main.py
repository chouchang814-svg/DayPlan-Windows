"""DayPlan 入口"""
import os
import sys
import traceback
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

# 启动错误日志
def _log_startup(msg):
    try:
        with open(os.path.join(os.path.expanduser("~"), "dayplan_startup.log"), "a", encoding="utf-8") as f:
            f.write(f"[{__import__('datetime').datetime.now().isoformat(timespec='seconds')}] {msg}\n")
    except Exception:
        pass

try:
    _log_startup(f"start argv={sys.argv}")
    _log_startup(f"cwd={os.getcwd()}")
    _log_startup(f"python={sys.executable}")
    _log_startup(f"user={os.environ.get('USERNAME')}")
    _log_startup(f"_MEIPASS={getattr(sys, '_MEIPASS', 'none')}")

    _log_startup("importing PySide6.QtCore...")
    from PySide6.QtCore import Qt
    _log_startup("Qt imported")

    _log_startup("importing PySide6.QtWidgets...")
    from PySide6.QtWidgets import QApplication
    _log_startup("QApplication class imported")

    _log_startup("importing app module...")
    from app import APP_NAME
    from app import security
    _log_startup(f"app.APP_NAME={APP_NAME}")

    _log_startup("importing MainWindow...")
    try:
        from app.main_window import MainWindow
        _log_startup("MainWindow imported OK")
    except BaseException as e:
        _log_startup(f"MainWindow import FAILED: {e}")
        _log_startup(traceback.format_exc())
        raise
    _log_startup("importing tray...")
    from app.tray import make_app_icon
    _log_startup("tray imported")

    # Windows: 适配 DPI，让界面更清晰
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    _log_startup("creating QApplication instance...")
    app = QApplication(sys.argv)
    _log_startup("QApplication created")
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)  # 关闭主窗口不退出，托盘继续
    app.setWindowIcon(make_app_icon())

    # ===== V2.19 单实例检查 =====
    _log_startup("V2.19 single-instance check...")
    from PySide6.QtCore import QSharedMemory
    from PySide6.QtWidgets import QMessageBox
    from app import APP_VERSION as _v
    _shm_key = f"DayPlan_{_v}_singleton"
    _shm = QSharedMemory(_shm_key)
    _is_first = _shm.create(1)
    if not _is_first:
        # 已存在进程,尝试激活旧窗口(V2.19 不弹模态弹窗,直接退出)
        _log_startup("Another instance detected, trying to activate existing window")
        try:
            import sys
            if sys.platform == "win32":
                import ctypes
                from ctypes import wintypes
                user32 = ctypes.windll.user32
                EnumWindows = user32.EnumWindows
                EnumWindowsProc = ctypes.WINFUNCTYPE(
                    ctypes.c_bool, wintypes.HWND, wintypes.LPARAM
                )
                GetWindowTextW = user32.GetWindowTextW
                GetWindowTextLengthW = user32.GetWindowTextLengthW
                IsWindowVisible = user32.IsWindowVisible
                found = []
                def _cb(hwnd, lparam):
                    if not IsWindowVisible(hwnd):
                        return True
                    length = GetWindowTextLengthW(hwnd)
                    if length > 0:
                        buff = ctypes.create_unicode_buffer(length + 1)
                        GetWindowTextW(hwnd, buff, length + 1)
                        if buff.value.startswith(f"{APP_NAME} "):
                            found.append(hwnd)
                    return True
                EnumWindows(EnumWindowsProc(_cb), 0)
                if found:
                    hwnd = found[0]
                    # 最小化 → 还原 + 置顶
                    user32.ShowWindow(hwnd, 9)   # SW_RESTORE
                    user32.SetForegroundWindow(hwnd)
                    _log_startup(f"Activated existing window hwnd={hwnd}")
        except Exception as e:
            _log_startup(f"activate_existing failed: {e}")
        _log_startup("Second instance exiting")
        sys.exit(0)
    _log_startup(f"V2.19 singleton acquired key={_shm_key}")

    # V3.1 启动密码验证(在 MainWindow 构造之前,弹窗才能正常显示)
    _log_startup("V3.1 password pre-check...")
    if security.is_password_enabled():
        from app.widgets.password_dialog import PasswordDialog
        dlg = PasswordDialog(mode="verify", parent=None)  # 无 parent = toplevel
        _log_startup("V3.1 PasswordDialog.exec() begin")
        ret = dlg.exec()
        _log_startup(f"V3.1 PasswordDialog.exec() returned {ret}, verified={dlg.verified}")
        if ret != PasswordDialog.DialogCode.Accepted or not dlg.verified:
            if dlg.new_password == "__RESET__":
                _log_startup("V3.1 reset, quit")
                sys.exit(0)
            _log_startup("V3.1 user cancelled at startup, quit")
            sys.exit(0)
        _log_startup("V3.1 password OK, creating MainWindow")

    _log_startup("creating MainWindow instance...")
    win = MainWindow()
    _log_startup("MainWindow instance created")
    win.show()
    _log_startup("win.show() done, entering event loop")
    rc = app.exec()
    _log_startup(f"app.exec() returned {rc}")
    # V2.19 退出时释放共享内存(让下次启动能正常 attach)
    if _shm.isAttached():
        _shm.detach()
    sys.exit(rc)
except SystemExit:
    raise
except BaseException:
    err = traceback.format_exc()
    _log_startup(f"FATAL: {err}")
    try:
        print(err, file=sys.stderr)
    except Exception:
        pass
    sys.exit(1)
