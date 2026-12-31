from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import difflib
import json
import os
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

try:
    import cv2  # type: ignore
except ImportError:
    cv2 = None  # type: ignore
try:
    import numpy as np  # type: ignore
except ImportError:
    np = None  # type: ignore
from PIL import Image, ImageGrab

_DPI_INITIALIZED = False
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


def _configure_win32_apis(user32: Any, kernel32: Any) -> None:
    wintypes = ctypes.wintypes
    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, wintypes.LPDWORD]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.GetWindowRect.argtypes = [wintypes.HWND, wintypes.LPRECT]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        wintypes.PDWORD,
    ]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL


if os.name == "nt":
    try:
        _configure_win32_apis(ctypes.windll.user32, ctypes.windll.kernel32)
    except Exception:
        pass

_PS_OCR_SCRIPT = r"""
param([string]$ImagePath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

Function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}

[Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType = WindowsRuntime] | Out-Null
[Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime] | Out-Null

$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImagePath)) ([Windows.Storage.StorageFile])
$stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])

$items = New-Object System.Collections.Generic.List[object]
$seen = New-Object System.Collections.Generic.HashSet[string]

$available = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages
$preferred = @('pt-BR', 'en-US')
$engines = New-Object System.Collections.Generic.List[object]
foreach ($tag in $preferred) {
    $lang = New-Object Windows.Globalization.Language($tag)
    if ([Windows.Media.Ocr.OcrEngine]::IsLanguageSupported($lang)) {
        $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang)
        if ($null -ne $eng) { $engines.Add($eng) }
    }
}
if ($engines.Count -eq 0) {
    $fallback = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    if ($null -ne $fallback) { $engines.Add($fallback) }
}

foreach ($engine in $engines) {
    $ocrResult = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    foreach ($line in $ocrResult.Lines) {
        $text = $line.Text.Trim()
        if ($text.Length -eq 0) { continue }
        $minX = 999999; $minY = 999999; $maxR = 0; $maxB = 0
        foreach ($w in $line.Words) {
            $rect = $w.BoundingRect
            if ($rect.X -lt $minX) { $minX = $rect.X }
            if ($rect.Y -lt $minY) { $minY = $rect.Y }
            $r = $rect.X + $rect.Width
            $b = $rect.Y + $rect.Height
            if ($r -gt $maxR) { $maxR = $r }
            if ($b -gt $maxB) { $maxB = $b }
        }
        $key = "$text|$([int]($minX/20))|$([int]($minY/20))"
        if ($seen.Add($key)) {
            $items.Add(@{
                text = $text
                x = [int]$minX
                y = [int]$minY
                r = [int]$maxR
                b = [int]$maxB
            })
        }
    }
}

$stream.Dispose()
$langArr = @()
foreach ($l in $available) { $langArr += $l.LanguageTag }
$outItems = @()
foreach ($it in $items) {
    $outItems += [PSCustomObject]@{
        text = [string]$it.text
        x = [int]$it.x
        y = [int]$it.y
        r = [int]$it.r
        b = [int]$it.b
    }
}
$output = [PSCustomObject]@{
    languages = $langArr
    items = $outItems
} | ConvertTo-Json -Compress -Depth 4
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Write-Output $output
"""

_NOISE_SUBSTRINGS = (
    "petit planet",
    "petit manet",
    "omnifolio",
    "omnidex",
    "scanner ocr",
    "backup json",
    "exportar",
    "importar",
    "miracle parade",
    "gamewith",
    "meowdb",
    "arraste print",
    "linha(s) lida",
    "criatura(s) identificada",
    "grade hsv",
    "confirmu",
    "confirmar",
    "ano inteiro",
    "todas as galaxias",
    "agua doce",
    "grupo",
    "padrao",
    "progresso da colecao",
    "criaturas aquaticas",
    "peixes das quatro",
    "salto do abismo",
    "salto do peixe",
    "banho de neve",
    "agora guias",
    "diarias vizinhos",
    "abrir em janel",
    "janela limpa",
    "oculta o hub",
    "nao catalogados",
    "escanear",
    "cozy corner",
    "starsea",
    "players",
    "reset 06",
    "ctrl+t",
    "ctrl+v",
)

_NOISE_EXACT = {
    "novo",
    "max",
    "wiki",
    "criaturas",
    "insetos",
    "peixes",
    "praia",
    "crops",
    "flores",
    "plantas",
    "guias",
    "agora",
    "diarias",
    "vizinhos",
    "inverno",
    "verao",
    "outono",
    "primavera",
}


