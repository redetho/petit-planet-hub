from __future__ import annotations

import copy
import ctypes
import json
import locale
import math
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CREATURES_PATH = DATA_DIR / "creatures.json"
NEIGHBORS_PATH = DATA_DIR / "neighbors.json"
CROPS_PATH = DATA_DIR / "crops_flowers.json"
RECIPES_PATH = DATA_DIR / "recipes.json"
STATE_PATH = DATA_DIR / "user_state.json"

_LOCK = threading.RLock()
_JSON_CACHE: dict[Path, tuple[int, int, Any]] = {}
_STATE_CACHE_KEY: tuple[Path, int, int, str] | None = None
_STATE_CACHE_VAL: dict[str, Any] | None = None

RESET_HOUR = 8
RESET_UTC_HOUR = 11
VALID_SEASONS = {"spring", "summer", "autumn", "winter"}
VALID_WEATHERS = {"any", "rain", "snow"}
VALID_REGIONS = {"all", "hexia", "taffeh", "islet"}
VALID_LANGUAGES = {"auto", "pt-BR", "en"}
MAX_CUSTOM_ITEMS = 200
MAX_TIMERS = 60

DAILY_TASK_META: list[dict[str, str]] = [
    {"id": "stardash", "label": "Stardash", "label_en": "Stardash", "desc": "Pedidos diários", "desc_en": "Daily orders"},
    {"id": "galactic_bazaar", "label": "Bazar Galáctico", "label_en": "Galactic Bazaar", "desc": "Checar cotação", "desc_en": "Check daily rates"},
    {"id": "flowers_tea", "label": "Flores & Chá", "label_en": "Flowers & Tea", "desc": "Colher (0 energia)", "desc_en": "Pick (0 energy)"},
    {"id": "shore_sweep", "label": "Praia", "label_en": "Shore Sweep", "desc": "Conchas e mariscos", "desc_en": "Shells & shore loot"},
    {"id": "fish_cook", "label": "Pesca & Cozinha", "label_en": "Fish & Cook", "desc": "Receitas +30%", "desc_en": "Recipes +30%"},
    {"id": "neighbors_stars", "label": "Vizinhos", "label_en": "Neighbors", "desc": "Conversa e presente", "desc_en": "Chat & daily gift"},
    {"id": "starsea_voyage", "label": "Starsea Voyage", "label_en": "Starsea Voyage", "desc": "Ilhotas e raros", "desc_en": "Islets & rares"},
]
DAILY_TASK_IDS: list[str] = [item["id"] for item in DAILY_TASK_META]


def detect_system_language() -> str:
    """Detect OS UI language, returning 'pt-BR' for Portuguese systems or 'en' otherwise."""
    if sys.platform == "win32":
        try:
            lang_id = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
            if (lang_id & 0x3FF) == 0x16:
                return "pt-BR"
            if lang_id:
                return "en"
        except Exception:
            pass
    try:
        loc = locale.getlocale()[0] or ""
        if loc.lower().startswith("pt"):
            return "pt-BR"
    except Exception:
        pass
    return "en"


def compute_reset_key(now: datetime | None = None) -> str:
    """Return YYYY-MM-DD key anchored at 11:00 UTC (= 08:00 BRT UTC-3)."""
    if now is None:
        utc_now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        local_tz = datetime.now().astimezone().tzinfo
        utc_now = now.replace(tzinfo=local_tz).astimezone(timezone.utc)
    else:
        utc_now = now.astimezone(timezone.utc)
    shifted = utc_now - timedelta(hours=RESET_UTC_HOUR)
    return shifted.strftime("%Y-%m-%d")


def default_state(now: datetime | None = None) -> dict[str, Any]:
    return {
        "caught_ids": [],
        "caught_crop_ids": [],
        "caught_flower_ids": [],
        "omnidex_totals": {},
        "season": "winter",
        "weather": "any",
        "region": "all",
        "dough_current": 0,
        "dough_goal": 100000,
        "show_dough_goal": False,
        "wood_count": 0,
        "dailies": {task_id: False for task_id in DAILY_TASK_IDS},
        "hidden_dailies": [],
        "custom_dailies": [],
        "gifted_neighbors": [],
        "last_reset_key": compute_reset_key(now),
        "timers": [],
        "custom_creatures": [],
        "always_on_top": True,
        "pill_mode": False,
        "pill_pos": None,
        "opacity": 0.96,
        "auto_neighbor_watch": True,
        "auto_hide_on_alt_tab": True,
        "pinned_ids": [],
        "sound_enabled": True,
        "theme": "light",
        "language": "auto",
        "onboarding_done": False,
        "seasonal_fx": True,
        "remote_manifest_url": "https://raw.githubusercontent.com/redetho/petit-planet-hub/main/manifest.json",
        "auto_check_updates": True,
        "data_version": "2026.12.31.1",
    }


