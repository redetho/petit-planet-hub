from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wintypes
import gc
import hashlib
import json
import mimetypes
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import image_resolver
import scanner
import storage
import updater

APP_VERSION = "1.0.0"
APP_TITLE = "Petit Planet Hub"
APP_USER_MODEL_ID = "TommyInkz.PetitPlanetHub"
BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
ICON_PATH = WEB_DIR / "app.ico"

DEFAULT_PORT = 8799
FALLBACK_PORTS = [8799] + list(range(8800, 8820))
FORBIDDEN_PORT = 8765
MAX_UPLOAD_BYTES = 12 * 1024 * 1024

# Tight, exact sizes so there is ZERO empty box around the Ghost Pill!
FULL_SIZE = (410, 680)
PILL_SIZE = (212, 42)
PILL_NEIGHBOR_SIZE = (392, 304)
PILL_REST_OPACITY = 0.44
PILL_ACTIVE_OPACITY = 0.98
EDGE_MARGIN = 16

WIKI_ALLOWLIST = {
    "meowdb.com",
    "niadb.com",
    "miracleparade.com",
    "gamewith.jp",
    "gamewith.ai",
    "petitplanetdex.com",
    "petitplanetatlas.com",
    "petit-planet.fandom.com",
    "petitplanet.fandom.com",
}

# Win32 Constants
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
LWA_ALPHA = 0x00000002
SPI_GETWORKAREA = 0x0030
WM_SETICON = 0x0080
ICON_SMALL = 0
ICON_BIG = 1
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x0010
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
SW_SHOW = 5
GAME_EXE_NAME = "PetitPlanet.exe"
FOCUS_POLL_INTERVAL_SEC = 0.65
GAME_RUNNING_CACHE_TTL_SEC = 4.0
AUTO_NEIGHBOR_POLL_INTERVAL_SEC = 2.5
AUTO_NEIGHBOR_ACTIVE_POLL_SEC = 1.8
NON_GIFTABLE_NPC_IDS = frozenset({"mobai", "elsasani", "trixie", "glenn"})
AUTO_HIDE_CACHE_TTL_SEC = 2.0
TRIM_WORKING_SET_INTERVAL_SEC = 30.0
WEBVIEW2_LEAN_ARGS = (
    "--disable-extensions "
    "--disable-background-networking "
    "--disable-sync "
    "--disable-component-update "
    "--disable-features=Translate,OptimizationHints,MediaRouter "
    "--js-flags=--max-old-space-size=96"
)
MONITOR_DEFAULTTONEAREST = 2
_DESKTOP_SHELL_CLASSES = frozenset({"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"})
TH32CS_SNAPPROCESS = 0x00000002
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]

MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_NOREPEAT = 0x4000
VK_T = 0x54
VK_V = 0x56
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
PM_NOREMOVE = 0x0000

HOTKEY_ID_TOGGLE_PILL = 1
HOTKEY_ID_SCAN_NEIGHBOR = 2


_trim_lock = threading.Lock()
_last_trim_ts: float | None = None


def _trim_working_set(*, force: bool = False) -> bool:
    """Run gc.collect() + Windows EmptyWorkingSet, throttled to at most once per 30s."""
    global _last_trim_ts
    now = time.monotonic()
    with _trim_lock:
        if (
            not force
            and _last_trim_ts is not None
            and (now - _last_trim_ts) < TRIM_WORKING_SET_INTERVAL_SEC
        ):
            return False
        _last_trim_ts = now
    try:
        gc.collect()
    except Exception:
        pass
    if sys.platform == "win32":
        try:
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.argtypes = []
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            proc = k32.GetCurrentProcess()
            if hasattr(k32, "K32EmptyWorkingSet"):
                k32.K32EmptyWorkingSet.argtypes = [wintypes.HANDLE]
                k32.K32EmptyWorkingSet.restype = wintypes.BOOL
                k32.K32EmptyWorkingSet(proc)
            else:
                psapi = ctypes.windll.psapi
                psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
                psapi.EmptyWorkingSet.restype = wintypes.BOOL
                psapi.EmptyWorkingSet(proc)
        except Exception:
            pass
    return True


def _trim_working_set_async() -> None:
    threading.Thread(target=_trim_working_set, daemon=True).start()


def _etag_matches(header_val: str | None, etag: str) -> bool:
    if not header_val:
        return False
    target = etag.strip()
    if target.startswith("W/"):
        target = target[2:].strip()
    for part in header_val.split(","):
        candidate = part.strip()
        if candidate == "*":
            return True
        if candidate.startswith("W/"):
            candidate = candidate[2:].strip()
        if candidate == target:
            return True
    return False


def _is_valid_wiki_url(url: str) -> tuple[bool, str]:
    if not isinstance(url, str) or not url.strip():
        return False, "URL vazia."
    raw = url.strip()
    if len(raw) > 2048:
        return False, "URL muito longa."
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return False, "URL inválida."
    if parsed.scheme.lower() != "https":
        return False, "Apenas HTTPS."
    if parsed.username or parsed.password or "@" in (parsed.netloc or ""):
        return False, "URL inválida."
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return False, "Domínio ausente."
    allowed = any(host == d or host.endswith("." + d) for d in WIKI_ALLOWLIST)
    if not allowed:
        return False, f"Domínio não permitido: {host}"
    return True, raw


def _get_work_area() -> tuple[int, int, int, int]:
    if sys.platform == "win32":
        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETWORKAREA, 0, ctypes.byref(rect), 0
        ):
            return (rect.left, rect.top, rect.right, rect.bottom)
    return (0, 0, 1920, 1040)


def _get_work_area_for_hwnd(hwnd: int) -> tuple[int, int, int, int]:
    """Return rcWork of the monitor containing hwnd, falling back to primary work area."""
    if sys.platform == "win32" and hwnd:
        try:
            user32 = ctypes.windll.user32
            hmon = user32.MonitorFromWindow(wintypes.HWND(hwnd), MONITOR_DEFAULTTONEAREST)
            if hmon:
                mi = _MONITORINFO()
                mi.cbSize = ctypes.sizeof(_MONITORINFO)
                if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (int(r.left), int(r.top), int(r.right), int(r.bottom))
        except Exception:
            pass
    return _get_work_area()


class _PROCESSENTRY32W(ctypes.Structure):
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