def _ensure_dpi_awareness() -> None:
    global _DPI_INITIALIZED
    if _DPI_INITIALIZED or os.name != "nt":
        return
    _DPI_INITIALIZED = True
    try:
        user32 = ctypes.windll.user32
        if hasattr(user32, "SetProcessDpiAwarenessContext"):
            user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        elif hasattr(user32, "SetProcessDPIAware"):
            user32.SetProcessDPIAware()
    except Exception:
        pass


def safe_unlink(path: str | Path | None) -> None:
    if not path:
        return
    try:
        os.unlink(str(path))
    except OSError:
        pass


def _normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    ascii_only = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9\s]", " ", ascii_only.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def run_windows_ocr_boxes(image_path: str) -> list[dict[str, Any]]:
    """Run WinRT OCR returning bounding boxes [{text, x, y, r, b}]."""
    abs_path = str(Path(image_path).resolve())
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"Imagem não encontrada: {abs_path}")

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".ps1", encoding="utf-8-sig", delete=False
    ) as script_file:
        script_file.write(_PS_OCR_SCRIPT)
        script_path = script_file.name

    try:
        proc = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                script_path,
                "-ImagePath",
                abs_path,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    finally:
        safe_unlink(script_path)

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "Erro desconhecido no OCR").strip()
        raise RuntimeError(f"WinRT OCR falhou: {err}")

    stdout = proc.stdout.strip()
    if not stdout:
        return []
    payload = json.loads(stdout.splitlines()[-1].strip())
    raw_items = payload.get("items", [])
    if isinstance(raw_items, dict):
        raw_items = [raw_items]
    out: list[dict[str, Any]] = []
    for it in raw_items:
        txt = str(it.get("text", "")).strip()
        if not txt:
            continue
        out.append(
            {
                "text": txt,
                "x": int(it.get("x", 0)),
                "y": int(it.get("y", 0)),
                "r": int(it.get("r", 0)),
                "b": int(it.get("b", 0)),
            }
        )
    return out


def run_windows_ocr(image_path: str) -> list[str]:
    boxes = run_windows_ocr_boxes(image_path)
    seen: set[str] = set()
    lines: list[str] = []
    for b in boxes:
        t = b["text"]
        if t and t not in seen:
            seen.add(t)
            lines.append(t)
    return lines


def _is_noise_line(text: str) -> bool:
    norm = _normalize(text)
    if len(norm) < 4 or norm in _NOISE_EXACT:
        return True
    if re.search(r"\d{2,}", text):
        return True
    if any(tok in norm for tok in _NOISE_SUBSTRINGS):
        return True
    if re.fullmatch(r"[?.\-_*•\s/]+", text.strip()):
        return True
    return False


def _group_ocr_cards(boxes: list[dict[str, Any]]) -> list[str]:
    """Spatially merge vertically stacked Omnidex card labels using 2D bounding boxes."""
    if not boxes:
        return []
    # Sort top-to-bottom, left-to-right
    sorted_boxes = sorted(boxes, key=lambda b: (b["y"], b["x"]))
    used: set[int] = set()
    merged_labels: list[str] = []

    def _cx(b: dict[str, Any]) -> float:
        return (b["x"] + b["r"]) / 2.0

    def _overlaps_x(a: dict[str, Any], b: dict[str, Any]) -> bool:
        h_overlap = min(a["r"], b["r"]) - max(a["x"], b["x"])
        if h_overlap > -8:
            return True
        return abs(_cx(a) - _cx(b)) <= 78

    for i, base in enumerate(sorted_boxes):
        if i in used:
            continue
        t = base["text"].strip()
        if not t or _normalize(t) in ("novo", "max") or re.fullmatch(r"[\d\s/.,:;*•?!-]+", t):
            used.add(i)
            continue

        group = [base]
        used.add(i)
        tail = base

        # Chain up to 2 continuation lines directly underneath this card title
        for _ in range(2):
            best_j = -1
            best_dy = 999
            for j in range(len(sorted_boxes)):
                if j in used:
                    continue
                cand = sorted_boxes[j]
                ct = cand["text"].strip()
                if not ct or _normalize(ct) in ("novo", "max") or re.fullmatch(r"[\d\s/.,:;*•?!-]+", ct):
                    continue
                dy = cand["y"] - tail["b"]
                line_h = max(14, tail["b"] - tail["y"])
                if -6 <= dy <= max(36, int(line_h * 1.45)) and _overlaps_x(tail, cand):
                    # Avoid merging huge banner headers together
                    if (tail["r"] - tail["x"]) > 360 or (cand["r"] - cand["x"]) > 360:
                        continue
                    # Do not merge unrelated far-right badges
                    if abs(_cx(tail) - _cx(cand)) < 90 and dy < best_dy:
                        best_dy = dy
                        best_j = j
            if best_j >= 0:
                group.append(sorted_boxes[best_j])
                used.add(best_j)
                tail = sorted_boxes[best_j]
            else:
                break

        # Join parts cleanly: hyphenated end glues directly without extra space
        combined = group[0]["text"].strip()
        for part in group[1:]:
            pt = part["text"].strip()
            if combined.endswith("-") or combined.endswith("–"):
                combined = combined.rstrip("-– ") + "-" + pt
            else:
                combined = combined + " " + pt
        merged_labels.append(combined)

    return merged_labels


