from __future__ import annotations

import collections
import ctypes
import ctypes.wintypes as wintypes
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as hub_app
import scanner
import storage
import updater

# Lazy-import check: heavy CV/NumPy libraries must NOT be imported at startup
assert "cv2" not in sys.modules and "numpy" not in sys.modules, (
    f"Heavy modules eagerly imported at startup: cv2={'cv2' in sys.modules}, numpy={'numpy' in sys.modules}"
)

DATA_DIR = ROOT / "data"
WEB_DIR = ROOT / "web"
CREATURES_PATH = DATA_DIR / "creatures.json"
USER_STATE_PATH = DATA_DIR / "user_state.json"
MANIFEST_PATH = ROOT / "manifest.json"

REQUIRED_FIELDS = (
    "id",
    "name_en",
    "name_pt",
    "category",
    "habitat",
    "biome",
    "time",
    "weather",
    "seasons",
    "region",
    "price",
    "size",
    "shadow",
    "stars",
    "rarity",
    "album_pt",
    "tip",
    "image_url",
)
VALID_BIOMES = {"ocean", "river", "shore", "forest", "snow", "sky"}
VALID_RARITIES = {"common", "rare", "legendary"}
EXPECTED_ALBUMS = {
    "Salto do Abismo Oceânico: Banho de Neve",
    "Salto do Peixe no Rio: Banho de Neve",
    "Canção da Floresta Nevada",
    "Maré Torrencial: Banho de Neve",
}
# Print 1 (media_1798669640404_288ec2ee.jpg): 5 river snow fish
PRINT_1_ALBUM = "Salto do Peixe no Rio: Banho de Neve"
PRINT_1_FISH = [
    "Peixe-macarrão",
    "Peixe-médico",
    "Tetra Menta",
    "Ciclídeo Incubador",
    "Killi Cauda de Lira",
]
# Print 3 (official 12-fish Over the Abyssal Deeps: Snowfall album in exact slot order)
PRINT_3_ALBUM = "Salto do Abismo Oceânico: Banho de Neve"
PRINT_3_FISH = [
    "Cangulo-de-cauda-rosa",
    "Garoupa-tigre",
    "Rei Salmão",
    "Peixe-porco Laranja",
    "Chromis-do-mediterrâneo",
    "Linguado Leopardo",
    "Solha Pavão",
    "Arraia-fita Pintas-azuis",
    "Arraia-fita-redonda",
    "Linguado-pavão",
    "Atum-rabilho",
    "Bodião-cabeça-de-cavalo",
]


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _find_free_port(preferred: int = 8817) -> int:
    for port in [preferred] + list(range(8818, 8850)):
        if port == 8765:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("No free ephemeral port found (avoiding 8765).")


def _get_process_rss_mb(pid: int) -> float:
    """Read process WorkingSetSize (RSS equivalent) in MB on Windows via Win32 API."""
    if sys.platform != "win32":
        return -1.0

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010
    k32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    k32.CloseHandle.restype = wintypes.BOOL
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

    handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
    if not handle:
        handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        raise RuntimeError(f"OpenProcess failed for PID {pid}")
    try:
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            raise RuntimeError(f"GetProcessMemoryInfo failed for PID {pid}")
        return pmc.WorkingSetSize / (1024.0 * 1024.0)
    finally:
        k32.CloseHandle(handle)


def _http_get(url: str, timeout: float = 5.0) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, headers, resp.read()
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in exc.headers.items()}
        return exc.code, headers, exc.read()