def is_game_running(exe_name: str = GAME_EXE_NAME) -> bool:
    """Lightweight read-only process check via Win32 Toolhelp snapshot."""
    if sys.platform != "win32":
        return False
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32FirstW.restype = wintypes.BOOL
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    k32.Process32NextW.restype = wintypes.BOOL
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL

    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == INVALID_HANDLE_VALUE or not snap:
        return False
    target = exe_name.lower()
    entry = _PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
    try:
        if not k32.Process32FirstW(snap, ctypes.byref(entry)):
            return False
        while True:
            if str(entry.szExeFile).lower() == target:
                return True
            if not k32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return False
    finally:
        k32.CloseHandle(snap)


def _try_wake_existing_instance(*, manual: bool, port: int = DEFAULT_PORT) -> bool:
    """Check if Hub is already listening on port 8799 and wake it if so."""
    if port == FORBIDDEN_PORT:
        return False
    ping_url = f"http://127.0.0.1:{port}/api/ping"
    try:
        with urllib.request.urlopen(ping_url, timeout=0.8) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8"))
            if not (isinstance(data, dict) and data.get("ok") and data.get("app") == "petit-planet-hub"):
                return False
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return False

    wake_url = f"http://127.0.0.1:{port}/api/wake"
    body = json.dumps({"manual": bool(manual)}).encode("utf-8")
    req = urllib.request.Request(
        wake_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=1.2) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        # Instance is alive; still exit cleanly to preserve single instance
        return True


