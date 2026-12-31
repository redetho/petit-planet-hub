from __future__ import annotations

import hashlib
import html
import io
import json
import re
import subprocess
import threading
import time
import unicodedata
import urllib.parse
from pathlib import Path
from typing import Any

from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = DATA_DIR / "img_cache"
MEOWDB_INDEX_PATH = DATA_DIR / "meowdb_image_index.json"
FANDOM_INDEX_PATH = DATA_DIR / "wiki_image_index.json"

INDEX_TTL_SECONDS = 24 * 60 * 60
MAX_ITEM_CACHE_DIM = 160
MAX_NEIGHBOR_CACHE_DIM = 192
MAX_CACHE_DIM = MAX_ITEM_CACHE_DIM
MAX_DOWNLOAD_BYTES = 8 * 1024 * 1024

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

MEOWDB_PAGES = [
    ("fish", "https://meowdb.com/db/petit-planet/fish"),
    ("insect", "https://meowdb.com/db/petit-planet/land-creatures"),
    ("shore", "https://meowdb.com/db/petit-planet/shore-dwellers"),
    ("neighbor", "https://meowdb.com/db/petit-planet/neighbors"),
    ("crop", "https://meowdb.com/db/petit-planet/crops"),
    ("flower", "https://meowdb.com/db/petit-planet/flowers"),
]

FANDOM_APIS = [
    "https://petit-planet.fandom.com/api.php",
    "https://petitplanet.fandom.com/api.php",
]

ALLOWED_IMAGE_HOSTS = (
    "meowdb.com",
    "static.wikia.nocookie.net",
    "vignette.wikia.nocookie.net",
)

_LOCK = threading.RLock()
_MEOW_MEM: dict[str, str] | None = None
_FANDOM_MEM: dict[str, dict[str, Any]] | None = None
_WARMING = False

_KIND_PALETTE: dict[str, tuple[str, str]] = {
    "neighbor": ("#F2E6CE", "#4A3525"),
    "creature": ("#E5EFE6", "#2E5E3E"),
    "fish": ("#E2EDF5", "#2B5675"),
    "insect": ("#EFE9DA", "#5D4B24"),
    "shore": ("#F5E7DF", "#7A422B"),
    "crop": ("#EAF1E1", "#3D6229"),
    "flower": ("#F6E6EC", "#7D3752"),
    "gift": ("#F2ECE2", "#52463A"),
    "recipe": ("#F4EAE0", "#6B4326"),
}


def _normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9\s]", " ", ascii_only.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def _slugify(text: str) -> str:
    return _normalize(text).replace(" ", "-")


def _is_allowed_image_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return False
    if parsed.scheme.lower() != "https":
        return False
    host = (parsed.hostname or "").lower().rstrip(".")
    return any(host == h or host.endswith("." + h) for h in ALLOWED_IMAGE_HOSTS)


