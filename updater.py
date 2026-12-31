from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import shutil
import socket
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = BASE_DIR / "manifest.json"
BACKUP_DIR = BASE_DIR / ".update_backup"

USER_AGENT = "PetitPlanetHub-Updater/1.0"
MAX_FILE_BYTES = 10 * 1024 * 1024

TRACKED_FILES = [
    "data/creatures.json",
    "data/neighbors.json",
    "data/crops_flowers.json",
    "data/recipes.json",
    "web/index.html",
    "web/styles.css",
    "web/i18n.js",
    "web/app.js",
    "web/icon.png",
    "web/app.ico",
    "app.py",
    "scanner.py",
    "storage.py",
    "image_resolver.py",
    "updater.py",
    "game_watcher.pyw",
]

# NEVER overwrite user progress or dynamic caches
PROTECTED_PATHS = {
    "data/user_state.json",
    "data/wiki_image_index.json",
    "data/meowdb_image_index.json",
    "data/.watcher.lock",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_version_tuple(ver: str) -> tuple[int, ...]:
    nums = []
    for part in str(ver or "0").replace("-", ".").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        nums.append(int(digits) if digits else 0)
    return tuple(nums) if nums else (0,)


def _is_newer(remote: str, local: str) -> bool:
    return _parse_version_tuple(remote) > _parse_version_tuple(local)


def validate_manifest_url(url: str, *, allow_localhost_for_test: bool = False) -> tuple[bool, str]:
    raw = str(url or "").strip()
    if not raw:
        return False, "Informe a URL do manifest.json do GitHub."
    try:
        parsed = urllib.parse.urlparse(raw)
    except ValueError:
        return False, "URL inválida."

    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host:
        return False, "Domínio ausente."
    if parsed.username or parsed.password:
        return False, "Credenciais na URL não são permitidas."

    if allow_localhost_for_test and host in ("127.0.0.1", "localhost") and scheme in ("http", "https"):
        return True, raw

    if scheme != "https":
        return False, "Apenas HTTPS é permitido para atualizações remotas."

    if host in ("localhost", "127.0.0.1", "::1"):
        return False, "Endereços locais não são permitidos."

    # Block direct private/loopback IP SSRF (including alternate integer/hex/octal encodings)
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False, "Endereços IP privados não são permitidos."
    except ValueError:
        try:
            packed = socket.inet_aton(host)
            ip = ipaddress.ip_address(packed)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, "Endereços IP privados não são permitidos."
        except OSError:
            pass

    # Verify DNS doesn't resolve to loopback/private/reserved IPs
    try:
        infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        for info in infos:
            resolved_ip = ipaddress.ip_address(info[4][0])
            if resolved_ip.is_private or resolved_ip.is_loopback or resolved_ip.is_link_local or resolved_ip.is_reserved:
                return False, "Endereços IP privados não são permitidos."
    except socket.gaierror:
        # Let fetch fail cleanly when offline/unresolvable
        pass

    return True, raw


def build_manifest(
    base_dir: Path = BASE_DIR,
    app_version: str = "1.0.0",
    data_version: str = "2026.12.31.1",
    notes: str = "Suporte completo PT-BR/EN, tour guiado de 3 passos, reset global 11:00 UTC e efeitos sazonais.",
) -> dict[str, Any]:
    files_map: dict[str, dict[str, Any]] = {}
    for rel in TRACKED_FILES:
        if rel in PROTECTED_PATHS:
            continue
        fp = base_dir / rel
        if fp.is_file():
            files_map[rel] = {
                "sha256": sha256_file(fp),
                "size": fp.stat().st_size,
                "kind": "data" if rel.startswith("data/") else "app",
            }
    manifest = {
        "app_name": "Petit Planet Hub",
        "app_version": app_version,
        "data_version": data_version,
        "updated_at": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "notes": notes,
        "files": files_map,
    }
    out = base_dir / "manifest.json"
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def _fetch_bytes(
    url: str, timeout: float = 10.0, *, allow_localhost_for_test: bool = False
) -> bytes:
    class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            ok_r, detail_r = validate_manifest_url(
                newurl, allow_localhost_for_test=allow_localhost_for_test
            )
            if not ok_r:
                raise urllib.error.URLError(f"Redirect bloqueado: {detail_r}")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with opener.open(req, timeout=timeout) as resp:
        data = resp.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Arquivo remoto excede o limite permitido.")
    return data


def _resolve_file_url(manifest_url: str, rel_path: str, file_meta: dict[str, Any]) -> str:
    explicit = file_meta.get("url")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    base = manifest_url.rsplit("/", 1)[0]
    return f"{base}/{rel_path.lstrip('/')}"


def check_for_updates(
    manifest_url: str,
    current_app_version: str = "1.0.0",
    current_data_version: str = "2026.12.31.1",
    *,
    allow_localhost_for_test: bool = False,
) -> dict[str, Any]:
    ok, detail = validate_manifest_url(manifest_url, allow_localhost_for_test=allow_localhost_for_test)
    if not ok:
        return {"ok": False, "error": detail}
    try:
        raw = _fetch_bytes(detail, timeout=10.0, allow_localhost_for_test=allow_localhost_for_test)
        manifest = json.loads(raw.decode("utf-8"))
        if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
            return {"ok": False, "error": "manifest.json inválido."}
    except Exception as exc:
        return {"ok": False, "error": f"Falha ao buscar manifesto: {exc}"}

    remote_app = str(manifest.get("app_version", "0.0.0"))
    remote_data = str(manifest.get("data_version", "0"))
    has_app = _is_newer(remote_app, current_app_version)
    has_data = _is_newer(remote_data, current_data_version)

    # Also detect changed tracked data hashes even if version matches
    changed_data: list[str] = []
    changed_app: list[str] = []
    for rel, meta in manifest.get("files", {}).items():
        if rel in PROTECTED_PATHS or not isinstance(meta, dict):
            continue
        norm_rel = str(rel).replace("\\", "/").lstrip("/")
        if ".." in norm_rel.split("/"):
            continue
        local_fp = (BASE_DIR / norm_rel).resolve()
        try:
            local_fp.relative_to(BASE_DIR.resolve())
        except ValueError:
            continue
        remote_hash = str(meta.get("sha256", "")).lower()
        if not local_fp.exists() or (remote_hash and sha256_file(local_fp).lower() != remote_hash):
            if meta.get("kind") == "data" or norm_rel.startswith("data/"):
                changed_data.append(norm_rel)
            else:
                changed_app.append(norm_rel)

    return {
        "ok": True,
        "remote_app_version": remote_app,
        "remote_data_version": remote_data,
        "current_app_version": current_app_version,
        "current_data_version": current_data_version,
        "has_data_update": has_data or bool(changed_data),
        "has_app_update": has_app or bool(changed_app),
        "changed_data": changed_data,
        "changed_app": changed_app,
        "notes": str(manifest.get("notes", "")).strip(),
        "updated_at": str(manifest.get("updated_at", "")).strip(),
    }


def apply_remote_update(
    manifest_url: str,
    *,
    include_app: bool = False,
    target_dir: Path = BASE_DIR,
    allow_localhost_for_test: bool = False,
) -> dict[str, Any]:
    ok, detail = validate_manifest_url(manifest_url, allow_localhost_for_test=allow_localhost_for_test)
    if not ok:
        return {"ok": False, "error": detail}
    try:
        manifest = json.loads(
            _fetch_bytes(detail, timeout=10.0, allow_localhost_for_test=allow_localhost_for_test).decode("utf-8")
        )
        files = manifest.get("files", {})
        if not isinstance(files, dict):
            return {"ok": False, "error": "manifest.json sem campo files."}
    except Exception as exc:
        return {"ok": False, "error": f"Falha ao ler manifesto: {exc}"}

    updated: list[str] = []
    skipped: list[str] = []
    backup_root = target_dir / ".update_backup" / datetime.now().strftime("%Y%m%d_%H%M%S")
    root_resolved = target_dir.resolve()

    for rel, meta in files.items():
        norm_rel = str(rel).replace("\\", "/").lstrip("/")
        if norm_rel in PROTECTED_PATHS or ".." in norm_rel.split("/"):
            skipped.append(norm_rel)
            continue
        if not isinstance(meta, dict):
            skipped.append(norm_rel)
            continue
        kind = str(meta.get("kind", "data" if norm_rel.startswith("data/") else "app"))
        if kind == "app" and not include_app:
            continue

        dest = (target_dir / norm_rel).resolve()
        try:
            dest.relative_to(root_resolved)
        except ValueError:
            skipped.append(norm_rel)
            continue

        expected_sha = str(meta.get("sha256", "")).lower().strip()
        if dest.is_file() and expected_sha and sha256_file(dest).lower() == expected_sha:
            continue

        file_url = _resolve_file_url(detail, norm_rel, meta)
        ok_f, file_url_clean = validate_manifest_url(
            file_url, allow_localhost_for_test=allow_localhost_for_test
        )
        if not ok_f:
            return {"ok": False, "error": f"URL inválida para {norm_rel}: {file_url_clean}"}

        try:
            blob = _fetch_bytes(file_url_clean, timeout=15.0, allow_localhost_for_test=allow_localhost_for_test)
        except Exception as exc:
            return {"ok": False, "error": f"Erro ao baixar {norm_rel}: {exc}"}

        if expected_sha:
            actual_sha = hashlib.sha256(blob).hexdigest().lower()
            if actual_sha != expected_sha:
                return {
                    "ok": False,
                    "error": f"Falha de integridade SHA-256 em {norm_rel}.",
                }

        if norm_rel.endswith(".json"):
            try:
                json.loads(blob.decode("utf-8"))
            except Exception as exc:
                return {"ok": False, "error": f"JSON inválido em {norm_rel}: {exc}"}

        # Backup existing file
        if dest.is_file():
            bk_dest = backup_root / norm_rel
            bk_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, bk_dest)

        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_bytes(blob)
        tmp.replace(dest)
        updated.append(norm_rel)

    return {
        "ok": True,
        "updated_files": updated,
        "skipped_files": skipped,
        "remote_app_version": str(manifest.get("app_version", "")),
        "remote_data_version": str(manifest.get("data_version", "")),
        "needs_restart": any(not f.startswith("data/") for f in updated),
        "backup_dir": str(backup_root) if updated else None,
    }


def _cli() -> int:
    parser = argparse.ArgumentParser(description="Petit Planet Hub Remote Updater")
    parser.add_argument("--build-manifest", action="store_true", help="Gera manifest.json local com SHA-256.")
    parser.add_argument("--app-version", default="1.0.0")
    parser.add_argument("--data-version", default="2026.12.31.1")
    parser.add_argument("--notes", default="Atualização do Petit Planet Hub.")
    args = parser.parse_args()
    if args.build_manifest:
        m = build_manifest(BASE_DIR, args.app_version, args.data_version, args.notes)
        print(f"manifest.json gerado ({len(m['files'])} arquivos, app={m['app_version']}, data={m['data_version']})")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
