from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOCK_PATH = DATA_DIR / ".watcher.lock"
APP_SCRIPT = BASE_DIR / "app.py"

MUTEX_NAME = r"Local\PetitPlanetHub_Watcher_Mutex"
GAME_EXE_NAME = "PetitPlanet.exe"
HUB_PORTS = [8799] + list(range(8800, 8820))
POLL_INTERVAL_SEC = 4.0

ERROR_ALREADY_EXISTS = 183
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def _get_kernel32():
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32FirstW.restype = wintypes.BOOL
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32NextW.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateMutexW.restype = wintypes.HANDLE
    k32.GetLastError.argtypes = []
    k32.GetLastError.restype = wintypes.DWORD
    return k32


def is_game_running(exe_name: str = GAME_EXE_NAME) -> bool:
    """Check via Win32 CreateToolhelp32Snapshot if the game executable is running."""
    if sys.platform != "win32":
        return False

    kernel32 = _get_kernel32()
    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == INVALID_HANDLE_VALUE or not snapshot:
        return False

    target = exe_name.lower()
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)

    try:
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return False
        while True:
            if str(entry.szExeFile).lower() == target:
                return True
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                break
        return False
    finally:
        kernel32.CloseHandle(snapshot)


def ping_hub_port(port: int, timeout: float = 0.4) -> dict | None:
    """Return /api/ping payload if Petit Planet Hub is responding on this port."""
    if port == 8765:
        return None
    url = f"http://127.0.0.1:{port}/api/ping"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            if isinstance(data, dict) and data.get("ok") and data.get("app") == "petit-planet-hub":
                return data
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None
    return None


def find_running_hub_port(ports: list[int] | None = None) -> int | None:
    """Scan local ports (8799..8819) for an active Petit Planet Hub instance."""
    candidates = HUB_PORTS if ports is None else [p for p in ports if p != 8765]
    for port in candidates:
        if ping_hub_port(port) is not None:
            return port
    return None


def acquire_single_instance(
    mutex_name: str = MUTEX_NAME, lock_path: Path | None = None
) -> tuple[bool, int | None]:
    """Acquire Win32 named mutex and write PID lockfile."""
    target_lock = LOCK_PATH if lock_path is None else Path(lock_path)
    handle: int | None = None

    if sys.platform == "win32":
        kernel32 = _get_kernel32()
        handle = kernel32.CreateMutexW(None, False, mutex_name)
        last_err = kernel32.GetLastError()
        if not handle or handle == INVALID_HANDLE_VALUE:
            return False, None
        if last_err == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            return False, None

    target_lock.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "pid": os.getpid(),
        "started_at": int(time.time()),
        "script": str(Path(__file__).resolve()),
    }
    tmp_lock = target_lock.with_suffix(".tmp")
    tmp_lock.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    tmp_lock.replace(target_lock)
    return True, handle


def release_single_instance(handle: int | None, lock_path: Path | None = None) -> None:
    target_lock = LOCK_PATH if lock_path is None else Path(lock_path)
    try:
        if target_lock.exists():
            data = json.loads(target_lock.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("pid") == os.getpid():
                target_lock.unlink()
    except Exception:
        pass
    if handle and sys.platform == "win32":
        try:
            _get_kernel32().CloseHandle(handle)
        except Exception:
            pass


def _resolve_pythonw() -> str:
    exe_dir = Path(sys.executable).resolve().parent
    candidate = exe_dir / "pythonw.exe"
    if candidate.is_file():
        return str(candidate)
    return sys.executable


def _launch_hub() -> bool:
    if not APP_SCRIPT.is_file():
        return False
    py_exe = _resolve_pythonw()
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.Popen(
            [py_exe, str(APP_SCRIPT), "--auto-launched"],
            cwd=str(BASE_DIR),
            creationflags=flags,
            close_fds=True,
        )
        return True
    except OSError:
        return False


def _close_auto_launched_hub(port: int) -> bool:
    ping_data = ping_hub_port(port)
    if not ping_data or not ping_data.get("auto_launched"):
        return False
    url = f"http://127.0.0.1:{port}/api/window-action"
    body = json.dumps({"action": "close"}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=1.0) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def run_watcher() -> int:
    acquired, mutex_handle = acquire_single_instance()
    if not acquired:
        return 0

    launched_for_current_game_session = False
    we_auto_launched = False

    try:
        while True:
            game_running = is_game_running(GAME_EXE_NAME)
            hub_port = find_running_hub_port()

            if game_running:
                if hub_port is not None:
                    # Do not auto-relaunch if user manually closes an already running hub
                    launched_for_current_game_session = True
                elif not launched_for_current_game_session:
                    if _launch_hub():
                        launched_for_current_game_session = True
                        we_auto_launched = True
            else:
                if launched_for_current_game_session:
                    if we_auto_launched and hub_port is not None:
                        _close_auto_launched_hub(hub_port)
                    launched_for_current_game_session = False
                    we_auto_launched = False

            time.sleep(POLL_INTERVAL_SEC)
    except KeyboardInterrupt:
        return 0
    finally:
        release_single_instance(mutex_handle)
    return 0


if __name__ == "__main__":
    raise SystemExit(run_watcher())