def _extract_dough_candidate(lines: list[str]) -> int | None:
    candidates: list[int] = []
    for line in lines:
        for match in re.finditer(r"\b\d{1,3}(?:[.,]\d{3})+\b", line):
            val = int(re.sub(r"[.,]", "", match.group(0)))
            if 50 <= val <= 9_999_999:
                candidates.append(val)
    return candidates[0] if candidates else None


def _extract_counters(lines: list[str]) -> dict[str, dict[str, int]]:
    blob = "\n".join(lines)
    patterns = [
        ("fish", r"(?:criaturas\s+aqu[aá]ticas|peixes|fish)[^\d]{0,18}(\d{1,4})\s*/\s*(\d{1,4})"),
        ("insect", r"(?:insetos|criaturas\s+terrestres|insects|bugs)[^\d]{0,18}(\d{1,4})\s*/\s*(\d{1,4})"),
        ("shore", r"(?:praia|mariscos|shore)[^\d]{0,18}(\d{1,4})\s*/\s*(\d{1,4})"),
        ("crop", r"(?:cultivos|planta[çc][õo]es|crops)[^\d]{0,18}(\d{1,4})\s*/\s*(\d{1,4})"),
        ("flower", r"(?:flores|flowers)[^\d]{0,18}(\d{1,4})\s*/\s*(\d{1,4})"),
    ]
    found: dict[str, dict[str, int]] = {}
    for key, pat in patterns:
        m = re.search(pat, blob, flags=re.IGNORECASE)
        if m:
            cur, tot = int(m.group(1)), int(m.group(2))
            if 0 <= cur <= tot and 1 <= tot <= 2000:
                found[key] = {"current": cur, "total": tot}
    return found


def _match_entries(
    entries: list[dict[str, Any]],
    candidates: list[str],
    full_blob: str,
    kind: str,
) -> tuple[list[dict[str, Any]], set[str]]:
    matched: list[dict[str, Any]] = []
    matched_norms: set[str] = set()
    seen_ids: set[str] = set()
    cand_norms = [(c, _normalize(c)) for c in candidates]

    for entry in entries:
        eid = str(entry.get("id", "")).strip()
        if not eid or eid in seen_ids:
            continue

        raw_names: list[str] = []
        for field in ("name_en", "name_pt", "en", "pt"):
            v = entry.get(field)
            if isinstance(v, str) and v.strip():
                raw_names.append(v.strip())
        for list_field in ("aliases_pt", "aliases"):
            lv = entry.get(list_field)
            if isinstance(lv, list):
                raw_names.extend(str(x).strip() for x in lv if str(x).strip())

        best_score = 0.0
        best_term = ""
        best_cand_norm = ""

        for raw_name in raw_names:
            norm_name = _normalize(raw_name)
            if len(norm_name) < 4:
                continue

            if (len(norm_name.split()) >= 2 or len(norm_name) >= 7) and re.search(
                rf"\b{re.escape(norm_name)}\b", full_blob
            ):
                best_score = 1.0
                best_term = raw_name
                best_cand_norm = norm_name
                break

            name_words = norm_name.split()
            for _orig_cand, cn in cand_norms:
                if len(cn) < 4:
                    continue
                if norm_name == cn:
                    best_score = 1.0
                    best_term = raw_name
                    best_cand_norm = cn
                    break
                if len(cn) >= 10 and norm_name.startswith(cn) and len(cn) >= len(norm_name) * 0.55:
                    score = 0.90
                    if score > best_score:
                        best_score = score
                        best_term = raw_name
                        best_cand_norm = cn
                    continue
                ratio = difflib.SequenceMatcher(None, norm_name, cn).ratio()
                if ratio > best_score:
                    best_score = ratio
                    best_term = raw_name
                    best_cand_norm = cn
                if len(name_words) >= 2 and len(cn.split()) > len(name_words):
                    cwords = cn.split()
                    tlen = len(name_words)
                    for i in range(max(0, len(cwords) - tlen + 1)):
                        chunk = " ".join(cwords[i : i + tlen])
                        wr = difflib.SequenceMatcher(None, norm_name, chunk).ratio()
                        if wr > best_score:
                            best_score = wr
                            best_term = raw_name
                            best_cand_norm = chunk
            if best_score >= 1.0:
                break

        threshold = 0.90 if (kind in ("crop", "flower") and len(_normalize(best_term)) <= 6) else 0.79
        if best_score >= threshold:
            seen_ids.add(eid)
            if best_cand_norm:
                matched_norms.add(best_cand_norm)
            name_pt = entry.get("name_pt") or entry.get("pt") or entry.get("name_en") or entry.get("en") or eid
            name_en = entry.get("name_en") or entry.get("en") or ""
            matched.append(
                {
                    "id": eid,
                    "name_pt": name_pt,
                    "name_en": name_en,
                    "kind": kind,
                    "category": entry.get("category", kind),
                    "confidence": round(best_score, 2),
                    "matched_term": best_term,
                }
            )

    return matched, matched_norms