class HubController:
    """Thread-safe coordinator using WinForms UI-thread dispatch for crisp resizing."""

    def __init__(self, *, auto_launched: bool = False, headless: bool = False) -> None:
        self.auto_launched = auto_launched
        self.headless = headless
        self.port: int = DEFAULT_PORT
        self.window: Any = None
        self._hwnd: int | None = None
        self._lock = threading.RLock()
        self.stop_event = threading.Event()

        self.pill_hovering = False
        self.neighbor_card_active = False
        self.hotkey_status: dict[str, bool] = {"ctrl_t": False, "ctrl_shift_v": False}

        self.manual_open: bool = not bool(auto_launched)
        self.auto_hidden: bool = False
        self._auto_hide_enabled: bool = True
        self._auto_hide_loaded_at: float = 0.0
        self._wiki_titles: set[str] = set()

        self._event_seq = 0
        self._events: deque[dict[str, Any]] = deque(maxlen=32)
        self._last_event: dict[str, Any] = {"seq": 0, "type": None, "payload": None}

        self._httpd: ThreadingHTTPServer | None = None
        self._hotkey_tid: int | None = None
        self._wiki_windows: list[Any] = []
        self._icon_handles: list[int] = []

    def attach_window(self, window: Any) -> None:
        with self._lock:
            self.window = window
            self._hwnd = None

    def _get_winforms_form(self) -> Any | None:
        try:
            gui = getattr(self.window, "gui", None)
            bv = getattr(gui, "BrowserView", None)
            instances = getattr(bv, "instances", None)
            if isinstance(instances, dict):
                return instances.get(self.window.uid)
        except Exception:
            pass
        return None

    def _find_hwnd(self) -> int | None:
        if self.headless or sys.platform != "win32" or self.window is None:
            return None
        if self._hwnd and ctypes.windll.user32.IsWindow(self._hwnd):
            return self._hwnd
        self._hwnd = None

        form = self._get_winforms_form()
        if form is not None and getattr(form, "Handle", None) is not None:
            try:
                hwnd = int(form.Handle.ToInt64())
                if hwnd:
                    self._hwnd = hwnd
                    return hwnd
            except Exception:
                pass

        pid = os.getpid()
        found: list[int] = []
        enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd: int, _lparam: int) -> bool:
            proc_id = wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
            if proc_id.value != pid:
                return True
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value == APP_TITLE:
                found.append(hwnd)
                return False
            return True

        try:
            ctypes.windll.user32.EnumWindows(enum_proc_type(_cb), 0)
        except Exception:
            return None
        if found:
            self._hwnd = found[0]
            return self._hwnd
        return None

    def apply_app_icon(self) -> None:
        if self.headless or sys.platform != "win32" or not ICON_PATH.is_file():
            return
        hwnd = self._find_hwnd()
        if not hwnd:
            return
        try:
            user32 = ctypes.windll.user32
            h_small = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            h_big = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 64, 64, LR_LOADFROMFILE)
            if h_small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
                self._icon_handles.append(h_small)
            if h_big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_big)
                self._icon_handles.append(h_big)
        except Exception:
            pass
        # Also set WinForms Icon if available
        form = self._get_winforms_form()
        if form is not None:
            try:
                import System.Drawing as Drawing  # type: ignore

                icon_obj = Drawing.Icon(str(ICON_PATH))

                def _set_icon() -> None:
                    form.Icon = icon_obj
                    form.ShowIcon = True
                    form.ShowInTaskbar = True
                    try:
                        hwnd_i = int(form.Handle.ToInt64())
                        user32 = ctypes.windll.user32
                        hs = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                        hb = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                        if hs:
                            user32.SendMessageW(hwnd_i, WM_SETICON, ICON_SMALL, hs)
                        if hb:
                            user32.SendMessageW(hwnd_i, WM_SETICON, ICON_BIG, hb)
                    except Exception:
                        pass

                self._invoke_winforms(form, _set_icon)
            except Exception:
                pass

    def _invoke_winforms(self, form: Any, fn: Any) -> bool:
        try:
            if getattr(form, "InvokeRequired", False):
                import System  # type: ignore

                form.BeginInvoke(System.Action(fn))
            else:
                fn()
            return True
        except Exception:
            return False

    def _apply_geometry_on_ui_thread(
        self, logical_w: int, logical_h: int, *, reposition: bool = False, anchor_right: bool = True
    ) -> None:
        if self.headless or self.window is None:
            return
        form = self._get_winforms_form()
        if form is not None and sys.platform == "win32":
            try:
                import System.Drawing as Drawing  # type: ignore

                def _resize_task() -> None:
                    # Drop MinimumSize so shrinking down to 212x42 ALWAYS succeeds cleanly!
                    form.MinimumSize = Drawing.Size(160, 36)
                    form.MaximumSize = Drawing.Size(0, 0)
                    dpi = 1.0
                    hwnd = 0
                    try:
                        hwnd = int(form.Handle.ToInt64())
                        raw_dpi = ctypes.windll.user32.GetDpiForWindow(hwnd)
                        if raw_dpi and raw_dpi > 0:
                            dpi = float(raw_dpi) / 96.0
                    except Exception:
                        pass
                    phys_w = int(round(logical_w * dpi))
                    phys_h = int(round(logical_h * dpi))
                    margin = int(round(EDGE_MARGIN * dpi))
                    left, top, right, bottom = _get_work_area_for_hwnd(hwnd)

                    # Keep top-right edge steady when collapsing/expanding
                    if reposition:
                        x_pos = max(left, right - phys_w - margin)
                        y_pos = max(top, top + margin)
                    else:
                        cur_right = form.Location.X + form.Size.Width
                        cur_top = form.Location.Y
                        if anchor_right:
                            x_pos = max(left + 4, min(right - phys_w - 4, cur_right - phys_w))
                        else:
                            x_pos = max(left + 4, min(right - phys_w - 4, form.Location.X))
                        y_pos = max(top + 4, min(bottom - phys_h - 4, cur_top))

                    form.Size = Drawing.Size(phys_w, phys_h)
                    form.Location = Drawing.Point(int(x_pos), int(y_pos))
                    # Ensure embedded WebView control fills 100% of the form
                    if hasattr(form, "Controls"):
                        for ctrl in form.Controls:
                            ctrl.Size = form.ClientSize
                    form.PerformLayout()
                    form.Refresh()

                if self._invoke_winforms(form, _resize_task):
                    return
            except Exception:
                pass

        # Fallback: pywebview high-level resize/move
        try:
            self.window.resize(logical_w, logical_h)
            if reposition:
                left, top, right, _bottom = _get_work_area()
                self.window.move(max(left, right - logical_w - EDGE_MARGIN), top + EDGE_MARGIN)
        except Exception:
            pass

    def apply_win32_opacity(self, opacity: float) -> float:
        clamped = max(0.25, min(1.0, float(opacity)))
        if self.headless or sys.platform != "win32":
            return clamped
        hwnd = self._find_hwnd()
        if not hwnd:
            return clamped
        try:
            user32 = ctypes.windll.user32
            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            if not (ex_style & WS_EX_LAYERED):
                user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_LAYERED)
            alpha = max(1, min(255, int(round(clamped * 255))))
            user32.SetLayeredWindowAttributes(hwnd, 0, alpha, LWA_ALPHA)
        except Exception:
            pass
        return clamped

    def current_target_opacity(self, state: dict[str, Any] | None = None) -> float:
        if state is None:
            state = storage.load_state()
        with self._lock:
            hovering = self.pill_hovering
            card_active = self.neighbor_card_active
        if state.get("pill_mode"):
            return PILL_ACTIVE_OPACITY if (hovering or card_active) else PILL_REST_OPACITY
        return max(0.25, min(1.0, float(state.get("opacity", 0.96))))

    def apply_window_mode(
        self,
        state: dict[str, Any] | None = None,
        *,
        reposition: bool = False,
    ) -> dict[str, Any]:
        if state is None:
            state = storage.load_state()
        pill_mode = bool(state.get("pill_mode", False))
        on_top = bool(state.get("always_on_top", True))
        with self._lock:
            card_active = self.neighbor_card_active
        target_opacity = self.current_target_opacity(state)

        if pill_mode:
            logical_w, logical_h = PILL_NEIGHBOR_SIZE if card_active else PILL_SIZE
        else:
            logical_w, logical_h = FULL_SIZE

        if not self.headless and self.window is not None:
            form = self._get_winforms_form()
            if form is not None and sys.platform == "win32":
                # Do everything asynchronously on the WinForms UI thread — ZERO deadlock!
                def _apply_all() -> None:
                    try:
                        form.TopMost = on_top
                    except Exception:
                        pass
                    self._apply_geometry_on_ui_thread(logical_w, logical_h, reposition=reposition)
                    self.apply_win32_opacity(target_opacity)
                self._invoke_winforms(form, _apply_all)
            else:
                self._apply_geometry_on_ui_thread(logical_w, logical_h, reposition=reposition)
                self.apply_win32_opacity(target_opacity)

        return {
            "pill_mode": pill_mode,
            "neighbor_card": card_active,
            "width": logical_w,
            "height": logical_h,
            "opacity": target_opacity,
        }

    def toggle_pill(
        self,
        *,
        pill_mode: bool | None = None,
        neighbor_card: bool | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            current = storage.load_state()
            new_mode = (not bool(current.get("pill_mode", False))) if pill_mode is None else bool(pill_mode)
            if neighbor_card is not None:
                self.neighbor_card_active = bool(neighbor_card)
            if not new_mode:
                self.pill_hovering = False
                self.neighbor_card_active = False
            card_now = self.neighbor_card_active
            updated = storage.update_state({"pill_mode": new_mode})
        # Outside lock so UI calls can NEVER deadlock!
        applied = self.apply_window_mode(updated, reposition=False)
        self.emit_event(
            "pill_mode_changed",
            {
                "pill_mode": new_mode,
                "neighbor_card": card_now,
                "opacity": applied["opacity"],
            },
        )
        if new_mode:
            _trim_working_set_async()
        return {
            "ok": True,
            "pill_mode": new_mode,
            "neighbor_card": card_now,
            "opacity": applied["opacity"],
            "state": updated,
        }

    def emit_event(self, event_type: str, payload: Any) -> dict[str, Any]:
        with self._lock:
            self._event_seq += 1
            event_obj = {"seq": self._event_seq, "type": event_type, "payload": payload}
            self._last_event = event_obj
            self._events.append(event_obj)

        # Fire-and-forget evaluate_js so HTTP requests NEVER block waiting on WebView2!
        if not self.headless and self.window is not None:
            js_arg = json.dumps(event_obj, ensure_ascii=False)
            def _push() -> None:
                try:
                    self.window.evaluate_js(f"window.__onHubEvent && window.__onHubEvent({js_arg});")
                except Exception:
                    pass
            threading.Thread(target=_push, daemon=True).start()
        return event_obj

    def set_pill_hover(
        self,
        *,
        hovering: bool,
        neighbor_card: bool | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            self.pill_hovering = bool(hovering)
            size_changed = False
            if neighbor_card is not None and bool(neighbor_card) != self.neighbor_card_active:
                self.neighbor_card_active = bool(neighbor_card)
                size_changed = True
            state = storage.load_state()
            force_shrink = (neighbor_card is False) and bool(state.get("pill_mode"))
            if state.get("pill_mode") and (size_changed or force_shrink):
                applied = self.apply_window_mode(state, reposition=False)
                opacity = applied["opacity"]
            else:
                opacity = self.current_target_opacity(state)
                if state.get("pill_mode"):
                    self.apply_win32_opacity(opacity)
            return {
                "ok": True,
                "pill_mode": bool(state.get("pill_mode")),
                "hovering": self.pill_hovering,
                "neighbor_card": self.neighbor_card_active,
                "opacity": opacity,
            }

    def perform_window_action(self, action: str) -> dict[str, Any]:
        act = str(action).strip().lower()
        if act not in {"minimize", "close", "center", "top_right"}:
            raise ValueError(f"Ação inválida: {action}")

        if act == "close":
            self.stop_event.set()
            if not self.headless and self.window is not None:
                def _close_later() -> None:
                    time.sleep(0.06)
                    try:
                        self.window.destroy()
                    except Exception:
                        pass
                threading.Thread(target=_close_later, daemon=True).start()
            return {"ok": True, "action": "close"}

        if self.headless or self.window is None:
            return {"ok": True, "action": act, "headless": True}

        if act == "minimize":
            try:
                self.window.minimize()
            except Exception:
                pass
            return {"ok": True, "action": "minimize"}

        state = storage.load_state()
        pill_mode = bool(state.get("pill_mode"))
        with self._lock:
            card_active = self.neighbor_card_active
        logical_w, logical_h = (
            (PILL_NEIGHBOR_SIZE if card_active else PILL_SIZE) if pill_mode else FULL_SIZE
        )
        self._apply_geometry_on_ui_thread(logical_w, logical_h, reposition=(act == "top_right"))
        return {"ok": True, "action": act}

    def capture_screen_hiding_self(self, delay_sec: float = 0.0) -> str:
        """Temporarily hide overlay so OCR never captures the Hub itself."""
        hid = False
        try:
            if delay_sec > 0:
                time.sleep(delay_sec)
            if not self.headless and self.window is not None:
                try:
                    self.window.hide()
                    hid = True
                    time.sleep(0.18)
                except Exception:
                    hid = False
            return scanner.capture_screen_to_temp()
        finally:
            if hid and self.window is not None:
                try:
                    self.window.show()
                    self.apply_win32_opacity(self.current_target_opacity())
                except Exception:
                    pass

    def get_auto_hide_enabled(self, *, force: bool = False) -> bool:
        now = time.monotonic()
        with self._lock:
            if not force and (now - self._auto_hide_loaded_at) < AUTO_HIDE_CACHE_TTL_SEC:
                return self._auto_hide_enabled
        enabled = bool(storage.load_state().get("auto_hide_on_alt_tab", True))
        with self._lock:
            self._auto_hide_enabled = enabled
            self._auto_hide_loaded_at = now
        return enabled

    def set_auto_hide_enabled(self, enabled: bool) -> None:
        flag = bool(enabled)
        with self._lock:
            self._auto_hide_enabled = flag
            self._auto_hide_loaded_at = time.monotonic()
            was_hidden = self.auto_hidden
        if not flag and was_hidden:
            self.set_auto_hidden(False, activate=False)

    def get_foreground_kind(self) -> str:
        """Return 'game' | 'self' | 'other'. 'game' matches ONLY exact PetitPlanet.exe."""
        if sys.platform != "win32":
            return "other"
        try:
            if scanner.is_process_foreground(GAME_EXE_NAME):
                return "game"
        except Exception:
            pass
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return "other"
            proc_id = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
            if int(proc_id.value) == os.getpid():
                return "self"
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value or ""
                if title == APP_TITLE:
                    return "self"
                with self._lock:
                    if title in self._wiki_titles:
                        return "self"
        except Exception:
            return "other"
        return "other"

    def is_foreground_fullscreen_other(self) -> bool:
        """Return True when fg_kind == 'other' and that window covers >=96% of its monitor."""
        if sys.platform != "win32":
            return False
        if self.get_foreground_kind() != "other":
            return False
        try:
            user32 = ctypes.windll.user32
            user32.GetForegroundWindow.argtypes = []
            user32.GetForegroundWindow.restype = wintypes.HWND
            user32.IsWindowVisible.argtypes = [wintypes.HWND]
            user32.IsWindowVisible.restype = wintypes.BOOL
            user32.IsIconic.argtypes = [wintypes.HWND]
            user32.IsIconic.restype = wintypes.BOOL
            user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
            user32.GetClassNameW.restype = ctypes.c_int
            user32.GetWindowRect.argtypes = [wintypes.HWND, wintypes.LPRECT]
            user32.GetWindowRect.restype = wintypes.BOOL
            user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
            user32.MonitorFromWindow.restype = wintypes.HMONITOR
            user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MONITORINFO)]
            user32.GetMonitorInfoW.restype = wintypes.BOOL
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return False
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return False
            cls_buf = ctypes.create_unicode_buffer(128)
            if user32.GetClassNameW(hwnd, cls_buf, 128) > 0:
                if cls_buf.value in _DESKTOP_SHELL_CLASSES:
                    return False
            rect = wintypes.RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return False
            if rect.left <= -30000 and rect.right <= -30000:
                return False
            if rect.right <= rect.left or rect.bottom <= rect.top:
                return False
            hmon = user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
            if not hmon:
                return False
            mi = _MONITORINFO()
            mi.cbSize = ctypes.sizeof(_MONITORINFO)
            if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                return False
            mon = mi.rcMonitor
            mon_w = int(mon.right) - int(mon.left)
            mon_h = int(mon.bottom) - int(mon.top)
            if mon_w <= 0 or mon_h <= 0:
                return False
            inter_w = max(0, min(int(rect.right), int(mon.right)) - max(int(rect.left), int(mon.left)))
            inter_h = max(0, min(int(rect.bottom), int(mon.bottom)) - max(int(rect.top), int(mon.top)))
            return (inter_w * inter_h) >= (0.96 * mon_w * mon_h)
        except Exception:
            return False

    def evaluate_focus_visibility(
        self,
        fg_kind: str,
        game_running: bool,
        auto_hide_enabled: bool,
        other_fullscreen: bool = False,
    ) -> str | None:
        """Pure visibility decision: 'hide', 'show', or None."""
        with self._lock:
            if not auto_hide_enabled:
                return "show" if self.auto_hidden else None
            if fg_kind == "game":
                self.manual_open = False
                return "show" if self.auto_hidden else None
            if fg_kind == "self":
                return None
            if fg_kind == "other":
                if other_fullscreen and not self.auto_hidden:
                    return "hide"
                if game_running and not self.manual_open and not self.auto_hidden:
                    return "hide"
                if self.auto_launched and not game_running and not self.manual_open and not self.auto_hidden:
                    return "hide"
            return None

    def set_auto_hidden(self, hidden: bool, *, activate: bool = False) -> None:
        """Show/hide window via WinForms UI thread using SW_HIDE / SW_SHOWNOACTIVATE."""
        want_hide = bool(hidden)
        with self._lock:
            self.auto_hidden = want_hide
        self.emit_event("visibility", {"hidden": want_hide})
        if want_hide:
            _trim_working_set_async()
        if self.headless or self.window is None:
            return
        opacity = self.current_target_opacity()
        form = self._get_winforms_form()
        if form is not None and sys.platform == "win32":
            def _apply_vis() -> None:
                try:
                    hwnd = int(form.Handle.ToInt64())
                except Exception:
                    hwnd = self._find_hwnd() or 0
                try:
                    if want_hide:
                        if hwnd:
                            ctypes.windll.user32.ShowWindow(hwnd, SW_HIDE)
                        else:
                            form.Hide()
                    else:
                        if hwnd:
                            cmd = SW_SHOW if activate else SW_SHOWNOACTIVATE
                            ctypes.windll.user32.ShowWindow(hwnd, cmd)
                            self.apply_win32_opacity(opacity)
                            if activate:
                                ctypes.windll.user32.SetForegroundWindow(hwnd)
                        else:
                            form.Show()
                            self.apply_win32_opacity(opacity)
                except Exception:
                    pass

            if self._invoke_winforms(form, _apply_vis):
                return

        try:
            if want_hide:
                self.window.hide()
            else:
                self.window.show()
                self.apply_win32_opacity(opacity)
        except Exception:
            pass

    def wake(self, *, manual: bool = True) -> dict[str, Any]:
        """Handle single-instance wake or hotkey restore."""
        if manual:
            with self._lock:
                self.manual_open = True
                self.auto_hidden = False
            self.set_auto_hidden(False, activate=True)
        with self._lock:
            return {
                "ok": True,
                "manual_open": self.manual_open,
                "auto_hidden": self.auto_hidden,
            }

    def open_wiki_window(self, url: str, title: str = "Petit Planet Wiki") -> dict[str, Any]:
        valid, detail = _is_valid_wiki_url(url)
        if not valid:
            raise ValueError(detail)
        clean_title = (str(title or "Petit Planet Wiki").strip() or "Petit Planet Wiki")[:80]
        if self.headless:
            return {"ok": True, "url": detail, "title": clean_title, "opened": False, "headless": True}
        import webview

        wiki_win = webview.create_window(
            clean_title,
            detail,
            width=1024,
            height=760,
            on_top=False,
            resizable=True,
            background_color="#F7F5F0",
        )
        with self._lock:
            self._wiki_windows.append(wiki_win)
            self._wiki_titles.add(clean_title)
        return {"ok": True, "url": detail, "title": clean_title, "opened": True}

    def activate_neighbor_card_if_pill(self, state: dict[str, Any] | None = None) -> None:
        if state is None:
            state = storage.load_state()
        if state.get("pill_mode"):
            with self._lock:
                self.neighbor_card_active = True
            self.apply_window_mode(state, reposition=False)

    def deactivate_neighbor_card_if_pill(self, state: dict[str, Any] | None = None) -> None:
        if state is None:
            state = storage.load_state()
        with self._lock:
            was_active = self.neighbor_card_active
            self.neighbor_card_active = False
            self.pill_hovering = False
        if state.get("pill_mode") and was_active:
            self.apply_window_mode(state, reposition=False)

    def get_latest_event(self, since: int = 0) -> dict[str, Any]:
        with self._lock:
            filtered = [dict(e) for e in self._events if e["seq"] > since]
            return {
                "seq": self._last_event["seq"],
                "type": self._last_event["type"],
                "payload": self._last_event["payload"],
                "events": filtered,
            }

    def scan_neighbor_now(self, *, data_url: str | None = None, from_hotkey: bool = False) -> dict[str, Any]:
        neighbors = storage.load_neighbors()
        tmp_path: str | None = None
        try:
            if data_url:
                if len(data_url.encode("utf-8", errors="ignore")) > MAX_UPLOAD_BYTES * 2:
                    raise ValueError("Imagem excede 12 MB.")
                tmp_path = scanner.save_data_url_to_temp(data_url)
            else:
                tmp_path = self.capture_screen_hiding_self(delay_sec=0.0)
            result = scanner.detect_neighbor_in_image(tmp_path, neighbors)
        finally:
            if tmp_path:
                scanner.safe_unlink(tmp_path)

        if result.get("found"):
            self.activate_neighbor_card_if_pill()

        self.emit_event(
            "neighbor_detected",
            {"source": "hotkey" if from_hotkey else "manual", **result},
        )
        return result