def _http_post_json(url: str, payload: dict[str, Any] | None = None, timeout: float = 5.0) -> tuple[int, bytes]:
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def test_creatures_schema_and_albums() -> str:
    data = json.loads(CREATURES_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, list), "creatures.json must be a list"
    assert len(data) == 317, f"Expected 317 entries, got {len(data)}"

    cats = collections.Counter(c.get("category") for c in data)
    assert cats["fish"] == 139, f"Expected fish=139, got {cats['fish']}"
    assert cats["insect"] == 96, f"Expected insect=96, got {cats['insect']}"
    assert cats["shore"] == 82, f"Expected shore=82, got {cats['shore']}"
    assert set(cats.keys()) == {"fish", "insect", "shore"}, f"Unexpected categories: {cats}"

    ids: set[str] = set()
    names_en: set[str] = set()
    names_pt: set[str] = set()
    dup_ids: list[str] = []
    dup_en: list[str] = []
    dup_pt: list[str] = []
    missing_fields: list[str] = []
    bad_enums: list[str] = []
    bad_urls: list[str] = []
    by_album: dict[str, set[str]] = collections.defaultdict(set)

    for idx, c in enumerate(data):
        assert isinstance(c, dict), f"Entry {idx} is not a dict"
        for f in REQUIRED_FIELDS:
            if f not in c:
                missing_fields.append(f"{c.get('id', idx)} missing {f}")

        cid = c.get("id", "")
        nen = c.get("name_en", "")
        npt = c.get("name_pt", "")
        if cid in ids:
            dup_ids.append(cid)
        ids.add(cid)
        if nen in names_en:
            dup_en.append(nen)
        names_en.add(nen)
        if npt in names_pt:
            dup_pt.append(npt)
        names_pt.add(npt)

        biome = c.get("biome")
        rarity = c.get("rarity")
        stars = c.get("stars")
        if biome not in VALID_BIOMES:
            bad_enums.append(f"{cid}: invalid biome={biome!r}")
        if rarity not in VALID_RARITIES:
            bad_enums.append(f"{cid}: invalid rarity={rarity!r}")
        expected_rarity = (
            "common" if stars in (1, 2) else "rare" if stars == 3 else "legendary" if stars in (4, 5) else None
        )
        if expected_rarity is None or rarity != expected_rarity:
            bad_enums.append(f"{cid}: stars={stars!r} does not match rarity={rarity!r}")

        img_url = str(c.get("image_url", ""))
        if not img_url.startswith("https://meowdb.com/"):
            bad_urls.append(f"{cid}: {img_url!r}")

        by_album[str(c.get("album_pt", ""))].add(str(npt))

    assert not dup_ids, f"Duplicate ids: {dup_ids}"
    assert not dup_en, f"Duplicate name_en: {dup_en}"
    assert not dup_pt, f"Duplicate name_pt: {dup_pt}"
    assert not missing_fields, f"Missing fields (first 10): {missing_fields[:10]}"
    assert not bad_enums, f"Bad enums/stars (first 10): {bad_enums[:10]}"
    assert not bad_urls, f"Bad image_url (first 10): {bad_urls[:10]}"

    missing_albums = EXPECTED_ALBUMS - set(by_album.keys())
    assert not missing_albums, f"Missing exact albums: {sorted(missing_albums)}"

    p1_missing = [n for n in PRINT_1_FISH if n not in by_album[PRINT_1_ALBUM]]
    assert not p1_missing, f"Print 1 fish missing from '{PRINT_1_ALBUM}': {p1_missing}"

    p3_missing = [n for n in PRINT_3_FISH if n not in by_album[PRINT_3_ALBUM]]
    assert not p3_missing, f"Print 3 fish missing from '{PRINT_3_ALBUM}': {p3_missing}"

    # Verify exact 27 official albums & exact slot ordering
    ordered_albums: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    cat_albums: dict[str, set[str]] = collections.defaultdict(set)
    for c in data:
        assert isinstance(c.get("album_order"), int) and c["album_order"] >= 1, f"Bad album_order on {c['id']}"
        assert isinstance(c.get("game_id"), int) and c["game_id"] >= 1, f"Bad game_id on {c['id']}"
        ordered_albums[c["album_pt"]].append(c)
        cat_albums[c["category"]].add(c["album_pt"])
    for alb in ordered_albums:
        ordered_albums[alb].sort(key=lambda x: x["album_order"])

    assert len(ordered_albums) == 27, f"Expected 27 official albums, got {len(ordered_albums)}"
    assert len(cat_albums["fish"]) == 11, f"Expected 11 fish albums, got {len(cat_albums['fish'])}"
    assert len(cat_albums["insect"]) == 9, f"Expected 9 insect albums, got {len(cat_albums['insect'])}"
    assert len(cat_albums["shore"]) == 7, f"Expected 7 shore albums, got {len(cat_albums['shore'])}"

    p3_names = [c["name_pt"] for c in ordered_albums[PRINT_3_ALBUM]]
    assert p3_names == PRINT_3_FISH, f"Exact slot order mismatch in '{PRINT_3_ALBUM}': {p3_names}"

    p1_names = [c["name_pt"] for c in ordered_albums[PRINT_1_ALBUM]]
    assert len(p1_names) == 12, f"Expected 12 in '{PRINT_1_ALBUM}', got {len(p1_names)}"
    assert p1_names[:5] == PRINT_1_FISH, f"First 5 slot order mismatch in '{PRINT_1_ALBUM}': {p1_names[:5]}"

    assert len(ordered_albums["Peixes das Quatro Estações"]) == 20
    assert len(ordered_albums["Canção da Floresta Nevada"]) == 12
    assert len(ordered_albums["Maré Torrencial: Banho de Neve"]) == 12

    islet_count = sum(1 for c in data if c.get("is_islet") is True)
    main_count = sum(1 for c in data if c.get("is_islet") is False)
    assert islet_count == 128 and main_count == 189, (
        f"Expected islet=128/main=189, got islet={islet_count}/main={main_count}"
    )

    return (
        f"317 entries (fish=139, insect=96, shore=82; main={main_count}, islet={islet_count}), "
        f"27 exact albums (11/9/7), 0 dups, 18/18 fields + game_id + album_order + is_islet OK"
    )


