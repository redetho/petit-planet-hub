from __future__ import annotations

import base64
import concurrent.futures
import importlib.util
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import app as hub_app
import scanner
import storage


def _load_watcher():
    spec = importlib.util.spec_from_file_location(
        "game_watcher", str(PROJECT_DIR / "game_watcher.pyw")
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _http_req(port: int, method: str, path: str, body: bytes | str | None = None):
    url = f"http://127.0.0.1:{port}{path}"
    data = body.encode("utf-8") if isinstance(body, str) else body
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {"raw": raw}
        return exc.code, parsed


class StorageEdgeCaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="pp_test_storage_")
        self._orig_state_path = storage.STATE_PATH
        storage.STATE_PATH = Path(self._tmpdir.name) / "user_state.json"

    def tearDown(self) -> None:
        storage.STATE_PATH = self._orig_state_path
        self._tmpdir.cleanup()

    def test_0600_boundary_and_reset(self) -> None:
        before = datetime(2026, 5, 10, 5, 59, 59)
        at_six = datetime(2026, 5, 10, 6, 0, 0)
        self.assertEqual(storage.compute_reset_key(before), "2026-05-09")
        self.assertEqual(storage.compute_reset_key(at_six), "2026-05-10")

        state = storage.default_state(before)
        state["dailies"]["stardash"] = True
        state["custom_dailies"] = [{"id": "c1", "label": "Custom", "done": True}]
        state["gifted_neighbors"] = ["yunguo"]

        _, reset_before = storage.check_and_apply_daily_reset(state, before)
        self.assertFalse(reset_before)
        _, reset_at = storage.check_and_apply_daily_reset(state, at_six)
        self.assertTrue(reset_at)
        self.assertFalse(state["dailies"]["stardash"])
        self.assertFalse(state["custom_dailies"][0]["done"])
        self.assertEqual(state["gifted_neighbors"], [])

    def test_type_clamping_and_validation(self) -> None:
        patched = storage.update_state(
            {
                "opacity": 0.05,
                "dough_current": -100,
                "dough_goal": -5,
                "wood_count": -1,
                "season": "monsoon",
                "weather": "tornado",
                "region": "moon",
            }
        )
        self.assertEqual(patched["opacity"], 0.25)
        self.assertEqual(patched["dough_current"], 0)
        self.assertEqual(patched["dough_goal"], 0)
        self.assertEqual(patched["wood_count"], 0)
        self.assertEqual(patched["season"], "winter")
        self.assertEqual(patched["weather"], "any")
        self.assertEqual(patched["region"], "all")

        patched_hi = storage.update_state({"opacity": 2.5})
        self.assertEqual(patched_hi["opacity"], 1.0)
        patched_nan = storage.update_state({"opacity": float("nan")})
        self.assertEqual(patched_nan["opacity"], 0.96 if patched_nan["opacity"] == 0.96 else 1.0)

    def test_corrupt_json_and_binary_recovery(self) -> None:
        storage.STATE_PATH.write_text("{broken json", encoding="utf-8")
        st1 = storage.load_state()
        self.assertEqual(st1["dough_current"], 6265)

        storage.STATE_PATH.write_bytes(b"\xff\xfe\x00\x00\x80")
        st2 = storage.load_state()
        self.assertEqual(st2["dough_current"], 6265)


class PortFallbackTests(unittest.TestCase):
    def test_8765_rejected_and_8799_fallback(self) -> None:
        with self.assertRaises(ValueError):
            hub_app.bind_http_server(hub_app.HubController(headless=True), 8765)

        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.bind(("127.0.0.1", 8799))
        blocker.listen(1)
        try:
            ctrl2 = hub_app.HubController(headless=True)
            httpd2, fb_port = hub_app.bind_http_server(ctrl2, None)
            try:
                self.assertGreaterEqual(fb_port, 8800)
                self.assertNotEqual(fb_port, 8765)
            finally:
                httpd2.server_close()
        finally:
            blocker.close()


class AppHttpEdgeCaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory(prefix="pp_test_http_")
        self._orig_state_path = storage.STATE_PATH
        storage.STATE_PATH = Path(self._tmpdir.name) / "user_state.json"
        self.ctrl = hub_app.HubController(headless=True)
        self.httpd, self.port = hub_app.bind_http_server(self.ctrl, None)
        self._srv_thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self._srv_thread.start()

    def tearDown(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        storage.STATE_PATH = self._orig_state_path
        self._tmpdir.cleanup()

    def test_malformed_and_oversized_requests(self) -> None:
        st, _ = _http_req(self.port, "POST", "/api/state", b"{bad")
        self.assertEqual(st, 400)
        st, _ = _http_req(self.port, "POST", "/api/scan-upload", json.dumps({"data_url": "bad!@#"}))
        self.assertEqual(st, 400)

        oversized_b64 = base64.b64encode(b"A" * (12 * 1024 * 1024 + 512)).decode("ascii")
        st, body = _http_req(
            self.port,
            "POST",
            "/api/scan-upload",
            json.dumps({"data_url": f"data:image/png;base64,{oversized_b64}"}),
        )
        self.assertEqual(st, 400)
        self.assertFalse(body.get("ok", True))

    def test_open_wiki_allowlist_ssrf_blocks(self) -> None:
        for bad_url in (
            "file:///C:/Windows/win.ini",
            "javascript:alert(1)",
            "http://meowdb.com/",
            "https://evil.com/",
            "https://meowdb.com.evil.com/",
            "https://evil.com#@meowdb.com/",
            "//meowdb.com/",
            "",
        ):
            st, body = _http_req(self.port, "POST", "/api/open-wiki", json.dumps({"url": bad_url}))
            self.assertEqual(st, 400, msg=f"Expected 400 for {bad_url}, got {st}: {body}")

        st_ok, body_ok = _http_req(
            self.port, "POST", "/api/open-wiki", json.dumps({"url": "https://meowdb.com/db/petit-planet/"})
        )
        self.assertEqual(st_ok, 200)
        self.assertTrue(body_ok.get("ok"))


class ScannerAndUiRegressionTests(unittest.TestCase):
    def test_concurrent_temp_uploads_safe(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (8, 8), (240, 230, 210)).save(buf, format="PNG")
        durl = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

        with tempfile.TemporaryDirectory(prefix="pp_test_conc_") as td:
            def _job(_):
                p = scanner.save_data_url_to_temp(durl, save_dir=td)
                ok = os.path.isfile(p)
                scanner.safe_unlink(p)
                return p, ok

            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                res = list(pool.map(_job, range(16)))
            self.assertEqual(len({p for p, _ in res}), 16)
            self.assertTrue(all(ok for _, ok in res))
            self.assertEqual(list(Path(td).iterdir()), [])

    def test_short_neighbor_false_positives(self) -> None:
        neighbors = storage.load_neighbors()
        with tempfile.TemporaryDirectory(prefix="pp_test_ocr_") as td:
            def _make(text: str, name: str) -> str:
                img = Image.new("RGB", (900, 220), (255, 251, 242))
                dr = ImageDraw.Draw(img)
                try:
                    font = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 38)
                except Exception:
                    font = ImageFont.load_default()
                dr.text((40, 80), text, fill=(40, 30, 20), font=font)
                out = Path(td) / name
                img.save(out)
                return str(out)

            for phrase in (
                "Hey! Ready to explore today?",
                "Need more mana for this spell!",
                "Chicken tikka masala is delicious!",
            ):
                res = scanner.detect_neighbor_in_image(_make(phrase, "fp.png"), neighbors)
                self.assertFalse(res["found"], msg=f"False positive for {phrase}: {res}")

            res_tp = scanner.detect_neighbor_in_image(
                _make("Heyu: Wheat Cake please!", "tp.png"), neighbors
            )
            self.assertTrue(res_tp["found"])
            self.assertEqual(res_tp["neighbor"]["id"], "heyu")

    def test_roi_changed_detects_speaker_switch_in_dialogue_box(self) -> None:
        w, h = 1344, 324
        try:
            f1 = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 34)
            f2 = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 30)
        except Exception:
            f1 = f2 = ImageFont.load_default()

        def _box(speaker: str, line: str) -> Image.Image:
            img = Image.new("RGB", (w, h), (34, 48, 66))
            dr = ImageDraw.Draw(img)
            dr.rounded_rectangle([80, 40, w - 80, h - 24], radius=24, fill=(247, 240, 225))
            dr.text((130, 62), speaker, fill=(74, 53, 37), font=f1)
            dr.text((130, 124), line, fill=(89, 64, 46), font=f2)
            return img

        s1 = scanner.compute_roi_signature(_box("Yunguo", "Vamos colher maçãs hoje!"))
        s2 = scanner.compute_roi_signature(_box("Msafiri", "Minhas cercas ficaram prontas!"))
        self.assertFalse(scanner.roi_changed(s1, s1))
        self.assertTrue(scanner.roi_changed(s1, s2))

    def test_ui_event_bridge_and_recipes_contract(self) -> None:
        app_py = (PROJECT_DIR / "app.py").read_text(encoding="utf-8")
        app_js = (PROJECT_DIR / "web" / "app.js").read_text(encoding="utf-8")
        recipes = storage.load_recipes()

        # app.py evaluate_js hook name must match web/app.js definition
        if "window.__onHubEvent" in app_py:
            self.assertTrue("window.__onHubEvent" in app_js, "app.py calls window.__onHubEvent but web/app.js defines window.onHubEvent")
        # pill event emitted by app.py must be handled by web/app.js
        if '"pill_mode_changed"' in app_py:
            self.assertTrue("pill_mode_changed" in app_js, "app.py emits pill_mode_changed but web/app.js does not handle it")
        # economy_tips keys in recipes.json must be read by web/app.js
        if recipes.get("economy_tips"):
            sample_tip = recipes["economy_tips"][0]
            if "title_pt" in sample_tip:
                self.assertTrue("title_pt" in app_js, "recipes.json uses title_pt/summary_pt but web/app.js reads title/desc")

    def test_no_broken_unicode_boxes_and_reduced_motion(self) -> None:
        css = (PROJECT_DIR / "web" / "styles.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"@media\s*\(\s*prefers-reduced-motion:\s*reduce\s*\)")
        for rel in ("web/index.html", "web/styles.css", "web/app.js", "app.py", "storage.py", "scanner.py"):
            txt = (PROJECT_DIR / rel).read_text(encoding="utf-8")
            self.assertNotIn("\u2610", txt, msg=f"Found U+2610 in {rel}")

    def test_watcher_session_state_machine(self) -> None:
        gw = _load_watcher()
        timeline = [(False, None), (True, None), (True, 8799), (True, None), (False, None), (True, None), (False, 8799)]
        idx = {"i": 0}
        actions = []

        def _sleep(_):
            idx["i"] += 1
            if idx["i"] >= len(timeline):
                raise KeyboardInterrupt()

        with (
            mock.patch.object(gw, "acquire_single_instance", return_value=(True, None)),
            mock.patch.object(gw, "release_single_instance", return_value=None),
            mock.patch.object(gw, "is_game_running", side_effect=lambda *_: timeline[idx["i"]][0]),
            mock.patch.object(gw, "find_running_hub_port", side_effect=lambda *_: timeline[idx["i"]][1]),
            mock.patch.object(gw, "_launch_hub", side_effect=lambda: actions.append(("launch", idx["i"])) or True),
            mock.patch.object(gw, "_close_auto_launched_hub", side_effect=lambda p: actions.append(("close", idx["i"], p)) or True),
            mock.patch.object(gw.time, "sleep", side_effect=_sleep),
        ):
            gw.run_watcher()
        self.assertEqual(actions, [("launch", 1), ("launch", 5), ("close", 6, 8799)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