def make_handler_class(controller: HubController) -> type[BaseHTTPRequestHandler]:
    class HubRequestHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, status: int, data: Any) -> None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if self.close_connection:
                self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def _send_bytes(
            self,
            status: int,
            content_type: str,
            body: bytes,
            cache_control: str = "no-store",
            etag: str | None = None,
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache_control)
            if etag:
                self.send_header("ETag", etag)
            if self.close_connection:
                self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def _send_not_modified(self, etag: str, cache_control: str) -> None:
            self.send_response(HTTPStatus.NOT_MODIFIED)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", cache_control)
            if self.close_connection:
                self.send_header("Connection", "close")
            self.end_headers()

        def _send_cached_image(self, content_type: str, body: bytes) -> None:
            etag = f'"{hashlib.sha1(body).hexdigest()[:16]}"'
            cache_control = "public, max-age=604800, immutable"
            if _etag_matches(self.headers.get("If-None-Match"), etag):
                self._send_not_modified(etag, cache_control)
                return
            self._send_bytes(HTTPStatus.OK, content_type, body, cache_control=cache_control, etag=etag)

        def _read_json_body(
            self, max_bytes: int = 16 * 1024 * 1024
        ) -> tuple[dict[str, Any] | None, str | None, int]:
            raw_len = self.headers.get("Content-Length", "0").strip()
            try:
                content_length = int(raw_len) if raw_len else 0
            except ValueError:
                return None, "Content-Length inválido.", HTTPStatus.BAD_REQUEST
            if content_length < 0:
                return None, "Content-Length inválido.", HTTPStatus.BAD_REQUEST
            if content_length > max_bytes:
                self.close_connection = True
                return None, "Payload grande demais.", HTTPStatus.REQUEST_ENTITY_TOO_LARGE
            if content_length == 0:
                return {}, None, HTTPStatus.OK
            raw_bytes = self.rfile.read(content_length)
            try:
                parsed = json.loads(raw_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None, "JSON inválido.", HTTPStatus.BAD_REQUEST
            if not isinstance(parsed, dict):
                return None, "JSON deve ser objeto.", HTTPStatus.BAD_REQUEST
            return parsed, None, HTTPStatus.OK

        def _serve_static(self, req_path: str) -> None:
            clean_path = urllib.parse.unquote(req_path.split("?", 1)[0])
            if clean_path in ("", "/"):
                clean_path = "/index.html"
            rel = clean_path.lstrip("/")
            web_root = WEB_DIR.resolve()
            candidate = (web_root / rel).resolve()
            try:
                candidate.relative_to(web_root)
            except ValueError:
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "Negado."})
                return
            if not candidate.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Não encontrado."})
                return
            ctype, _ = mimetypes.guess_type(str(candidate))
            if not ctype:
                ctype = "application/octet-stream"
            if candidate.suffix.lower() == ".js":
                ctype = "application/javascript; charset=utf-8"
            elif ctype.startswith("text/") and "charset=" not in ctype:
                ctype = f"{ctype}; charset=utf-8"
            try:
                st = candidate.stat()
            except OSError:
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Não encontrado."})
                return
            etag = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
            cache_control = (
                "public, max-age=3600"
                if clean_path.lower() in ("/icon.png", "/app.ico")
                else "no-cache"
            )
            if _etag_matches(self.headers.get("If-None-Match"), etag):
                self._send_not_modified(etag, cache_control)
                return
            self._send_bytes(
                HTTPStatus.OK,
                ctype,
                candidate.read_bytes(),
                cache_control=cache_control,
                etag=etag,
            )

        def do_GET(self) -> None:
            parsed_url = urllib.parse.urlparse(self.path)
            path = parsed_url.path
            qs = urllib.parse.parse_qs(parsed_url.query)

            if path == "/api/ping":
                state = storage.load_state()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "app": "petit-planet-hub",
                        "port": controller.port,
                        "version": APP_VERSION,
                        "data_version": state.get("data_version", "2026.12.31.1"),
                        "reset_utc_hour": storage.RESET_UTC_HOUR,
                        "auto_launched": controller.auto_launched,
                        "pill_mode": bool(state.get("pill_mode", False)),
                        "auto_neighbor_watch": bool(state.get("auto_neighbor_watch", True)),
                        "auto_hide_on_alt_tab": bool(state.get("auto_hide_on_alt_tab", True)),
                        "manual_open": bool(controller.manual_open),
                        "auto_hidden": bool(controller.auto_hidden),
                        "hotkeys": dict(controller.hotkey_status),
                    },
                )
                return

            if path == "/api/bootstrap":
                state = storage.load_state()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "state": state,
                        "daily_meta": storage.DAILY_TASK_META,
                        "creatures": storage.load_all_creatures(state),
                        "neighbors": storage.load_neighbors(),
                        "crops": storage.load_crops_flowers(),
                        "recipes": storage.load_recipes(),
                        "app_version": APP_VERSION,
                        "system_language": storage.detect_system_language(),
                        "reset_utc_hour": storage.RESET_UTC_HOUR,
                        "img_cache": image_resolver.cache_stats(),
                        "port": controller.port,
                    },
                )
                return

            if path == "/api/state":
                self._send_json(HTTPStatus.OK, storage.load_state())
                return

            if path == "/api/events":
                since = 0
                if "since" in qs and qs["since"]:
                    try:
                        since = max(0, int(qs["since"][0]))
                    except ValueError:
                        since = 0
                self._send_json(HTTPStatus.OK, controller.get_latest_event(since=since))
                return

            if path == "/api/img":
                kind = (qs.get("kind", ["creature"])[0] or "creature").strip().lower()
                name = (qs.get("name", [""])[0] or "").strip()
                alt = (qs.get("alt", [""])[0] or "").strip()
                direct_url = (qs.get("url", [""])[0] or "").strip()
                if direct_url and image_resolver._is_allowed_image_url(direct_url):
                    hit = image_resolver._download_and_resize(direct_url)
                    if hit:
                        self._send_cached_image(hit[1], hit[0])
                        return
                if not name:
                    body, mime = image_resolver.make_fallback_svg(kind, "?")
                    self._send_cached_image(mime, body)
                    return
                fallbacks = [x.strip() for x in alt.split("|") if x.strip()] if alt else None
                body, mime = image_resolver.resolve_image(kind, name, fallbacks)
                self._send_cached_image(mime, body)
                return

            if path == "/api/update/check":
                state = storage.load_state()
                url = (qs.get("url", [state.get("remote_manifest_url", "")])[0] or "").strip()
                res = updater.check_for_updates(
                    url,
                    current_app_version=APP_VERSION,
                    current_data_version=str(state.get("data_version", "2026.12.31.1")),
                )
                self._send_json(HTTPStatus.OK if res.get("ok") else HTTPStatus.BAD_REQUEST, res)
                return

            if path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Endpoint não encontrado."})
                return

            self._serve_static(path)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]

            if path == "/api/state":
                body, err, code = self._read_json_body(max_bytes=2 * 1024 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                prev_state = storage.load_state()
                updated = storage.update_state(body)
                if "auto_hide_on_alt_tab" in body:
                    controller.set_auto_hide_enabled(bool(updated.get("auto_hide_on_alt_tab", True)))
                if "pill_mode" in body and bool(body["pill_mode"]) != bool(prev_state.get("pill_mode")):
                    controller.apply_window_mode(updated, reposition=False)
                else:
                    if "always_on_top" in body and not controller.headless and controller.window is not None:
                        try:
                            controller.window.on_top = bool(updated.get("always_on_top", True))
                        except Exception:
                            pass
                    if "opacity" in body and not updated.get("pill_mode"):
                        controller.apply_win32_opacity(float(updated.get("opacity", 0.96)))
                self._send_json(HTTPStatus.OK, updated)
                return

            if path == "/api/wake":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                manual = bool(body.get("manual", True))
                res = controller.wake(manual=manual)
                self._send_json(HTTPStatus.OK, res)
                return

            if path in ("/api/scan-screen", "/api/scan-upload"):
                self._send_json(
                    HTTPStatus.GONE,
                    {"ok": False, "error": "Scanner OCR do Omnifólio foi removido na v5.0."},
                )
                return

            if path == "/api/scan-neighbor":
                body, err, code = self._read_json_body(max_bytes=18 * 1024 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                data_url = body.get("data_url")
                if data_url is not None and not isinstance(data_url, str):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "data_url inválido."})
                    return
                try:
                    result = controller.scan_neighbor_now(data_url=data_url, from_hotkey=False)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                    return
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/toggle-pill":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                pill_mode = body.get("pill_mode") if "pill_mode" in body else None
                neighbor_card = body.get("neighbor_card") if "neighbor_card" in body else None
                res = controller.toggle_pill(
                    pill_mode=bool(pill_mode) if pill_mode is not None else None,
                    neighbor_card=bool(neighbor_card) if neighbor_card is not None else None,
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/pill-hover":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                hovering = bool(body.get("hovering", False))
                neighbor_card = body.get("neighbor_card") if "neighbor_card" in body else None
                res = controller.set_pill_hover(
                    hovering=hovering,
                    neighbor_card=bool(neighbor_card) if neighbor_card is not None else None,
                )
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/open-wiki":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                try:
                    res = controller.open_wiki_window(body.get("url", ""), body.get("title", "Petit Planet Wiki"))
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                    return
                except Exception as exc:
                    self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/window-action":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                try:
                    res = controller.perform_window_action(body.get("action", ""))
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/update/apply":
                body, err, code = self._read_json_body(max_bytes=64 * 1024)
                if err is not None or body is None:
                    self._send_json(code, {"ok": False, "error": err})
                    return
                state = storage.load_state()
                url = str(body.get("url") or state.get("remote_manifest_url") or "").strip()
                include_app = bool(body.get("include_app", False))
                res = updater.apply_remote_update(url, include_app=include_app)
                if res.get("ok") and res.get("remote_data_version"):
                    storage.update_state({"data_version": res["remote_data_version"]})
                self._send_json(HTTPStatus.OK if res.get("ok") else HTTPStatus.BAD_REQUEST, res)
                return

            if path == "/api/cache/clear-images":
                removed = image_resolver.clear_image_cache()
                self._send_json(HTTPStatus.OK, {"ok": True, "removed": removed, "stats": image_resolver.cache_stats()})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Endpoint não encontrado."})

    return HubRequestHandler


def bind_http_server(
    controller: HubController, requested_port: int | None = None
) -> tuple[ThreadingHTTPServer, int]:
    if requested_port == FORBIDDEN_PORT:
        raise ValueError(f"Porta {FORBIDDEN_PORT} proibida.")
    candidates = FALLBACK_PORTS if requested_port in (None, DEFAULT_PORT) else [requested_port]
    handler_cls = make_handler_class(controller)
    last_err: OSError | None = None

    class ReusableThreadingHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True

    for port in candidates:
        if port == FORBIDDEN_PORT:
            continue
        try:
            httpd = ReusableThreadingHTTPServer(("127.0.0.1", port), handler_cls)
            httpd.daemon_threads = True
            controller.port = port
            controller._httpd = httpd
            return httpd, port
        except OSError as exc:
            last_err = exc
    raise RuntimeError(f"Sem porta disponível em {candidates}: {last_err}")


def _hotkey_loop(controller: HubController, ready_event: threading.Event) -> None:
    if sys.platform != "win32":
        ready_event.set()
        return
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    controller._hotkey_tid = int(kernel32.GetCurrentThreadId())

    msg = wintypes.MSG()
    user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_NOREMOVE)

    reg_t = bool(user32.RegisterHotKey(None, HOTKEY_ID_TOGGLE_PILL, MOD_CONTROL | MOD_NOREPEAT, VK_T))
    reg_v = bool(
        user32.RegisterHotKey(None, HOTKEY_ID_SCAN_NEIGHBOR, MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT, VK_V)
    )
    controller.hotkey_status["ctrl_t"] = reg_t
    controller.hotkey_status["ctrl_shift_v"] = reg_v
    ready_event.set()

    try:
        while not controller.stop_event.is_set():
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            if msg.message == WM_HOTKEY:
                hotkey_id = int(msg.wParam)
                if hotkey_id == HOTKEY_ID_TOGGLE_PILL:
                    try:
                        if controller.auto_hidden:
                            controller.wake(manual=True)
                        else:
                            controller.toggle_pill()
                    except Exception:
                        pass
                elif hotkey_id == HOTKEY_ID_SCAN_NEIGHBOR:
                    threading.Thread(
                        target=lambda: _safe_hotkey_neighbor_scan(controller), daemon=True
                    ).start()
            else:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        for flag, hid in ((reg_t, HOTKEY_ID_TOGGLE_PILL), (reg_v, HOTKEY_ID_SCAN_NEIGHBOR)):
            if flag:
                try:
                    user32.UnregisterHotKey(None, hid)
                except Exception:
                    pass