def test_storage_reset_and_defaults() -> str:
    assert storage.RESET_HOUR == 8, f"Expected RESET_HOUR=8, got {storage.RESET_HOUR}"

    # Boundary check: 07:59 keeps previous day key; 08:00 advances & resets
    t_before = datetime(2026, 12, 30, 7, 59, 59)
    t_exact = datetime(2026, 12, 30, 8, 0, 0)
    assert storage.compute_reset_key(t_before) == "2026-12-29", (
        f"07:59 key wrong: {storage.compute_reset_key(t_before)}"
    )
    assert storage.compute_reset_key(t_exact) == "2026-12-30", (
        f"08:00 key wrong: {storage.compute_reset_key(t_exact)}"
    )

    state_0759 = {
        "last_reset_key": "2026-12-29",
        "dailies": {"stardash": True, "shore_sweep": True},
        "custom_dailies": [{"id": "c1", "title": "Missão Teste", "done": True}],
        "gifted_neighbors": ["yunguo", "isaki"],
    }
    st_after_0759, was_reset_1 = storage.check_and_apply_daily_reset(json.loads(json.dumps(state_0759)), t_before)
    assert was_reset_1 is False, "07:59 must NOT trigger daily reset"
    assert st_after_0759["last_reset_key"] == "2026-12-29"
    assert st_after_0759["dailies"]["stardash"] is True
    assert st_after_0759["custom_dailies"][0]["done"] is True
    assert st_after_0759["gifted_neighbors"] == ["yunguo", "isaki"]

    st_after_0800, was_reset_2 = storage.check_and_apply_daily_reset(json.loads(json.dumps(state_0759)), t_exact)
    assert was_reset_2 is True, "08:00 MUST trigger daily reset"
    assert st_after_0800["last_reset_key"] == "2026-12-30"
    assert all(v is False for v in st_after_0800["dailies"].values()), f"Dailies not reset: {st_after_0800['dailies']}"
    assert all(item["done"] is False for item in st_after_0800["custom_dailies"])
    assert st_after_0800["gifted_neighbors"] == []

    # Global reset anchored at 11:00 UTC (= 08:00 BRT UTC-3, 06:00 EST UTC-5)
    assert storage.RESET_UTC_HOUR == 11
    tz_brt = timezone(timedelta(hours=-3))
    tz_est = timezone(timedelta(hours=-5))
    t_est_before = datetime(2026, 12, 30, 5, 59, 0, tzinfo=tz_est)
    t_est_exact = datetime(2026, 12, 30, 6, 0, 0, tzinfo=tz_est)
    assert storage.compute_reset_key(t_est_before) == "2026-12-29"
    assert storage.compute_reset_key(t_est_exact) == "2026-12-30"
    assert storage.compute_reset_key(datetime(2026, 12, 30, 7, 59, 0, tzinfo=tz_brt)) == "2026-12-29"
    assert storage.compute_reset_key(datetime(2026, 12, 30, 8, 0, 0, tzinfo=tz_brt)) == "2026-12-30"
    assert storage.detect_system_language() in ("pt-BR", "en")

    # Default state fields
    defaults = storage.default_state(t_exact)
    assert defaults.get("auto_hide_on_alt_tab") is True
    assert defaults.get("show_dough_goal") is False
    assert defaults.get("auto_neighbor_watch") is True
    assert defaults.get("pinned_ids") == []
    assert defaults.get("sound_enabled") is True
    assert defaults.get("theme") == "light"
    assert defaults.get("language") == "auto"
    assert defaults.get("onboarding_done") is False
    assert defaults.get("seasonal_fx") is True
    assert "glenn_hot_pick" not in defaults
    assert "glenn_hot_pick" not in defaults.get("dailies", {})
    assert "glenn_hot_pick" not in storage.DAILY_TASK_IDS
    # Silent migration for pre-v1.0 users with progress
    migrated = storage._merge_and_sanitize({"caught_ids": ["fish_goldfish"]})
    assert migrated["onboarding_done"] is True

    # Isolated temp-dir persistence + cache invalidation test (never touches real user_state.json)
    orig_data_dir = storage.DATA_DIR
    orig_state_path = storage.STATE_PATH
    with tempfile.TemporaryDirectory(prefix="pph_storage_test_") as td:
        tmp_dir = Path(td)
        tmp_a = tmp_dir / "user_state.json"
        tmp_b = tmp_dir / "user_state_b.json"
        storage.DATA_DIR = tmp_dir
        storage.STATE_PATH = tmp_a
        try:
            loaded = storage.load_state()
            assert storage.STATE_PATH.is_file()
            assert loaded["auto_hide_on_alt_tab"] is True
            updated = storage.update_state({"auto_hide_on_alt_tab": False, "dough_current": 1234})
            assert updated["auto_hide_on_alt_tab"] is False
            assert updated["dough_current"] == 1234
            reloaded = storage.load_state()
            assert reloaded["auto_hide_on_alt_tab"] is False
            assert reloaded["dough_current"] == 1234

            # External edit detection (bump size + mtime_ns)
            ext_data = json.loads(tmp_a.read_text(encoding="utf-8"))
            ext_data["dough_current"] = 987654
            tmp_a.write_text(json.dumps(ext_data, indent=2), encoding="utf-8")
            st_a = tmp_a.stat()
            os.utime(tmp_a, ns=(st_a.st_atime_ns, st_a.st_mtime_ns + 1_000_000))
            after_ext = storage.load_state()
            assert after_ext["dough_current"] == 987654, (
                f"load_state cache failed to detect external edit: {after_ext['dough_current']}"
            )

            # Isolated STATE_PATH swap detection
            storage.STATE_PATH = tmp_b
            swapped = storage.load_state()
            assert swapped["dough_current"] == 0, (
                f"load_state cache leaked across STATE_PATH swap: {swapped['dough_current']}"
            )
            storage.update_state({"dough_current": 555})
            storage.STATE_PATH = tmp_a
            back_to_a = storage.load_state()
            assert back_to_a["dough_current"] == 987654, (
                f"load_state cache leaked back into tmp_a: {back_to_a['dough_current']}"
            )
        finally:
            storage.DATA_DIR = orig_data_dir
            storage.STATE_PATH = orig_state_path

    return "RESET_HOUR=8, 07:59 keeps / 08:00 resets dailies+custom+gifts, defaults OK, isolated temp I/O + cache invalidation OK"