def _curl_fetch(url: str, referer: str, timeout: int = 12) -> bytes | None:
    try:
        proc = subprocess.run(
            [
                "curl.exe",
                "-sfL",
                "--max-time",
                str(timeout),
                "--max-filesize",
                str(MAX_DOWNLOAD_BYTES),
                "-H",
                f"Referer: {referer}",
                "-A",
                USER_AGENT,
                url,
            ],
            capture_output=True,
            timeout=timeout + 3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if proc.returncode == 0 and proc.stdout and len(proc.stdout) <= MAX_DOWNLOAD_BYTES:
            return proc.stdout
    except Exception:
        pass
    return None


def refresh_meowdb_index(force: bool = False) -> dict[str, str]:
    """Crawl MeowDB Petit Planet pages to index all official .webp image paths."""
    global _MEOW_MEM
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        if not force and MEOWDB_INDEX_PATH.exists():
            try:
                raw = json.loads(MEOWDB_INDEX_PATH.read_text(encoding="utf-8"))
                if (time.time() - float(raw.get("fetched_at", 0))) < INDEX_TTL_SECONDS and raw.get("items"):
                    _MEOW_MEM = raw["items"]
                    return _MEOW_MEM
            except Exception:
                pass

    items: dict[str, str] = {}
    img_re = re.compile(r'/db/petit-planet/(?:aquatic/(?:fish|bugs|shore)|neighbors|item-icons|dishes)/[a-z0-9._-]+\.(?:webp|png)')
    for page_kind, page_url in MEOWDB_PAGES:
        raw = _curl_fetch(page_url, "https://meowdb.com/db/petit-planet/", timeout=14)
        if not raw:
            continue
        html_text = raw.decode("utf-8", errors="ignore")
        for rel in set(img_re.findall(html_text)):
            full_url = f"https://meowdb.com{rel}"
            slug = Path(rel).stem.lower()
            norm_slug = _normalize(slug.replace("-", " "))
            if not norm_slug:
                continue
            if "/aquatic/fish/" in rel:
                items[f"fish:{norm_slug}"] = full_url
                items.setdefault(f"creature:{norm_slug}", full_url)
            elif "/aquatic/bugs/" in rel:
                items[f"insect:{norm_slug}"] = full_url
                items.setdefault(f"creature:{norm_slug}", full_url)
            elif "/aquatic/shore/" in rel:
                items[f"shore:{norm_slug}"] = full_url
                items.setdefault(f"creature:{norm_slug}", full_url)
            elif "/neighbors/" in rel:
                items[f"neighbor:{norm_slug}"] = full_url
            elif "/dishes/" in rel:
                items[f"recipe:{norm_slug}"] = full_url
                items.setdefault(f"gift:{norm_slug}", full_url)
            elif "/item-icons/" in rel:
                if "seeds" not in norm_slug:
                    items.setdefault(f"crop:{norm_slug}", full_url)
                    items.setdefault(f"flower:{norm_slug}", full_url)
                    items.setdefault(f"gift:{norm_slug}", full_url)
                else:
                    items.setdefault(f"seed:{norm_slug}", full_url)

    if items:
        payload = {"fetched_at": time.time(), "count": len(items), "items": items}
        tmp = MEOWDB_INDEX_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        tmp.replace(MEOWDB_INDEX_PATH)
        with _LOCK:
            _MEOW_MEM = items
        return items

    with _LOCK:
        if _MEOW_MEM is not None:
            return _MEOW_MEM
        if MEOWDB_INDEX_PATH.exists():
            try:
                _MEOW_MEM = json.loads(MEOWDB_INDEX_PATH.read_text(encoding="utf-8")).get("items", {})
                return _MEOW_MEM or {}
            except Exception:
                pass
    return {}


def _get_meowdb_index() -> dict[str, str]:
    global _MEOW_MEM
    with _LOCK:
        if _MEOW_MEM is not None:
            return _MEOW_MEM
        if MEOWDB_INDEX_PATH.exists():
            try:
                items = json.loads(MEOWDB_INDEX_PATH.read_text(encoding="utf-8")).get("items", {})
                if isinstance(items, dict) and items:
                    _MEOW_MEM = items
                    return _MEOW_MEM
            except Exception:
                pass
    return refresh_meowdb_index(force=False)


def _get_fandom_index() -> dict[str, dict[str, Any]]:
    global _FANDOM_MEM
    with _LOCK:
        if _FANDOM_MEM is not None:
            return _FANDOM_MEM
        if FANDOM_INDEX_PATH.exists():
            try:
                items = json.loads(FANDOM_INDEX_PATH.read_text(encoding="utf-8")).get("items", {})
                if isinstance(items, dict) and items:
                    _FANDOM_MEM = items
                    return _FANDOM_MEM
            except Exception:
                pass
    return {}


def refresh_wiki_index(force: bool = False) -> dict[str, str]:
    """Backwards-compatible entry point returning the primary MeowDB index."""
    return refresh_meowdb_index(force=force)


def warm_index_async() -> None:
    """No-op: image indexes load lazily only when an asset misses data/img_cache."""
    return None


def _candidate_meowdb_urls(kind: str, names: list[str], index: dict[str, str]) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()

    def _push(u: str | None) -> None:
        if u and u not in seen and _is_allowed_image_url(u):
            seen.add(u)
            urls.append(u)

    kind_order = [kind]
    if kind == "creature":
        kind_order = ["fish", "insect", "shore", "creature"]
    elif kind == "gift":
        kind_order = ["gift", "crop", "flower", "recipe", "insect", "fish", "shore"]
    elif kind in ("crop", "flower"):
        kind_order = [kind, "gift"]
    elif kind == "recipe":
        kind_order = ["recipe", "gift"]

    # 1. Exact index matches (also try apostrophe-stripped variant, e.g. "Granny's" -> "grannys")
    for raw in names:
        variants = [_normalize(raw)]
        no_apos = _normalize(str(raw or "").replace("'", "").replace("’", ""))
        if no_apos and no_apos not in variants:
            variants.append(no_apos)
        for n in variants:
            if not n:
                continue
            for k in kind_order:
                _push(index.get(f"{k}:{n}"))

    # 2. Fuzzy/token index matches (e.g. "Rose" -> "pink-rose", "Kabuto Beetle" -> "kabuto-beetle")
    for raw in names:
        n = _normalize(raw)
        toks = [t for t in n.split() if len(t) >= 3]
        if not toks:
            continue
        best_url = None
        best_score = 0
        for key, u in index.items():
            if ":" not in key:
                continue
            k_kind, k_name = key.split(":", 1)
            if k_kind not in kind_order:
                continue
            k_toks = k_name.split()
            if all(t in k_toks for t in toks):
                score = 100 - abs(len(k_toks) - len(toks)) * 14
                if score > best_score:
                    best_score = score
                    best_url = u
        if best_url and best_score >= 58:
            _push(best_url)

    # 3. Direct slug guesses (works even for brand-new items not yet crawled!)
    for raw in names:
        slug = _slugify(raw)
        if len(slug) < 3:
            continue
        if kind == "neighbor":
            _push(f"https://meowdb.com/db/petit-planet/neighbors/{slug}.webp")
        elif kind == "fish":
            _push(f"https://meowdb.com/db/petit-planet/aquatic/fish/{slug}.webp")
        elif kind == "insect":
            _push(f"https://meowdb.com/db/petit-planet/aquatic/bugs/{slug}.webp")
        elif kind == "shore":
            _push(f"https://meowdb.com/db/petit-planet/aquatic/shore/{slug}.webp")
        elif kind == "recipe":
            _push(f"https://meowdb.com/db/petit-planet/dishes/{slug}.webp")
        elif kind == "gift":
            _push(f"https://meowdb.com/db/petit-planet/item-icons/{slug}.webp")
            _push(f"https://meowdb.com/db/petit-planet/dishes/{slug}.webp")
        elif kind in ("crop", "flower"):
            _push(f"https://meowdb.com/db/petit-planet/item-icons/{slug}.webp")
        else:
            _push(f"https://meowdb.com/db/petit-planet/aquatic/fish/{slug}.webp")
            _push(f"https://meowdb.com/db/petit-planet/aquatic/bugs/{slug}.webp")
            _push(f"https://meowdb.com/db/petit-planet/aquatic/shore/{slug}.webp")

    return urls[:8]


def _candidate_fandom_urls(kind: str, names: list[str]) -> list[str]:
    idx = _get_fandom_index()
    if not idx:
        return []
    urls: list[str] = []
    for raw in names:
        n = _normalize(raw)
        if not n:
            continue
        keys = [f"{n} icon", n] if kind == "neighbor" else [n, f"{n} plant"]
        for k in keys:
            entry = idx.get(k)
            if entry and _is_allowed_image_url(entry.get("url", "")):
                urls.append(entry["url"])
    return urls[:4]


def _download_and_resize(url: str, max_dim: int | None = None) -> tuple[bytes, str] | None:
    if not _is_allowed_image_url(url):
        return None
    if max_dim is None:
        max_dim = MAX_NEIGHBOR_CACHE_DIM if "/neighbors/" in url.lower() else MAX_ITEM_CACHE_DIM
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    cache_path = CACHE_DIR / f"url_{digest}.png"
    if cache_path.exists() and cache_path.stat().st_size > 128:
        return (cache_path.read_bytes(), "image/png")

    if "meowdb.com" in url:
        referer = "https://meowdb.com/db/petit-planet/"
        download_url = url
    else:
        referer = "https://petit-planet.fandom.com/"
        download_url = (
            url.rstrip("/") + "/scale-to-width-down/192"
            if "/revision/latest" in url and "scale-to-width-down" not in url
            else url
        )

    raw = _curl_fetch(download_url, referer, timeout=10)
    if not raw and download_url != url:
        raw = _curl_fetch(url, referer, timeout=10)
    if not raw:
        return None

    try:
        with Image.open(io.BytesIO(raw)) as src:
            with src.convert("RGBA") as im:
                if max(im.size) > max_dim:
                    resampling = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
                    im.thumbnail((max_dim, max_dim), resample=resampling)
                with io.BytesIO() as out:
                    im.save(out, format="PNG", optimize=True)
                    png_bytes = out.getvalue()
        tmp = cache_path.with_suffix(".tmp")
        tmp.write_bytes(png_bytes)
        tmp.replace(cache_path)
        return (png_bytes, "image/png")
    except Exception:
        return None


def make_fallback_svg(kind: str, name: str) -> tuple[bytes, str]:
    bg, fg = _KIND_PALETTE.get(kind.lower(), ("#EFECE6", "#4A433B"))
    cleaned = re.sub(r"[^A-Za-zÀ-ÿ0-9\s]", " ", str(name or "?")).strip()
    parts = [p for p in cleaned.split() if p]
    if not parts:
        initials = "?"
    elif len(parts) == 1:
        initials = parts[0][:2].upper()
    else:
        initials = (parts[0][0] + parts[1][0]).upper()
    safe_initials = html.escape(initials)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">'
        f'<rect width="64" height="64" rx="16" fill="{bg}"/>'
        f'<text x="32" y="39" text-anchor="middle" font-family="system-ui,-apple-system,Segoe UI,sans-serif" '
        f'font-size="22" font-weight="700" fill="{fg}" letter-spacing="-0.5">{safe_initials}</text>'
        f"</svg>"
    )
    return (svg.encode("utf-8"), "image/svg+xml; charset=utf-8")