def _safe_hotkey_neighbor_scan(controller: HubController) -> None:
    try:
        controller.scan_neighbor_now(from_hotkey=True)
    except Exception:
        pass


def _focus_visibility_loop(controller: HubController) -> None:
    """Auto-hide Hub when Alt+Tabbing away from PetitPlanet.exe or another fullscreen app is active."""
    cached_game_running = False
    game_running_checked_at: float | None = None
    while not controller.stop_event.wait(FOCUS_POLL_INTERVAL_SEC):
        try:
            auto_hide_enabled = controller.get_auto_hide_enabled()
            fg_kind = controller.get_foreground_kind()
            now = time.monotonic()
            if fg_kind == "game":
                cached_game_running = True
                game_running_checked_at = now
            elif (
                game_running_checked_at is None
                or (now - game_running_checked_at) >= GAME_RUNNING_CACHE_TTL_SEC
            ):
                cached_game_running = is_game_running(GAME_EXE_NAME)
                game_running_checked_at = now
            game_running = cached_game_running
            other_fullscreen = (
                (fg_kind == "other")
                and (not controller.auto_hidden)
                and controller.is_foreground_fullscreen_other()
            )
            action = controller.evaluate_focus_visibility(
                fg_kind,
                game_running,
                auto_hide_enabled,
                other_fullscreen=other_fullscreen,
            )
            if action == "hide":
                controller.set_auto_hidden(True)
            elif action == "show":
                controller.set_auto_hidden(False, activate=False)
        except Exception:
            continue