def test_real_user_state_integrity() -> str:
    assert USER_STATE_PATH.is_file(), "data/user_state.json missing"
    state = json.loads(USER_STATE_PATH.read_text(encoding="utf-8"))
    assert isinstance(state, dict), "user_state.json must be a JSON object"
    creatures = json.loads(CREATURES_PATH.read_text(encoding="utf-8"))
    valid_ids = {c["id"] for c in creatures}
    caught = state.get("caught_ids", [])
    assert isinstance(caught, list), "caught_ids must be a list"
    dangling = [cid for cid in caught if cid not in valid_ids]
    assert not dangling, f"Dangling caught_ids in user_state.json: {dangling}"
    return f"valid JSON, {len(caught)}/{len(caught)} caught_ids valid (0 dangling IDs)"


def test_app_constants_and_focus_matrix() -> str:
    assert "cv2" not in sys.modules and "numpy" not in sys.modules, (
        "cv2/numpy leaked into sys.modules before any legacy call"
    )
    assert hub_app.APP_VERSION == "1.0.0", f"Expected APP_VERSION=1.0.0, got {hub_app.APP_VERSION}"
    assert hub_app.PILL_SIZE == (212, 42), f"Expected PILL_SIZE=(212, 42), got {hub_app.PILL_SIZE}"
    app_src = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "easy_drag=False" in app_src, "easy_drag=False not found in app.py"
    assert "SetCurrentProcessExplicitAppUserModelID" in app_src, (
        "SetCurrentProcessExplicitAppUserModelID not found in app.py"
    )

    # Strict game_watcher.pyw ALLOWED_GAME_EXES assertions
    watcher_path = ROOT / "game_watcher.pyw"
    loader = importlib.machinery.SourceFileLoader("game_watcher_mod", str(watcher_path))
    spec = importlib.util.spec_from_loader("game_watcher_mod", loader)
    assert spec is not None and spec.loader is not None
    gw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gw)
    assert hasattr(gw, "ALLOWED_GAME_EXES")
    assert gw.is_allowed_game_executable("FortniteClient-Win64-Shipping.exe") is False
    assert gw.is_allowed_game_executable("EpicGamesLauncher.exe") is False
    assert gw.is_allowed_game_executable("chrome.exe") is False
    assert gw.is_allowed_game_executable("PetitPlanet.exe") is True

    # Fullscreen non-game foreground hides overlay even when manual_open=True
    ctrl_fs = hub_app.HubController(headless=True)
    ctrl_fs.manual_open = True
    ctrl_fs.auto_hidden = False
    assert ctrl_fs.evaluate_focus_visibility("other", False, True, other_fullscreen=True) == "hide", (
        "other_fullscreen=True must hide even when manual_open=True"
    )

    # Full 48-case Cartesian matrix for evaluate_focus_visibility
    checked = 0
    for fg_kind in ("game", "self", "other"):
        for game_running in (False, True):
            for auto_hide_enabled in (False, True):
                for manual_open in (False, True):
                    for auto_hidden in (False, True):
                        ctrl = hub_app.HubController(headless=True)
                        ctrl.manual_open = manual_open
                        ctrl.auto_hidden = auto_hidden
                        decision = ctrl.evaluate_focus_visibility(fg_kind, game_running, auto_hide_enabled)
                        checked += 1

                        if not auto_hide_enabled:
                            expected = "show" if auto_hidden else None
                            assert decision == expected, (
                                f"auto_hide=False failed: {(fg_kind, game_running, manual_open, auto_hidden)} -> {decision}"
                            )
                            assert ctrl.manual_open == manual_open
                        elif fg_kind == "game":
                            expected = "show" if auto_hidden else None
                            assert decision == expected, (
                                f"fg=game failed: {(game_running, manual_open, auto_hidden)} -> {decision}"
                            )
                            assert ctrl.manual_open is False, "Returning to game must reset manual_open=False"
                        elif fg_kind == "self":
                            assert decision is None, (
                                f"fg=self failed: {(game_running, manual_open, auto_hidden)} -> {decision}"
                            )
                            assert ctrl.manual_open == manual_open
                        elif fg_kind == "other":
                            if game_running and not manual_open and not auto_hidden:
                                assert decision == "hide", (
                                    f"Alt+Tab out must hide: {(game_running, manual_open, auto_hidden)} -> {decision}"
                                )
                            else:
                                assert decision is None, (
                                    f"fg=other unexpected action: {(game_running, manual_open, auto_hidden)} -> {decision}"
                                )
                            assert ctrl.manual_open == manual_open

    # Verify auto-neighbor dismiss state machine & non-friendship NPC exclusion
    assert {"mobai", "elsasani", "trixie", "glenn"}.issubset(hub_app.NON_GIFTABLE_NPC_IDS)
    aid, miss, act = hub_app.evaluate_auto_neighbor_transition(None, "yunguo", 0)
    assert (aid, miss, act) == ("yunguo", 0, "show")
    aid, miss, act = hub_app.evaluate_auto_neighbor_transition(aid, "yunguo", miss)
    assert (aid, miss, act) == ("yunguo", 0, None)
    aid, miss, act = hub_app.evaluate_auto_neighbor_transition(aid, None, miss)
    assert (aid, miss, act) == ("yunguo", 1, None)
    aid, miss, act = hub_app.evaluate_auto_neighbor_transition(aid, None, miss)
    assert (aid, miss, act) == (None, 0, "clear")
    aid, miss, act = hub_app.evaluate_auto_neighbor_transition(None, "mobai", 0)
    assert (aid, miss, act) == (None, 0, None)
    assert hub_app.evaluate_auto_neighbor_transition(None, "yunguo", 0, gifted_ids={"yunguo"}) == (None, 0, None)
    assert hub_app.evaluate_auto_neighbor_transition("yunguo", "yunguo", 0, gifted_ids={"yunguo"}) == (None, 0, "clear")

    return f"APP_VERSION=1.0.0, lazy cv2/numpy OK, easy_drag=False, AppUserModelID OK, PILL_SIZE=(212,42), strict exe+fs+auto-dismiss+skip-gifted OK, {checked}/48 focus cases OK"