def resolve_image(
    kind: str,
    name: str,
    fallback_names: list[str] | None = None,
    *,
    allow_network: bool = True,
) -> tuple[bytes, str]:
    """Resolve official image: disk cache -> MeowDB -> Fandom Wiki -> clean SVG monogram."""
    kind_norm = str(kind or "creature").strip().lower()
    names = [name] + [str(x) for x in (fallback_names or []) if x]

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    alias_key = hashlib.sha256(f"v4|{kind_norm}|{_normalize(name)}".encode("utf-8")).hexdigest()[:20]
    alias_file = CACHE_DIR / f"v4_{alias_key}.png"
    if alias_file.exists() and alias_file.stat().st_size > 128:
        return (alias_file.read_bytes(), "image/png")

    if allow_network:
        # For neighbor portraits, check Fandom Icon first (cute square headshots!) then MeowDB
        candidate_urls: list[str] = []
        meow_idx = _get_meowdb_index()
        if kind_norm == "neighbor":
            candidate_urls.extend(_candidate_fandom_urls(kind_norm, names))
            candidate_urls.extend(_candidate_meowdb_urls(kind_norm, names, meow_idx))
        else:
            candidate_urls.extend(_candidate_meowdb_urls(kind_norm, names, meow_idx))
            candidate_urls.extend(_candidate_fandom_urls(kind_norm, names))

        target_dim = MAX_NEIGHBOR_CACHE_DIM if kind_norm == "neighbor" else MAX_ITEM_CACHE_DIM
        for u in candidate_urls:
            hit = _download_and_resize(u, max_dim=target_dim)
            if hit:
                img_bytes, mime = hit
                try:
                    tmp = alias_file.with_suffix(".tmp")
                    tmp.write_bytes(img_bytes)
                    tmp.replace(alias_file)
                except OSError:
                    pass
                return (img_bytes, mime)

    return make_fallback_svg(kind_norm, name)