def evaluate_auto_neighbor_transition(
    active_id: str | None,
    detected_id: str | None,
    miss_streak: int,
    *,
    miss_limit: int = 2,
    gifted_ids: Any = None,
) -> tuple[str | None, int, str | None]:
    """Pure state transition for auto neighbor popup: returns (next_active_id, next_miss, action)."""
    gifted_set = {str(g).strip().lower() for g in (gifted_ids or ())}
    if active_id and str(active_id).strip().lower() in gifted_set:
        return None, 0, "clear"
    det = str(detected_id or "").strip().lower()
    if det and det not in NON_GIFTABLE_NPC_IDS and det not in gifted_set:
        if det != active_id:
            return det, 0, "show"
        return active_id, 0, None
    if active_id:
        next_miss = miss_streak + 1
        if next_miss >= miss_limit:
            return None, 0, "clear"
        return active_id, next_miss, None
    return None, 0, None


def _auto_neighbor_watcher_loop(controller: HubController) -> None:
    prev_sig = None
    active_neighbor_id: str | None = None
    miss_streak = 0

    while True:
        wait_sec = AUTO_NEIGHBOR_ACTIVE_POLL_SEC if active_neighbor_id else AUTO_NEIGHBOR_POLL_INTERVAL_SEC
        if controller.stop_event.wait(wait_sec):
            break
        pil_img = None
        try:
            if controller.auto_hidden or not scanner.is_process_foreground(GAME_EXE_NAME):
                prev_sig = None
                continue
            state = storage.load_state()
            if not state.get("auto_neighbor_watch", True):
                prev_sig = None
                if active_neighbor_id:
                    active_neighbor_id = None
                    miss_streak = 0
                    controller.deactivate_neighbor_card_if_pill(state)
                    controller.emit_event("neighbor_cleared", {"source": "auto_watcher"})
                continue

            gifted_set = {str(g).strip().lower() for g in (state.get("gifted_neighbors") or [])}
            if active_neighbor_id and active_neighbor_id in gifted_set:
                active_neighbor_id = None
                miss_streak = 0
                controller.deactivate_neighbor_card_if_pill(state)
                controller.emit_event("neighbor_cleared", {"source": "auto_watcher"})
                continue

            pil_img = scanner.capture_dialogue_roi_image()
            curr_sig = scanner.compute_roi_signature(pil_img)
            changed = scanner.roi_changed(prev_sig, curr_sig)
            prev_sig = curr_sig

            # Skip OCR when screen hasn't changed UNLESS confirming a dialogue close miss
            if not changed and not (active_neighbor_id and miss_streak > 0):
                continue

            neighbors = [
                n for n in storage.load_neighbors()
                if str(n.get("id", "")).strip().lower() not in NON_GIFTABLE_NPC_IDS
                and str(n.get("id", "")).strip().lower() not in gifted_set
            ]
            result = scanner.detect_neighbor_from_pil(pil_img, neighbors)
            detected_id = None
            if result.get("found") and isinstance(result.get("neighbor"), dict):
                detected_id = str(result["neighbor"].get("id", "")).strip().lower() or None

            active_neighbor_id, miss_streak, action = evaluate_auto_neighbor_transition(
                active_neighbor_id, detected_id, miss_streak, miss_limit=2, gifted_ids=gifted_set
            )
            if action == "show":
                controller.activate_neighbor_card_if_pill(state)
                controller.emit_event("neighbor_detected", {"source": "auto_watcher", **result})
            elif action == "clear":
                controller.deactivate_neighbor_card_if_pill(state)
                controller.emit_event("neighbor_cleared", {"source": "auto_watcher"})
        except Exception:
            continue
        finally:
            if pil_img is not None:
                try:
                    pil_img.close()
                except Exception:
                    pass