def test_headless_server_and_rss() -> str:
    port = _find_free_port(8817)
    assert port != 8765
    with tempfile.TemporaryDirectory(prefix="pph_server_test_") as td:
        tmp_dir = Path(td)
        tmp_state = tmp_dir / "user_state.json"
        shutil.copy2(USER_STATE_PATH, tmp_state)

        # Launch app.py --headless-test with storage.STATE_PATH redirected to temp copy
        bootstrap_code = (
            "import pathlib, sys; "
            f"sys.path.insert(0, {str(ROOT)!r}); "
            "import storage, app; "
            f"storage.STATE_PATH = pathlib.Path({str(tmp_state)!r}); "
            f"raise SystemExit(app.main(['--headless-test', '--port', '{port}']))"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", bootstrap_code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            cwd=str(ROOT),
        )
        try:
            # Wait for ready JSON line
            ready = False
            deadline = time.monotonic() + 10.0
            base = f"http://127.0.0.1:{port}"
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    err = proc.stderr.read() if proc.stderr else ""
                    raise RuntimeError(f"Headless server exited early ({proc.returncode}): {err}")
                try:
                    code, _hdrs, _body = _http_get(f"{base}/api/ping", timeout=1.0)
                    if code == 200:
                        ready = True
                        break
                except Exception:
                    time.sleep(0.1)
            assert ready, f"Headless server did not become ready on port {port}"

            # 1. GET /api/ping
            code, _hdrs, raw = _http_get(f"{base}/api/ping")
            assert code == 200, f"/api/ping status={code}"
            ping = json.loads(raw.decode("utf-8"))
            assert ping["ok"] is True
            assert ping["version"] == "1.0.0", f"Bad version: {ping}"
            for key in ("auto_hide_on_alt_tab", "manual_open", "auto_hidden"):
                assert key in ping, f"/api/ping missing {key}"

            # 2. GET /api/bootstrap
            code, _hdrs, raw = _http_get(f"{base}/api/bootstrap")
            assert code == 200, f"/api/bootstrap status={code}"
            boot = json.loads(raw.decode("utf-8"))
            assert len(boot.get("creatures", [])) == 317, f"Expected 317 creatures, got {len(boot.get('creatures', []))}"

            # 3. POST /api/wake {"manual": true}
            code, raw = _http_post_json(f"{base}/api/wake", {"manual": True})
            assert code == 200, f"/api/wake status={code}"
            wake = json.loads(raw.decode("utf-8"))
            assert wake.get("ok") is True
            assert wake.get("manual_open") is True
            assert wake.get("auto_hidden") is False
            code, _hdrs, raw = _http_get(f"{base}/api/ping")
            ping_after = json.loads(raw.decode("utf-8"))
            assert ping_after["manual_open"] is True and ping_after["auto_hidden"] is False

            # 4. Removed OCR endpoints return 410
            for ep in ("/api/scan-screen", "/api/scan-upload"):
                code, raw = _http_post_json(f"{base}{ep}", {})
                assert code == 410, f"Expected 410 for {ep}, got {code}: {raw!r}"

            # 5. GET /api/img?kind=neighbor&name=Yunguo
            code, hdrs, img_bytes = _http_get(f"{base}/api/img?kind=neighbor&name=Yunguo", timeout=10.0)
            assert code == 200, f"/api/img status={code}"
            ctype = hdrs.get("content-type", "")
            assert ctype.startswith("image/png"), f"Expected image/png, got {ctype!r}"
            assert img_bytes.startswith(b"\x89PNG\r\n\x1a\n"), "Response body is not valid PNG bytes"

            # 6. Static assets
            for static_path in ("/", "/styles.css", "/app.js", "/icon.png", "/app.ico"):
                code, _hdrs, body = _http_get(f"{base}{static_path}")
                assert code == 200 and len(body) > 0, f"Static {static_path} failed: code={code}, len={len(body)}"

            # 7. RSS memory check (< 100 MB)
            rss_mb = _get_process_rss_mb(proc.pid)
            assert 0 < rss_mb < 100.0, f"Headless RSS out of bounds: {rss_mb:.2f} MB (limit < 100 MB)"

            # Clean shutdown via /api/window-action close
            code, raw = _http_post_json(f"{base}/api/window-action", {"action": "close"})
            assert code == 200, f"Clean close failed: {code} {raw!r}"
            proc.wait(timeout=8.0)
            assert proc.returncode == 0, f"Non-zero exit code after close: {proc.returncode}"

            return (
                f"port={port}, /api/ping+bootstrap(317)+wake+410x2+Yunguo PNG({len(img_bytes)}B)+"
                f"5 statics OK, RSS={rss_mb:.2f} MB (<100 MB), clean exit=0"
            )
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=3.0)