def _analyze_tile_saturation(image_path: str) -> dict[str, int]:
    if cv2 is None or np is None:
        raise RuntimeError("opencv-python/numpy não instalados (recurso legado desativado).")
    data = np.fromfile(image_path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        return {"colorful_tiles": 0, "dark_tiles": 0, "total_tiles": 0}
    h, w = img.shape[:2]
    roi = img[int(h * 0.12) : int(h * 0.90), int(w * 0.08) : int(w * 0.92)]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    rows, cols = 4, 6
    rh, rw = roi.shape[0] // rows, roi.shape[1] // cols
    colorful = dark = 0
    for r in range(rows):
        for c in range(cols):
            cell = hsv[r * rh : (r + 1) * rh, c * rw : (c + 1) * rw]
            if float(np.mean(cell[:, :, 2])) < 70 or float(np.mean(cell[:, :, 1])) < 35:
                dark += 1
            else:
                colorful += 1
    return {"colorful_tiles": colorful, "dark_tiles": dark, "total_tiles": rows * cols}


def analyze_omnidex_image(
    image_path: str,
    creatures: list[dict[str, Any]],
    crops: list[dict[str, Any]] | None = None,
    flowers: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Analyze a screenshot with 2D spatial card grouping for creatures, crops & flowers."""
    boxes = run_windows_ocr_boxes(image_path)
    raw_lines = [b["text"] for b in boxes if b["text"]]
    grouped_cards = _group_ocr_cards(boxes)

    # Deduplicate candidates: prefer spatially grouped card labels first, plus raw lines
    candidates: list[str] = []
    seen_c: set[str] = set()
    for text in grouped_cards + raw_lines:
        n = _normalize(text)
        if len(n) >= 3 and n not in seen_c:
            seen_c.add(n)
            candidates.append(text)

    full_blob = " ".join(_normalize(c) for c in grouped_cards) + " " + " ".join(_normalize(r) for r in raw_lines)

    matched_creatures, m_norms_c = _match_entries(creatures, candidates, full_blob, "creature")
    matched_crops, m_norms_cr = _match_entries(crops or [], candidates, full_blob, "crop")
    matched_flowers, m_norms_f = _match_entries(flowers or [], candidates, full_blob, "flower")

    all_matched_norms = m_norms_c | m_norms_cr | m_norms_f

    # Unknown candidates come ONLY from cleanly grouped full card titles (NO split fragments!)
    unknown_candidates: list[str] = []
    seen_u: set[str] = set()
    for label in grouped_cards:
        clean = label.strip().strip("•*:|")
        norm = _normalize(clean)
        if _is_noise_line(clean) or clean.endswith("-") or len(clean) > 34:
            continue
        if any(norm == mn or (len(norm) >= 5 and norm in mn) or (len(mn) >= 6 and mn in norm) for mn in all_matched_norms):
            continue
        if not any(ch.isalpha() for ch in clean):
            continue
        if norm not in seen_u:
            seen_u.add(norm)
            unknown_candidates.append(clean)

    detected_counters = _extract_counters(raw_lines)
    tile_stats = _analyze_tile_saturation(image_path)
    dough_detected = _extract_dough_candidate(raw_lines)

    summary_parts = [f"{len(grouped_cards)} itens lidos"]
    if matched_creatures:
        summary_parts.append(f"{len(matched_creatures)} criatura(s)")
    if matched_crops:
        summary_parts.append(f"{len(matched_crops)} crop(s)")
    if matched_flowers:
        summary_parts.append(f"{len(matched_flowers)} flor(es)")
    if not (matched_creatures or matched_crops or matched_flowers):
        summary_parts.append("0 encontrados")
    for k, v in detected_counters.items():
        summary_parts.append(f"{k}: {v['current']}/{v['total']}")

    return {
        "matched_ids": [m["id"] for m in matched_creatures],
        "matched_names": matched_creatures,
        "matched_creatures": matched_creatures,
        "matched_crops": matched_crops,
        "matched_flowers": matched_flowers,
        "unknown_candidates": unknown_candidates[:10],
        "grouped_cards": grouped_cards,
        "detected_counters": detected_counters,
        "raw_lines": raw_lines,
        "tile_stats": tile_stats,
        "dough_detected": dough_detected,
        "summary": " • ".join(summary_parts),
    }


def detect_neighbor_in_image(
    image_path: str, neighbors: list[dict[str, Any]]
) -> dict[str, Any]:
    raw_lines = run_windows_ocr(image_path)
    norm_lines = [_normalize(line) for line in raw_lines if _normalize(line)]
    full_blob = " ".join(norm_lines)

    best_neighbor: dict[str, Any] | None = None
    best_score = 0.0
    best_threshold = 0.80
    matched_alias = ""

    for neighbor in neighbors:
        aliases = [neighbor.get("name", "")] + list(neighbor.get("aliases", []))
        for alias in aliases:
            norm_alias = _normalize(alias)
            if len(norm_alias) < 3:
                continue
            is_short = len(norm_alias) <= 5
            required_threshold = 0.90 if is_short else 0.80

            if re.search(rf"\b{re.escape(norm_alias)}\b", full_blob):
                if 1.0 > best_score:
                    best_score = 1.0
                    best_neighbor = neighbor
                    best_threshold = required_threshold
                    matched_alias = alias
                break

            alias_best = 0.0
            for line in norm_lines:
                if len(line) < 3:
                    continue
                ratio = difflib.SequenceMatcher(None, norm_alias, line).ratio()
                if ratio > alias_best:
                    alias_best = ratio
                for token in line.split():
                    if len(token) < 3:
                        continue
                    tr = difflib.SequenceMatcher(None, norm_alias, token).ratio()
                    if tr > alias_best:
                        alias_best = tr

            if alias_best >= required_threshold and alias_best > best_score:
                best_score = alias_best
                best_neighbor = neighbor
                best_threshold = required_threshold
                matched_alias = alias

    if best_neighbor is not None and best_score >= best_threshold:
        return {
            "found": True,
            "neighbor": best_neighbor,
            "confidence": round(best_score, 2),
            "matched_alias": matched_alias,
            "raw_lines": raw_lines[:15],
        }
    return {
        "found": False,
        "neighbor": None,
        "confidence": round(best_score, 2),
        "matched_alias": "",
        "raw_lines": raw_lines[:15],
    }


def _window_title_matches_game(title: str) -> bool:
    t = title.strip().lower()
    if not t:
        return False
    if "hub" in t or "antigravity" in t or "browser" in t or "wiki" in t:
        return False
    return t in ("petitplanet", "petit planet") or t.startswith("petitplanet")


def get_foreground_window_rect(
    exe_name: str = "PetitPlanet.exe",
) -> tuple[int, int, int, int] | None:
    if os.name != "nt":
        return None
    _ensure_dpi_awareness()
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        _configure_win32_apis(user32, kernel32)
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        matched = False
        pid = ctypes.wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value:
            h_proc = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
            if h_proc:
                try:
                    buf_len = ctypes.wintypes.DWORD(1024)
                    buf = ctypes.create_unicode_buffer(buf_len.value)
                    if kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(buf_len)):
                        if os.path.basename(buf.value).lower() == exe_name.lower():
                            matched = True
                finally:
                    kernel32.CloseHandle(h_proc)
        if not matched:
            length = user32.GetWindowTextLengthW(hwnd)
            if 0 < length < 120:
                tbuf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, tbuf, length + 1)
                if _window_title_matches_game(tbuf.value):
                    matched = True
        if not matched:
            return None
        rect = ctypes.wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
        if rect.right <= rect.left or rect.bottom <= rect.top:
            return None
        if rect.left <= -30000 and rect.right <= -30000:
            return None
        return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
    except Exception:
        return None


def is_process_foreground(exe_name: str = "PetitPlanet.exe") -> bool:
    return get_foreground_window_rect(exe_name=exe_name) is not None


def capture_dialogue_roi_image(
    bbox: tuple[int, int, int, int] | None = None,
    crop_box: tuple[float, float, float, float] = (0.16, 0.62, 0.86, 0.96),
) -> Image.Image:
    target_bbox = bbox if bbox is not None else get_foreground_window_rect("PetitPlanet.exe")
    img: Image.Image | None = None
    if target_bbox is not None:
        try:
            img = ImageGrab.grab(bbox=target_bbox, all_screens=True)
        except Exception:
            img = None
    if img is None:
        img = ImageGrab.grab()
    w, h = img.size
    x0_f, y0_f, x1_f, y1_f = crop_box
    x0 = max(0, min(w - 1, int(round(w * x0_f))))
    y0 = max(0, min(h - 1, int(round(h * y0_f))))
    x1 = max(x0 + 1, min(w, int(round(w * x1_f))))
    y1 = max(y0 + 1, min(h, int(round(h * y1_f))))
    return img.crop((x0, y0, x1, y1))


def compute_roi_signature(pil_img: Image.Image) -> Any:
    resampling = getattr(getattr(Image, "Resampling", Image), "BILINEAR")
    thumb = pil_img.convert("L").resize((128, 32), resample=resampling)
    if np is not None:
        return np.asarray(thumb, dtype=np.uint8)
    return thumb.tobytes()


def roi_changed(
    prev_sig: Any | None,
    curr_sig: Any | None,
    threshold: float = 0.35,
) -> bool:
    if prev_sig is None or curr_sig is None:
        return True
    if np is not None and hasattr(prev_sig, "shape") and hasattr(curr_sig, "shape"):
        if prev_sig.shape != curr_sig.shape:
            return True
        diff = np.abs(prev_sig.astype(np.int16) - curr_sig.astype(np.int16))
        if float(np.mean(diff)) >= float(threshold):
            return True
        return float(np.mean(diff >= 10.0)) >= 0.008
    if len(prev_sig) != len(curr_sig) or not len(prev_sig):
        return True
    total = 0
    big = 0
    for a, b in zip(prev_sig, curr_sig):
        d = abs(a - b)
        total += d
        if d >= 10:
            big += 1
    n = len(prev_sig)
    if (total / n) >= float(threshold):
        return True
    return (big / n) >= 0.008


def detect_neighbor_from_pil(
    pil_img: Image.Image,
    neighbors: list[dict[str, Any]],
    save_dir: str | None = None,
) -> dict[str, Any]:
    target_dir = Path(save_dir) if save_dir else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="petit_planet_roi_", suffix=".png", dir=str(target_dir), delete=False
    ) as tmp:
        tmp_path = tmp.name
    try:
        pil_img.save(tmp_path, format="PNG")
        return detect_neighbor_in_image(tmp_path, neighbors)
    finally:
        safe_unlink(tmp_path)


def capture_screen_to_temp(save_dir: str | None = None) -> str:
    target_dir = Path(save_dir) if save_dir else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="petit_planet_omnidex_", suffix=".png", dir=str(target_dir), delete=False
    ) as tmp:
        out_path = tmp.name
    try:
        img = ImageGrab.grab()
        img.save(out_path, format="PNG")
    except Exception:
        safe_unlink(out_path)
        raise
    return out_path


def save_data_url_to_temp(data_url: str, save_dir: str | None = None) -> str:
    if "," in data_url:
        header, b64_data = data_url.split(",", 1)
    else:
        header, b64_data = "", data_url
    ext = ".jpg" if "jpeg" in header.lower() or "jpg" in header.lower() else ".png"
    raw = base64.b64decode(b64_data)
    target_dir = Path(save_dir) if save_dir else Path(tempfile.gettempdir())
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix="petit_planet_upload_", suffix=ext, dir=str(target_dir), delete=False
    ) as tmp:
        out_path = tmp.name
    try:
        Path(out_path).write_bytes(raw)
    except Exception:
        safe_unlink(out_path)
        raise
    return out_path