def _shutdown_background(controller: HubController, httpd: ThreadingHTTPServer) -> None:
    controller.stop_event.set()
    if controller._hotkey_tid and sys.platform == "win32":
        try:
            ctypes.windll.user32.PostThreadMessageW(controller._hotkey_tid, WM_QUIT, 0, 0)
        except Exception:
            pass
    try:
        httpd.shutdown()
    except Exception:
        pass
    try:
        httpd.server_close()
    except Exception:
        pass


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Petit Planet Hub Desktop Overlay")
    parser.add_argument("--auto-launched", action="store_true")
    parser.add_argument("--headless-test", action="store_true")
    parser.add_argument("--port", type=int, default=None)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass
        scanner._ensure_dpi_awareness()
    args = parse_args(argv)
    if args.port == FORBIDDEN_PORT:
        print(f"Erro: porta {FORBIDDEN_PORT} proibida.", file=sys.stderr)
        return 2

    if not args.headless_test:
        target_ping_port = args.port if args.port else DEFAULT_PORT
        if _try_wake_existing_instance(manual=not bool(args.auto_launched), port=target_ping_port):
            return 0

    controller = HubController(auto_launched=bool(args.auto_launched), headless=bool(args.headless_test))
    httpd, port = bind_http_server(controller, args.port)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    image_resolver.warm_index_async()

    if args.headless_test:
        print(json.dumps({"ok": True, "headless": True, "port": port}), flush=True)
        try:
            while not controller.stop_event.wait(0.25):
                pass
        except KeyboardInterrupt:
            pass
        finally:
            _shutdown_background(controller, httpd)
        return 0

    os.environ.setdefault("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", WEBVIEW2_LEAN_ARGS)
    import webview

    state = storage.load_state()
    initial_theme = str(state.get("theme", "light")).strip().lower()
    initial_bg = "#151923" if initial_theme == "dark" else "#F6F3EC"
    initial_pill = bool(state.get("pill_mode", False))
    init_w, init_h = PILL_SIZE if initial_pill else FULL_SIZE
    left, top, right, _bottom = _get_work_area()
    init_x = max(left, right - init_w - EDGE_MARGIN)
    init_y = max(top, top + EDGE_MARGIN)

    # CRITICAL FIX: easy_drag=False so the opacity slider works cleanly without dragging!
    window = webview.create_window(
        APP_TITLE,
        f"http://127.0.0.1:{port}/",
        width=init_w,
        height=init_h,
        x=init_x,
        y=init_y,
        min_size=(160, 36),
        frameless=True,
        easy_drag=False,
        on_top=bool(state.get("always_on_top", True)),
        background_color=initial_bg,
    )
    controller.attach_window(window)

    hotkey_ready = threading.Event()
    hotkey_thread = threading.Thread(target=_hotkey_loop, args=(controller, hotkey_ready), daemon=True)
    watcher_thread = threading.Thread(target=_auto_neighbor_watcher_loop, args=(controller,), daemon=True)
    focus_thread = threading.Thread(target=_focus_visibility_loop, args=(controller,), daemon=True)

    def _on_closed() -> None:
        _shutdown_background(controller, httpd)

    def _on_loaded() -> None:
        controller.apply_app_icon()
        controller.apply_window_mode(storage.load_state(), reposition=True)

    window.events.closed += _on_closed
    window.events.loaded += _on_loaded

    def _start_threads() -> None:
        hotkey_thread.start()
        hotkey_ready.wait(timeout=2.0)
        watcher_thread.start()
        focus_thread.start()
        for _ in range(12):
            if controller.stop_event.is_set():
                return
            if controller._find_hwnd():
                controller.apply_app_icon()
                controller.apply_window_mode(storage.load_state(), reposition=True)
                break
            time.sleep(0.15)

    try:
        webview.start(_start_threads)
    finally:
        _shutdown_background(controller, httpd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