def _safe_int(value: Any, fallback: int, minimum: int = 0, maximum: int = 999_999_999) -> int:
    if isinstance(value, bool):
        return fallback
    try:
        num = float(value)
    except (TypeError, ValueError):
        return fallback
    if not math.isfinite(num):
        return fallback
    return max(minimum, min(maximum, int(round(num))))


def _safe_float(value: Any, fallback: float, minimum: float = 0.25, maximum: float = 1.0) -> float:
    if isinstance(value, bool):
        return fallback
    try:
        num = float(value)
    except (TypeError, ValueError):
        return fallback
    if not math.isfinite(num):
        return fallback
    return round(max(minimum, min(maximum, num)), 3)


def _safe_str_list(value: Any, fallback: list[str] | None = None, limit: int = 2000) -> list[str]:
    if not isinstance(value, list):
        return list(fallback) if fallback is not None else []
    cleaned = []
    seen = set()
    for item in value[:limit]:
        s = str(item).strip()
        if s and s not in seen:
            seen.add(s)
            cleaned.append(s)
    return sorted(cleaned)


def _sanitize_custom_dailies(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(value[:MAX_CUSTOM_ITEMS]):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()[:80]
        if not title:
            continue
        cid = str(item.get("id") or f"custom_{idx}").strip()[:64]
        subtitle = str(item.get("subtitle", "")).strip()[:120]
        out.append(
            {
                "id": cid,
                "title": title,
                "subtitle": subtitle,
                "done": bool(item.get("done", False)),
            }
        )
    return out


def _sanitize_timers(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(value[:MAX_TIMERS]):
        if not isinstance(item, dict):
            continue
        label = str(item.get("label", "Timer")).strip()[:60] or "Timer"
        end_ts = item.get("end_ts", 0)
        try:
            end_num = float(end_ts)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(end_num) or end_num <= 0:
            continue
        out.append(
            {
                "id": str(item.get("id") or f"timer_{idx}").strip()[:64],
                "label": label,
                "end_ts": int(end_num),
                "duration_min": _safe_int(item.get("duration_min", 0), 0, 0, 10080),
            }
        )
    return out


def _sanitize_omnidex_totals(value: Any) -> dict[str, dict[str, int]]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, dict[str, int]] = {}
    for k in ("fish", "insect", "shore", "crop", "flower", "creatures"):
        entry = value.get(k)
        if not isinstance(entry, dict):
            continue
        cur = _safe_int(entry.get("current", 0), 0, 0, 10000)
        tot = _safe_int(entry.get("total", 0), 0, 0, 10000)
        if tot > 0:
            out[k] = {"current": min(cur, tot), "total": tot}
    return out


def _sanitize_pill_pos(value: Any) -> list[int] | None:
    if not isinstance(value, list) or len(value) != 2:
        return None
    out: list[int] = []
    for coord in value:
        if isinstance(coord, bool):
            return None
        try:
            num = float(coord)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(num):
            return None
        out.append(int(round(num)))
    x = max(-4000, min(10000, out[0]))
    y = max(-2000, min(10000, out[1]))
    return [x, y]


def check_and_apply_daily_reset(
    state: dict[str, Any], now: datetime | None = None
) -> tuple[dict[str, Any], bool]:
    """Reset built-in dailies, custom dailies, and gifted neighbors at 08:00."""
    current_key = compute_reset_key(now)
    was_reset = False
    if state.get("last_reset_key") != current_key:
        state["dailies"] = {task_id: False for task_id in DAILY_TASK_IDS}
        custom = state.get("custom_dailies", [])
        if isinstance(custom, list):
            for item in custom:
                if isinstance(item, dict):
                    item["done"] = False
        state["gifted_neighbors"] = []
        state["last_reset_key"] = current_key
        was_reset = True
    else:
        raw_dailies = state.get("dailies")
        clean_dailies = {task_id: False for task_id in DAILY_TASK_IDS}
        if isinstance(raw_dailies, dict):
            for task_id in DAILY_TASK_IDS:
                clean_dailies[task_id] = bool(raw_dailies.get(task_id, False))
        state["dailies"] = clean_dailies
        if not isinstance(state.get("custom_dailies"), list):
            state["custom_dailies"] = []
        if not isinstance(state.get("gifted_neighbors"), list):
            state["gifted_neighbors"] = []
    return state, was_reset


def _merge_and_sanitize(loaded: Any, now: datetime | None = None) -> dict[str, Any]:
    defaults = default_state(now)
    if not isinstance(loaded, dict):
        return defaults
    state = dict(defaults)
    if isinstance(loaded.get("dailies"), dict):
        state["dailies"] = {
            tid: bool(loaded["dailies"].get(tid, False)) for tid in DAILY_TASK_IDS
        }
    if "caught_ids" in loaded:
        state["caught_ids"] = _safe_str_list(loaded["caught_ids"])
    if "caught_crop_ids" in loaded:
        state["caught_crop_ids"] = _safe_str_list(loaded["caught_crop_ids"])
    if "caught_flower_ids" in loaded:
        state["caught_flower_ids"] = _safe_str_list(loaded["caught_flower_ids"])
    if "omnidex_totals" in loaded:
        state["omnidex_totals"] = _sanitize_omnidex_totals(loaded["omnidex_totals"])
    if "hidden_dailies" in loaded:
        state["hidden_dailies"] = [
            tid for tid in _safe_str_list(loaded["hidden_dailies"]) if tid in DAILY_TASK_IDS
        ]
    if "gifted_neighbors" in loaded:
        state["gifted_neighbors"] = _safe_str_list(loaded["gifted_neighbors"])
    if "season" in loaded and loaded["season"] in VALID_SEASONS:
        state["season"] = loaded["season"]
    if "weather" in loaded and loaded["weather"] in VALID_WEATHERS:
        state["weather"] = loaded["weather"]
    if "region" in loaded and loaded["region"] in VALID_REGIONS:
        state["region"] = loaded["region"]
    if "dough_current" in loaded:
        state["dough_current"] = _safe_int(loaded["dough_current"], 0, 0, 999_999_999)
    if "dough_goal" in loaded:
        state["dough_goal"] = _safe_int(loaded["dough_goal"], 100000, 1, 999_999_999)
    if "show_dough_goal" in loaded:
        state["show_dough_goal"] = bool(loaded["show_dough_goal"])
    if "wood_count" in loaded:
        state["wood_count"] = _safe_int(loaded["wood_count"], 0, 0, 999_999_999)
    if "custom_dailies" in loaded:
        state["custom_dailies"] = _sanitize_custom_dailies(loaded["custom_dailies"])
    if "timers" in loaded:
        state["timers"] = _sanitize_timers(loaded["timers"])
    if "custom_creatures" in loaded and isinstance(loaded["custom_creatures"], list):
        state["custom_creatures"] = [
            c for c in loaded["custom_creatures"][:MAX_CUSTOM_ITEMS] if isinstance(c, dict) and c.get("id")
        ]
    if "always_on_top" in loaded:
        state["always_on_top"] = bool(loaded["always_on_top"])
    if "pill_mode" in loaded:
        state["pill_mode"] = bool(loaded["pill_mode"])
    if "pill_pos" in loaded:
        state["pill_pos"] = _sanitize_pill_pos(loaded["pill_pos"])
    if "opacity" in loaded:
        state["opacity"] = _safe_float(loaded["opacity"], 0.96, 0.25, 1.0)
    if "auto_neighbor_watch" in loaded:
        state["auto_neighbor_watch"] = bool(loaded["auto_neighbor_watch"])
    if "auto_hide_on_alt_tab" in loaded:
        state["auto_hide_on_alt_tab"] = bool(loaded["auto_hide_on_alt_tab"])
    if "pinned_ids" in loaded:
        state["pinned_ids"] = _safe_str_list(loaded["pinned_ids"], [], limit=6)
    if "sound_enabled" in loaded:
        state["sound_enabled"] = bool(loaded["sound_enabled"])
    if "theme" in loaded and loaded["theme"] in ("light", "dark"):
        state["theme"] = loaded["theme"]
    if "language" in loaded and loaded["language"] in VALID_LANGUAGES:
        state["language"] = loaded["language"]
    if "onboarding_done" in loaded:
        state["onboarding_done"] = bool(loaded["onboarding_done"])
    elif loaded.get("caught_ids") or loaded.get("gifted_neighbors") or loaded.get("last_reset_key"):
        # Silent migration for existing pre-v1.0 users so tour doesn't interrupt them
        state["onboarding_done"] = True
    if "seasonal_fx" in loaded:
        state["seasonal_fx"] = bool(loaded["seasonal_fx"])
    if "remote_manifest_url" in loaded:
        state["remote_manifest_url"] = str(loaded["remote_manifest_url"] or "").strip()[:500]
    if "auto_check_updates" in loaded:
        state["auto_check_updates"] = bool(loaded["auto_check_updates"])
    if "data_version" in loaded:
        state["data_version"] = str(loaded["data_version"] or "2026.12.31.1").strip()[:40]
    if "last_reset_key" in loaded and isinstance(loaded["last_reset_key"], str):
        state["last_reset_key"] = loaded["last_reset_key"]
    return state


def _load_json(path: Path, fallback: Any) -> Any:
    """Load JSON with thread-safe (resolved_path, mtime_ns, size) cache.

    Callers treat loaded catalog data as read-only; returns a shallow copy of
    top-level containers to prevent accidental container mutation without the
    CPU cost of deep-copying large catalogs on every request.
    """
    with _LOCK:
        try:
            resolved = path.resolve()
            st = resolved.stat()
        except OSError:
            return fallback
        cached = _JSON_CACHE.get(resolved)
        if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
            data = cached[2]
            return data.copy() if isinstance(data, (list, dict)) else data
        try:
            with resolved.open("r", encoding="utf-8") as fh:
                parsed = json.load(fh)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            return fallback
        _JSON_CACHE[resolved] = (st.st_mtime_ns, st.st_size, parsed)
        return parsed.copy() if isinstance(parsed, (list, dict)) else parsed


def load_creatures() -> list[dict[str, Any]]:
    data = _load_json(CREATURES_PATH, [])
    return data if isinstance(data, list) else []


def load_neighbors() -> list[dict[str, Any]]:
    data = _load_json(NEIGHBORS_PATH, [])
    return data if isinstance(data, list) else []


def load_crops_flowers() -> dict[str, Any]:
    data = _load_json(CROPS_PATH, {})
    return data if isinstance(data, dict) else {}


def load_recipes() -> dict[str, Any]:
    data = _load_json(RECIPES_PATH, {"cooking_recipes": [], "economy_tips": []})
    return data if isinstance(data, dict) else {"cooking_recipes": [], "economy_tips": []}


def load_all_creatures(state: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    base = load_creatures()
    if state is None:
        state = load_state()
    custom = state.get("custom_creatures", [])
    return base + (custom if isinstance(custom, list) else [])


def _save_state_unlocked(state: dict[str, Any]) -> None:
    global _STATE_CACHE_KEY, _STATE_CACHE_VAL
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_PATH.with_suffix(".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    tmp_path.replace(STATE_PATH)
    try:
        st = STATE_PATH.stat()
        current_key = compute_reset_key()
        if state.get("last_reset_key") == current_key:
            _STATE_CACHE_KEY = (STATE_PATH.resolve(), st.st_mtime_ns, st.st_size, current_key)
            _STATE_CACHE_VAL = copy.deepcopy(state)
        else:
            _STATE_CACHE_KEY = None
            _STATE_CACHE_VAL = None
    except OSError:
        _STATE_CACHE_KEY = None
        _STATE_CACHE_VAL = None


def load_state() -> dict[str, Any]:
    global _STATE_CACHE_KEY, _STATE_CACHE_VAL
    with _LOCK:
        reset_key = compute_reset_key()
        try:
            resolved = STATE_PATH.resolve()
            st = STATE_PATH.stat()
        except OSError:
            state = default_state()
            _save_state_unlocked(state)
            return copy.deepcopy(state)
        cache_key = (resolved, st.st_mtime_ns, st.st_size, reset_key)
        if _STATE_CACHE_KEY == cache_key and _STATE_CACHE_VAL is not None:
            return copy.deepcopy(_STATE_CACHE_VAL)
        corrupted = False
        try:
            with resolved.open("r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if not isinstance(loaded, dict):
                corrupted = True
                loaded = {}
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            corrupted = True
            loaded = {}
        merged = _merge_and_sanitize(loaded)
        merged, was_reset = check_and_apply_daily_reset(merged)
        if was_reset or corrupted:
            _save_state_unlocked(merged)
        else:
            _STATE_CACHE_KEY = cache_key
            _STATE_CACHE_VAL = copy.deepcopy(merged)
        return merged


def save_state(state: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        clean = _merge_and_sanitize(state)
        clean, _ = check_and_apply_daily_reset(clean)
        _save_state_unlocked(clean)
        return clean


def update_state(patch: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(patch, dict):
        return load_state()
    with _LOCK:
        reset_key = compute_reset_key()
        state: dict[str, Any] | None = None
        try:
            resolved = STATE_PATH.resolve()
            st = STATE_PATH.stat()
            cache_key = (resolved, st.st_mtime_ns, st.st_size, reset_key)
            if _STATE_CACHE_KEY == cache_key and _STATE_CACHE_VAL is not None:
                state = copy.deepcopy(_STATE_CACHE_VAL)
            else:
                try:
                    with resolved.open("r", encoding="utf-8") as fh:
                        raw = json.load(fh)
                except (json.JSONDecodeError, OSError, UnicodeDecodeError):
                    raw = {}
                state = _merge_and_sanitize(raw)
                state, _ = check_and_apply_daily_reset(state)
        except OSError:
            state = _merge_and_sanitize({})
            state, _ = check_and_apply_daily_reset(state)

        for key, value in patch.items():
            if key == "dailies" and isinstance(value, dict):
                for tid, flag in value.items():
                    if tid in DAILY_TASK_IDS:
                        state["dailies"][tid] = bool(flag)
            elif key == "caught_ids":
                state["caught_ids"] = _safe_str_list(value, state["caught_ids"])
            elif key == "caught_crop_ids":
                state["caught_crop_ids"] = _safe_str_list(value, state["caught_crop_ids"])
            elif key == "caught_flower_ids":
                state["caught_flower_ids"] = _safe_str_list(value, state["caught_flower_ids"])
            elif key == "omnidex_totals" and isinstance(value, dict):
                merged_totals = dict(state.get("omnidex_totals", {}))
                merged_totals.update(_sanitize_omnidex_totals(value))
                state["omnidex_totals"] = merged_totals
            elif key == "hidden_dailies":
                state["hidden_dailies"] = [
                    tid for tid in _safe_str_list(value, state["hidden_dailies"]) if tid in DAILY_TASK_IDS
                ]
            elif key == "gifted_neighbors":
                state["gifted_neighbors"] = _safe_str_list(value, state["gifted_neighbors"])
            elif key == "season" and value in VALID_SEASONS:
                state["season"] = value
            elif key == "weather" and value in VALID_WEATHERS:
                state["weather"] = value
            elif key == "region" and value in VALID_REGIONS:
                state["region"] = value
            elif key == "dough_current":
                state["dough_current"] = _safe_int(value, state["dough_current"], 0, 999_999_999)
            elif key == "dough_goal":
                state["dough_goal"] = _safe_int(value, state["dough_goal"], 1, 999_999_999)
            elif key == "show_dough_goal":
                state["show_dough_goal"] = bool(value)
            elif key == "wood_count":
                state["wood_count"] = _safe_int(value, state["wood_count"], 0, 999_999_999)
            elif key == "custom_dailies":
                state["custom_dailies"] = _sanitize_custom_dailies(value)
            elif key == "timers":
                state["timers"] = _sanitize_timers(value)
            elif key == "custom_creatures" and isinstance(value, list):
                state["custom_creatures"] = [
                    c for c in value[:MAX_CUSTOM_ITEMS] if isinstance(c, dict) and c.get("id")
                ]
            elif key == "always_on_top":
                state["always_on_top"] = bool(value)
            elif key == "pill_mode":
                state["pill_mode"] = bool(value)
            elif key == "pill_pos":
                state["pill_pos"] = _sanitize_pill_pos(value)
            elif key == "opacity":
                state["opacity"] = _safe_float(value, state["opacity"], 0.25, 1.0)
            elif key == "auto_neighbor_watch":
                state["auto_neighbor_watch"] = bool(value)
            elif key == "auto_hide_on_alt_tab":
                state["auto_hide_on_alt_tab"] = bool(value)
            elif key == "pinned_ids":
                state["pinned_ids"] = _safe_str_list(value, state.get("pinned_ids", []), limit=6)
            elif key == "sound_enabled":
                state["sound_enabled"] = bool(value)
            elif key == "theme" and value in ("light", "dark"):
                state["theme"] = value
            elif key == "language" and value in VALID_LANGUAGES:
                state["language"] = value
            elif key == "onboarding_done":
                state["onboarding_done"] = bool(value)
            elif key == "seasonal_fx":
                state["seasonal_fx"] = bool(value)
            elif key == "remote_manifest_url":
                state["remote_manifest_url"] = str(value or "").strip()[:500]
            elif key == "auto_check_updates":
                state["auto_check_updates"] = bool(value)
            elif key == "data_version":
                state["data_version"] = str(value or state["data_version"]).strip()[:40]
            elif key == "last_reset_key" and isinstance(value, str):
                state["last_reset_key"] = value

        _save_state_unlocked(state)
        return state