def test_frontend_and_port_hygiene() -> str:
    # 1. Zero U+2610 in web/* and data/*.json
    box_hits: list[str] = []
    for p in list(WEB_DIR.iterdir()) + list(DATA_DIR.glob("*.json")):
        if p.is_file() and p.suffix.lower() in (".html", ".css", ".js", ".json", ".svg", ".txt"):
            txt = p.read_text(encoding="utf-8")
            if "\u2610" in txt:
                box_hits.append(p.name)
    assert not box_hits, f"U+2610 found in: {box_hits}"

    # 2. Zero references to scan-screen, scan-upload, Escanear Tela in web/*
    banned = ("scan-screen", "scan-upload", "Escanear Tela")
    banned_hits: list[str] = []
    for p in WEB_DIR.iterdir():
        if p.is_file() and p.suffix.lower() in (".html", ".css", ".js", ".svg"):
            txt = p.read_text(encoding="utf-8")
            for term in banned:
                if term in txt:
                    banned_hits.append(f"{p.name}: {term}")
    assert not banned_hits, f"Removed OCR references found in web/*: {banned_hits}"

    # 3. Reset 08:00 label + v1.0.0 i18n/tour/seasonal elements present
    index_html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")
    i18n_js = (WEB_DIR / "i18n.js").read_text(encoding="utf-8")
    assert "Reset 08:00" in index_html, "'Reset 08:00' missing in web/index.html"
    assert "localResetTimeStr" in app_js and "resetUtcHour" in app_js, "Dynamic 11:00 UTC reset missing in web/app.js"
    assert "/i18n.js" in index_html, "'/i18n.js' script tag missing in web/index.html"
    for alb in EXPECTED_ALBUMS:
        assert alb in i18n_js, f"Album missing EN translation in web/i18n.js: {alb}"
    cr_list = json.loads(CREATURES_PATH.read_text(encoding="utf-8"))
    for hab in {c.get("habitat", "") for c in cr_list if c.get("habitat")}:
        assert hab in i18n_js, f"Habitat missing EN translation in web/i18n.js: {hab}"

    # 4. Zero transition: all in web/styles.css + v1.0.0 UI hooks
    styles_css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    assert not re.search(r"transition\s*:\s*all\b", styles_css, re.IGNORECASE), (
        "'transition: all' found in web/styles.css"
    )
    for token in ("fx-canvas", "opt-dark-theme", "opt-sound", "opt-language", "opt-seasonal-fx", "btn-replay-tour", "tour-modal", "season-ambient", "pill-extra", "guide-modal-title", "btn-theme-quick"):
        assert token in index_html, f"v1.0.0 element '{token}' missing in web/index.html"
    for token in (
        "theme-dark", "color-scheme: dark", "hunt-strip", "urgency-chip", "detail-pin-btn", "btn-repeat",
        ".biome-ocean .detail-ambient::before", "::-webkit-scrollbar", "is-recipe-link",
        "omni-cat-stats", "sort-pill", "pill-extra", "starTwinkle", "period-mood-strip",
        "season-ambient", "tour-card", "celebrate-banner",
    ):
        assert token in styles_css, f"v1.0.0 style '{token}' missing in web/styles.css"
    assert ".biome-ocean .ambient-layer::before" not in styles_css, (
        "Broken selector .biome-ocean .ambient-layer::before still present"
    )
    for token in (
        "btn-agora-missing", "data-timer-repeat", "openRecipesModal", "btn-agora-window",
        "btn-agora-sort", "det-prev", "is-recipe-link", "SVG_HEART",
        "neighbor_cleared", "btn-toggle-service-npcs", "syncSeasonalAmbient",
        "openTour", "applyStaticI18n", "festive",
    ):
        assert token in app_js, f"v1.0.0 feature '{token}' missing in web/app.js"
    nbs = json.loads((DATA_DIR / "neighbors.json").read_text(encoding="utf-8"))
    for nb in nbs:
        assert nb.get("role_en"), f"{nb['id']} missing role_en"
        assert nb.get("liked_tags_en"), f"{nb['id']} missing liked_tags_en"
        assert "disliked_en" in nb, f"{nb['id']} missing disliked_en"
        assert nb.get("tip_en"), f"{nb['id']} missing tip_en"
    nb_map = {n["id"]: n for n in nbs}
    core_nbs = ("yunguo", "isaki", "msafiri", "dorjelang", "manna", "harpeno", "tika", "heyu", "medowlyn", "rebella")
    for nid in core_nbs:
        nb = nb_map[nid]
        assert nb.get("loved_gifts"), f"{nid} missing loved_gifts"
        assert "liked_gifts" in nb, f"{nid} missing liked_gifts"
        assert nb.get("gift_icons"), f"{nid} missing gift_icons"
        for k, u in nb["gift_icons"].items():
            assert str(u).startswith("https://meowdb.com/"), f"{nid} bad gift_icon URL for {k}: {u}"
    for nid in (*core_nbs, "frostia"):
        nb = nb_map[nid]
        assert nb.get("liked_tags"), f"{nid} missing liked_tags"
        assert nb.get("disliked") and str(nb["disliked"]).strip() != "—", f"{nid} missing disliked"

    # 5. node --check web/i18n.js & web/app.js exit 0
    node_exe = shutil.which("node")
    assert node_exe, "node executable not found on PATH"
    for js_file in ("i18n.js", "app.js"):
        chk = subprocess.run([node_exe, "--check", str(WEB_DIR / js_file)], capture_output=True, text=True)
        assert chk.returncode == 0, f"node --check web/{js_file} failed: {chk.stderr}"

    # 6. Zero port 8765 outside FORBIDDEN_PORT in app.py/web/*, and only block-guards elsewhere
    port_hits: list[str] = []
    block_guards: list[str] = []
    for p in list(ROOT.glob("*.py")) + list(ROOT.glob("*.pyw")) + list(WEB_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in (".py", ".pyw", ".html", ".css", ".js"):
            for ln_no, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if "8765" not in line or "FORBIDDEN_PORT" in line:
                    continue
                stripped = line.strip()
                if p.name == "game_watcher.pyw" and stripped in (
                    "if port == 8765:",
                    "candidates = HUB_PORTS if ports is None else [p for p in ports if p != 8765]",
                ):
                    block_guards.append(f"{p.name}:{ln_no}")
                else:
                    port_hits.append(f"{p.name}:{ln_no}: {stripped}")
    assert not port_hits, f"Forbidden port 8765 found outside FORBIDDEN_PORT: {port_hits}"

    note = f" (exclusion guards: {block_guards})" if block_guards else ""
    return (
        "0 U+2610, 0 removed OCR refs, Reset 08:00 in html+js, "
        f"0 transition:all, node --check exit=0, 0 port 8765 leaks{note}"
    )


def test_manifest_rebuild_and_hashes() -> str:
    res = subprocess.run(
        [
            sys.executable,
            str(ROOT / "updater.py"),
            "--build-manifest",
            "--app-version",
            "1.0.0",
            "--data-version",
            "2026.12.31.1",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(ROOT),
    )
    assert res.returncode == 0, f"updater.py failed ({res.returncode}): {res.stderr}"
    assert MANIFEST_PATH.is_file(), "manifest.json not created"
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    assert manifest.get("app_version") == "1.0.0"
    assert manifest.get("data_version") == "2026.12.31.1"
    files = manifest.get("files", {})
    assert len(files) == len(updater.TRACKED_FILES), (
        f"Expected {len(updater.TRACKED_FILES)} tracked files, got {len(files)}"
    )
    for rel in updater.TRACKED_FILES:
        assert rel in files, f"Tracked file missing from manifest: {rel}"
        fp = ROOT / rel
        assert fp.is_file(), f"Tracked file missing on disk: {rel}"
        actual_sha = updater.sha256_file(fp)
        actual_size = fp.stat().st_size
        assert files[rel]["sha256"] == actual_sha, f"SHA mismatch for {rel}"
        assert files[rel]["size"] == actual_size, f"Size mismatch for {rel}"
    for prot in updater.PROTECTED_PATHS:
        assert prot not in files, f"Protected path leaked into manifest: {prot}"
    return f"{len(files)}/{len(updater.TRACKED_FILES)} files hashed OK (app=1.0.0, data=2026.12.31.1)"


def main() -> int:
    user_state_sha_before = _sha256_bytes(USER_STATE_PATH)
    tests = [
        ("1. data/creatures.json schema & albums", test_creatures_schema_and_albums),
        ("2. storage.py 08:00 reset & defaults", test_storage_reset_and_defaults),
        ("3. user_state.json integrity (read-only)", test_real_user_state_integrity),
        ("4. app.py v6.0 constants & 48-case focus matrix", test_app_constants_and_focus_matrix),
        ("5. Headless server (:8817), endpoints & RSS", test_headless_server_and_rss),
        ("6. Frontend & port 8765 hygiene", test_frontend_and_port_hygiene),
        ("7. manifest.json rebuild & SHA-256 verification", test_manifest_rebuild_and_hashes),
    ]

    failed = 0
    t_all = time.monotonic()
    print("=== Petit Planet Hub v6.0 QA Verification ===\n")
    for label, fn in tests:
        t0 = time.monotonic()
        try:
            detail = fn()
            dt = time.monotonic() - t0
            print(f"[PASS] {label} ({dt:.2f}s) -> {detail}")
        except Exception as exc:
            failed += 1
            dt = time.monotonic() - t0
            print(f"[FAIL] {label} ({dt:.2f}s) -> {exc}")

    user_state_sha_after = _sha256_bytes(USER_STATE_PATH)
    if user_state_sha_before != user_state_sha_after:
        failed += 1
        print(f"[FAIL] Guardrail: real user_state.json SHA changed!")
    else:
        print(f"\n[PASS] Guardrail: real user_state.json untouched (sha256={user_state_sha_after[:16]}...)")

    total_dt = time.monotonic() - t_all
    print(f"\nSUMMARY: {len(tests) - (failed if user_state_sha_before == user_state_sha_after else failed - 1)}/{len(tests)} checks passed in {total_dt:.2f}s.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