def clear_image_cache() -> int:
    removed = 0
    if CACHE_DIR.exists():
        for f in CACHE_DIR.iterdir():
            if f.is_file():
                try:
                    f.unlink()
                    removed += 1
                except OSError:
                    pass
    return removed


def cache_stats() -> dict[str, Any]:
    count = 0
    total_bytes = 0
    if CACHE_DIR.exists():
        for f in CACHE_DIR.iterdir():
            if f.is_file():
                count += 1
                try:
                    total_bytes += f.stat().st_size
                except OSError:
                    pass
    idx_count = 0
    if _MEOW_MEM is not None:
        idx_count = len(_MEOW_MEM)
    elif MEOWDB_INDEX_PATH.exists():
        try:
            with MEOWDB_INDEX_PATH.open("rb") as fh:
                head = fh.read(256).decode("utf-8", errors="ignore")
                m = re.search(r'"count"\s*:\s*(\d+)', head)
                if not m:
                    fh.seek(0, io.SEEK_END)
                    size = fh.tell()
                    fh.seek(max(0, size - 256))
                    tail = fh.read(256).decode("utf-8", errors="ignore")
                    m = re.search(r'"count"\s*:\s*(\d+)', tail)
                if m:
                    idx_count = int(m.group(1))
        except Exception:
            pass
    return {
        "cached_files": count,
        "cached_mb": round(total_bytes / (1024 * 1024), 2),
        "index_count": idx_count,
    }
