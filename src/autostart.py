"""开机自动启动：通过 HKCU 的 Run 注册表项实现（仅 Windows，无需管理员）。

非 Windows 平台优雅降级为「不支持」，相关开关会被禁用。
"""

import os
import sys

APP_NAME = "StandUpReminder"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def is_supported():
    return sys.platform.startswith("win")


def _main_script():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")


def _pythonw():
    """优先用 pythonw.exe，避免开机时弹出黑色控制台窗口。"""
    exe = sys.executable
    if os.path.basename(exe).lower() == "python.exe":
        candidate = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(candidate):
            return candidate
    return exe


def _command():
    return f'"{_pythonw()}" "{_main_script()}"'


def is_enabled():
    if not is_supported():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, APP_NAME)
        return True
    except OSError:
        return False


def enable():
    if not is_supported():
        return False
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _command())
    return True


def disable():
    if not is_supported():
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, APP_NAME)
    except FileNotFoundError:
        pass
    except OSError:
        pass
    return True


def set_enabled(want):
    """把自启状态调整为 want；仅在与当前状态不同时操作。"""
    if not is_supported():
        return False
    if want and not is_enabled():
        return enable()
    if not want and is_enabled():
        return disable()
    return True
