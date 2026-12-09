"""Safe standard-library smoke tests for the local Conflux Portal.

Run from conflux/portal-app: python3 -m unittest test_portal.py -v
No game or external application is executed.
"""
import re
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer
from unittest import mock

import game_locator

import portal


class PortalSmokeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        portal.SUGGESTIONS.clear()
        self.original_config = portal.CONFIG
        portal.CONFIG = Path(self.tmp.name) / "apps.json"
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), portal.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:" + str(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        portal.CONFIG = self.original_config
        self.tmp.cleanup()

    def get(self, path):
        with urlopen(self.base + path, timeout=3) as response:
            return response.status, response.read().decode("utf-8")

    def test_home_and_scripts_are_served(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('id="home"', html)
        self.assertIn('class="threshold-postscript"', html)
        self.assertIn("Arch &lt;3's you xoxo", html)
        self.assertIn("Substantial documentation", html)
        self.assertIn('id="home-game-action"', html)
        self.assertIn('id="readme-source-status"', html)
        self.assertIn('id="soundtrack-downloads"', html)
        self.assertIn('id="music-album-download"', html)
        self.assertIn('id="guide"', html)
        self.assertIn("Journey progress is not automatically saved", html)
        status, js = self.get("/app.js")
        self.assertEqual(status, 200)
        self.assertIn('b.dataset.page', js)
        status, readme = self.get("/project/README.md")
        self.assertEqual(status, 200)
        self.assertIn("# Conflux / CrystalCove", readme)
        status, renderer = self.get("/readme.js")
        self.assertEqual(status, 200)
        self.assertIn("document.createDocumentFragment()", renderer)
        status, css = self.get("/familiars.css")
        self.assertEqual(status, 200)
        for marker in ('data-node="medio"', 'data-node="ratio"',
                       'data-node="nexus"', 'data-node="specula"',
                       'data-node="limen"', '.pet-hood', '.pet-face-mask'):
            self.assertIn(marker, css)
        status, choice = self.get("/link_choice.js")
        self.assertEqual(status, 200)
        self.assertIn('dialog.showModal()', choice)
        self.assertIn('id="open-choice-dialog"', html)
        self.assertIn('class="nav-external"', html)
        self.assertNotIn('View the portable Markdown Player Manual', html)
        self.assertIn('id="music-seek"', html)
        self.assertIn('id="music-visual-toggle"', html)
        self.assertIn('data-page="tour"', html)
        self.assertIn('id="video-tour-list"', html)
        for route, marker in (
            ("/soundstage.css", ".music-timeline"),
            ("/soundstage.js", "createMediaStreamSource"),
            ("/portal_finish.css", "grid-template-areas"),
            ("/portal_symbols.css", ".nav-symbol"),
            ("/portal_typography.css", "Conflux Marcellus"),
            ("/portal_optical.css", 'data-node="nexus"'),

            ("/video_tour.js", "conflux.portal.video-tour.v0.1"),
        ):
            status, body = self.get(route)
            self.assertEqual(status, 200)
            self.assertIn(marker, body)
        status, body = self.get("/video-tour/catalog.json")
        self.assertEqual(status, 200)
        tour = json.loads(body)
        self.assertEqual(len(tour["items"]), 4)
        self.assertEqual(tour["release_tag"], "conflux-portal-tour-v0.1")

    def test_public_technical_atlas(self):
        _, home = self.get('/')
        self.assertIn('id="node-atlas"', home)
        self.assertIn('href="/technical-atlas.html"', home)
        status, body = self.get('/technical-atlas.html')
        self.assertEqual(status, 200)
        self.assertIn('Public Technical Atlas', body)
        self.assertEqual(body.count('class="map"'), 5)
        self.assertEqual(body.count('Five Node perspectives'), 5)
        for private_marker in ('QuantumCove', 'Conflux-Hermes', 'AnchorRepo', 'YggdrasilAssets', '/home/architect', 'DISCORD_BOT_TOKEN'):
            self.assertNotIn(private_marker, body)
        with self.assertRaises(HTTPError) as unknown:
            urlopen(self.base + '/technical-atlas-private.html', timeout=3)
        self.assertEqual(unknown.exception.code, 404)

    def test_self_hosted_offline_fonts_and_bounded_routes(self):
        for name in ("Marcellus-Latin.woff2", "SourceSans3-Latin.woff2",
                     "JetBrainsMono-Latin.woff2"):
            with urlopen(self.base + "/fonts/" + name, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.headers["Content-Type"], "font/woff2")
                self.assertEqual(response.read(4), b"wOF2")
        with self.assertRaises(HTTPError) as unknown:
            urlopen(self.base + "/fonts/not-registered.woff2", timeout=3)
        self.assertEqual(unknown.exception.code, 404)

    def test_bundled_apps_open(self):
        for route, expected in (("/apps/atelier", "Conflux · The Atelier"),
                                ("/apps/ledger", "Conflux Ledger")):
            status, html = self.get(route)
            self.assertEqual(status, 200)
            self.assertIn(expected, html)
            self.assertIn("<script", html)

    def test_unconfigured_catalog_states(self):
        _, body = self.get("/api/status")
        data = json.loads(body)
        by_id = {item["id"]: item for item in data["apps"]}
        self.assertEqual(by_id["conflux-game"]["action"], "download")
        self.assertEqual(by_id["conflux-atelier"]["action"], "open")
        self.assertEqual(by_id["conflux-ledger"]["action"], "open")
        self.assertEqual(data["vos"], "not-connected")
        self.assertEqual(data["portal_root"], str(portal.ROOT))

    def test_configured_game_is_launchable_but_not_started_by_test(self):
        executable = Path(self.tmp.name) / "mock-game.sh"
        executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        executable.chmod(0o700)
        portal.CONFIG.write_text(json.dumps([{
            "id": "conflux-game", "name": "Mock", "executable": str(executable)
        }]), encoding="utf-8")
        _, body = self.get("/api/status")
        by_id = {item["id"]: item for item in json.loads(body)["apps"]}
        self.assertEqual(by_id["conflux-game"]["action"], "launch")
        self.assertTrue(by_id["conflux-game"]["installed"])
        self.assertEqual(by_id["conflux-atelier"]["action"], "open")

    def test_launch_requires_valid_origin_and_token(self):
        body = json.dumps({"id": "conflux-game"}).encode("utf-8")
        request = Request(self.base + "/api/launch", data=body, method="POST",
                          headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(request, timeout=3)
        self.assertEqual(err.exception.code, 403)

        request = Request(self.base + "/api/launch", data=body, method="POST",
                          headers={"Content-Type": "application/json",
                                   "Origin": self.base,
                                   "X-Conflux-Token": portal.TOKEN})
        with self.assertRaises(HTTPError) as err:
            urlopen(request, timeout=3)
        self.assertEqual(err.exception.code, 404)


    def post(self, path, payload):
        data = json.dumps(payload).encode("utf-8")
        request = Request(self.base + path, data=data, method="POST",
                          headers={"Content-Type": "application/json",
                                   "Origin": self.base,
                                   "X-Conflux-Token": portal.TOKEN})
        with urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def test_portal_opens_real_chatgpt_codex_and_personal_fork(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('id="assistant-dock-toggle"', html)
        self.assertIn('id="assistant-open-nav"', html)
        self.assertIn('id="bridge-repository"', html)
        self.assertIn('id="bridge-handoff"', html)
        self.assertIn('id="development-setup"', html)
        self.assertIn('id="codex-transcript"', html)
        self.assertIn('id="codex-message"', html)
        self.assertIn('id="codex-edits"', html)
        self.assertEqual(html.count('id="bridge-repository"'), 1)
        self.assertEqual(html.count('id="updates-check"'), 1)
        self.assertEqual(html.count('id="updates-apply"'), 1)
        self.assertEqual(html.count('id="updates-relaunch"'), 1)
        self.assertNotIn('id="bridge-review-local"', html)
        self.assertEqual(self.get("/portal_codex.js")[0], 200)
        self.assertEqual(self.get("/portal_codex.css")[0], 200)
        status, details = self.get("/api/codex/status")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(details)["running"])
        status, events = self.get("/api/codex/events?since=0")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(events)["events"], [])
        self.assertIn('id="bridge-chatgpt"', html)
        self.assertIn('id="bridge-codex"', html)
        self.assertIn('href="https://chatgpt.com/"', html)
        self.assertIn('href="https://chatgpt.com/codex/"', html)
        self.assertIn('target="_blank" rel="noopener noreferrer"', html)
        self.assertNotIn('id="assistant-iframe"', html)
        self.assertNotIn('id="connect-chatgpt"', html)
        self.assertEqual(self.get("/portal_bridge.js")[0], 200)
        self.assertEqual(self.get("/portal_bridge.css")[0], 200)
        # No credentials are needed to open these external sites; the Portal
        # has only a stored repo preference and text handoff.
        status, raw = self.get("/api/studio/status")
        self.assertEqual(status, 200)
        self.assertIn("git_ready", json.loads(raw))

    def test_studio_is_local_and_requires_explicit_theme_approval(self):
        from theme_studio import DEFAULT
        status, page = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('id="studio"', page)
        self.assertIn('id="studio-texture"', page)
        self.assertIn('id="assistant-dock"', page)
        self.assertIn('id="pull-desk"', page)
        self.assertIn('id="pull-refresh"', page)
        self.assertNotIn('id="studio-commit"', page)
        self.assertEqual(self.get("/theme_studio.js")[0], 200)
        self.assertEqual(self.get("/theme_studio.css")[0], 200)
        status, raw = self.get("/api/studio/status")
        self.assertEqual(status, 200)
        self.assertIn("git_ready", json.loads(raw))

        with mock.patch.object(portal.STUDIO, "pending", None):
            status, result = self.post("/api/studio/propose", {
                "name": "Local Test", "agent": "ratio",
                "provider": "manual", "palette": DEFAULT,
                "instruction": "",
            })
            self.assertEqual(status, 200)
            self.assertEqual(result["slug"], "local-test")
            with self.assertRaises(HTTPError) as denied:
                self.post("/api/studio/publish", {"ticket": result["ticket"]})
            self.assertEqual(denied.exception.code, 409)

        request = Request(self.base + "/api/studio/main",
                          data=b'{"confirmation":"RETURN TO MAIN"}', method="POST",
                          headers={"Content-Type": "application/json",
                                   "Origin": "https://attacker.invalid",
                                   "X-Conflux-Token": portal.TOKEN})
        with self.assertRaises(HTTPError) as forbidden:
            urlopen(request, timeout=3)
        self.assertEqual(forbidden.exception.code, 403)

    def test_agent_edit_and_pr_routes_are_local_and_authenticated(self):
        self.assertEqual(self.get("/assistant_frame.js")[0], 200)
        self.assertEqual(self.get("/assistant_frame.css")[0], 200)
        self.assertEqual(self.get("/pull_desk.js")[0], 200)
        self.assertEqual(self.get("/pull_desk.css")[0], 200)
        status, data = self.get("/api/changes/files")
        self.assertEqual(status, 200)
        self.assertIn("conflux/portal-app/theme_studio.css",
                      [x["path"] for x in json.loads(data)["files"]])
        with mock.patch.object(portal, "PULLS") as prs:
            prs.list.return_value = {"repository": "example/repo", "pulls": []}
            status, raw = self.get("/api/pulls/list")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(raw)["repository"], "example/repo")
        for path in ("/api/changes/propose", "/api/changes/publish",
                     "/api/pulls/merge", "/api/connections/start"):
            request = Request(self.base + path, data=b"{}",
                              headers={"Content-Type": "application/json"},
                              method="POST")
            with self.assertRaises(HTTPError) as error:
                urlopen(request, timeout=3)
            self.assertEqual(error.exception.code, 403)

    def test_migration_utility_is_served(self):
        status, html = self.get("/apps/migration")
        self.assertEqual(status, 200)
        self.assertIn("Migration Utility", html)
        self.assertIn("Download backup ZIP", html)
        status, page = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('href="/apps/migration"', page)

    def test_download_page_and_palettes(self):
        status, html = self.get("/downloads")
        self.assertEqual(status, 200)
        self.assertIn('id="downloads"', html)
        self.assertIn('id="game-browse"', html)
        self.assertIn('id="game-folder-input"', html)
        self.assertIn('id="game-find"', html)
        self.assertIn("Conflux-V0.2-Linux-x86_64.tar.gz", html)
        self.assertIn("releases/tag/v0.1", html)
        self.assertNotIn("Conflux-V0.1-Linux-x86_64.tar.gz", html)
        self.assertIn("--amber:#e9bf84", html)
        self.assertIn("--violet:#c2a4f3", html)
        self.assertIn("--blue:#84bff3", html)
        self.assertIn("--green:#9cdec0", html)

    def test_wayfinding_styles_and_single_room_nav(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertEqual(html.count('class="nav-group"'), 4)
        self.assertEqual(html.count('class="nav-stewards"'), 1)
        sidebar_nav = html.split('<nav class="portal-nav"', 1)[1].split('</nav>', 1)[0]
        expected_rooms = {"home", "apps", "downloads", "vos", "library", "nodes", "tour",
                          "soundtrack", "philosophy", "about-arch", "guide", "service-setup",
                          "studio", "updates", "discovery", "settings"}
        nav_rooms = re.findall(r'<button data-page="([^"]+)"', sidebar_nav)
        panel_rooms = re.findall(r'<section class="panel" id="([^"]+)"', html)
        self.assertEqual(set(nav_rooms), expected_rooms)
        self.assertEqual(set(panel_rooms), expected_rooms)
        self.assertEqual(len(nav_rooms), len(expected_rooms))
        self.assertEqual(len(panel_rooms), len(expected_rooms))
        self.assertIn('id="nav-group-create"', html)
        self.assertIn('id="nav-group-maintain"', html)
        self.assertIn('href="/portal_polish.css"', html)
        status, css = self.get("/portal_polish.css")
        self.assertEqual(status, 200)
        self.assertIn("prefers-reduced-motion:reduce", css)
        self.assertIn("pet-steward-heading", css)

    def test_bounded_folder_search_and_explicit_registration(self):
        game = Path(self.tmp.name) / "Games" / "V0.1"
        game.mkdir(parents=True)
        launcher = game / "PlayConflux.sh"
        launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        launcher.chmod(0o700)
        status, data = self.post("/api/game/find", {"directory": str(Path(self.tmp.name))})
        self.assertEqual(status, 200)
        self.assertEqual(len(data["candidates"]), 1)
        self.assertEqual(data["candidates"][0]["path"], str(launcher))
        self.assertTrue(data["candidates"][0]["ready"])
        self.assertFalse(portal.CONFIG.exists(), "Inspection must not register anything")
        status, out = self.post("/api/game/register", {"path": str(launcher)})
        self.assertEqual(status, 200)
        self.assertTrue(out["registered"])
        self.assertEqual(out["apps"][0]["action"], "launch")
        saved = json.loads(portal.CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(saved[0]["executable"], str(launcher))
        self.assertEqual(portal.CONFIG.stat().st_mode & 0o777, 0o600)

    def test_registration_requires_a_fresh_inspection(self):
        game = Path(self.tmp.name) / "PlayConflux.sh"
        game.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        game.chmod(0o700)
        with self.assertRaises(HTTPError) as err:
            self.post("/api/game/register", {"path": str(game)})
        self.assertEqual(err.exception.code, 400)
        self.assertFalse(portal.CONFIG.exists())

    def test_nonexistent_folder_is_rejected(self):
        with self.assertRaises(HTTPError) as err:
            self.post("/api/game/find", {"directory": str(Path(self.tmp.name) / "missing")})
        self.assertEqual(err.exception.code, 400)

    def test_symlink_launchers_are_not_suggested(self):
        src = Path(self.tmp.name) / "elsewhere.sh"
        src.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        src.chmod(0o700)
        root = Path(self.tmp.name) / "Game"
        root.mkdir()
        (root / "PlayConflux.sh").symlink_to(src)
        results = game_locator.scan_folder(str(root))
        self.assertEqual(results["candidates"], [])

    def test_picker_cancel_does_not_register(self):
        with mock.patch("game_locator.picker_program",
                        return_value=("kdialog", "/usr/bin/kdialog")):
            with mock.patch("game_locator.subprocess.run") as run:
                run.return_value.returncode = 1
                run.return_value.stdout = ""
                _, data = self.post("/api/game/browse", {})
                self.assertTrue(data["cancelled"])
                self.assertFalse(portal.CONFIG.exists())
                self.assertEqual(run.call_args.args[0][0], "/usr/bin/kdialog")

    def test_protect_other_app_config(self):
        game = Path(self.tmp.name) / "PlayConflux.sh"
        game.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        game.chmod(0o700)
        portal.CONFIG.write_text(json.dumps([{
            "id": "my-local-tool", "name": "Private tool",
            "executable": "/usr/bin/true"
        }]), encoding="utf-8")
        self.post("/api/game/find", {"directory": self.tmp.name})
        self.post("/api/game/register", {"path": str(game)})
        entries = json.loads(portal.CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["id"], "my-local-tool")

    def test_update_page_and_authenticated_check(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        for marker in ('id="updates"', 'id="updates-check"',
                       'id="updates-apply"', 'id="updates-relaunch"',
                       'id="desktop-install"'):
            self.assertIn(marker, html)
        for route in ("/api/updates/check", "/api/updates/apply",
                      "/api/updates/relaunch", "/api/desktop/install"):
            request = Request(self.base + route, data=b"{}", method="POST",
                              headers={"Content-Type": "application/json"})
            with self.assertRaises(HTTPError) as err:
                urlopen(request, timeout=3)
            self.assertEqual(err.exception.code, 403)
        with mock.patch.object(portal.UPDATES, "check",
                               return_value={"status": "current", "can_apply": False}) as check:
            _, data = self.post("/api/updates/check", {})
            self.assertEqual(data["status"], "current")
            check.assert_called_once_with()
        with mock.patch.object(portal.UPDATES, "apply",
                               return_value={"updated": True, "relaunch": True}) as apply:
            _, data = self.post("/api/updates/apply", {})
            self.assertTrue(data["relaunch"])
            apply.assert_called_once_with()

    def test_relaunch_requires_completed_update(self):
        previous = portal.UPDATES.restart_needed
        portal.UPDATES.restart_needed = False
        try:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/updates/relaunch", {})
            self.assertEqual(err.exception.code, 409)
        finally:
            portal.UPDATES.restart_needed = previous

    def test_approved_relaunch_spawns_a_waiting_local_process(self):
        previous = portal.UPDATES.restart_needed
        portal.UPDATES.restart_needed = True
        try:
            with mock.patch("portal.subprocess.Popen") as spawned:
                spawned.return_value.pid = 12345
                with mock.patch.object(portal.Path, "home",
                                       return_value=Path(self.tmp.name)):
                    status, data = self.post("/api/updates/relaunch", {})
                self.assertEqual(status, 200)
                self.assertTrue(data["relaunching"])
                self.assertEqual(data["pid"], 12345)
                argv = spawned.call_args.args[0]
                self.assertIsInstance(argv, list)
                self.assertEqual(argv[-1], "--handoff")
                self.assertTrue(argv[1].endswith("portal.py"))
                self.assertTrue(spawned.call_args.kwargs["start_new_session"])
        finally:
            portal.UPDATES.restart_needed = previous

    def test_desktop_shortcut_is_only_installed_on_explicit_click(self):
        with mock.patch("portal.install_desktop_launcher",
                        return_value="/fake/user/applications/conflux-portal.desktop") as install:
            status, data = self.post("/api/desktop/install", {})
            self.assertEqual(status, 200)
            self.assertTrue(data["installed"])
            install.assert_called_once_with()

    def test_soundtrack_catalog_and_script_are_served_without_audio(self):
        status, html = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn('id="soundtrack"', html)
        self.assertIn('id="music-toggle"', html)
        self.assertIn('id="music-files"', html)
        self.assertIn('aria-pressed="false"', html)
        self.assertIn('src="/music.js"', html)
        status, js = self.get("/music.js")
        self.assertEqual(status, 200)
        self.assertIn("URL.createObjectURL(file)", js)
        self.assertIn('fetch("/soundtrack/catalog.json"', js)
        status, body = self.get("/soundtrack/catalog.json")
        self.assertEqual(status, 200)
        manifest = json.loads(body)
        self.assertEqual(manifest["schema"], "conflux.soundtrack.catalog.v0.1")
        self.assertEqual(len(manifest["tracks"]), 26)
        self.assertEqual(sum(len(t["variants"]) for t in manifest["tracks"]), 28)
        self.assertEqual(manifest["verified_recording_count"], 11)
        self.assertEqual(manifest["public_individual_mp3_count"], 17)
        self.assertTrue(any(t["title"] == "Little Adventurer" for t in manifest["tracks"]))
        self.assertTrue(any(t["title"] == "Silicon Saints" for t in manifest["tracks"]))
        self.assertEqual(sum(isinstance(v.get("sha256"), str) and len(v["sha256"]) == 64
                             for t in manifest["tracks"] for v in t["variants"]), 11)
        self.assertEqual(sum(v.get("sha256") is None
                             for t in manifest["tracks"] for v in t["variants"]), 17)
        oath = next(item for item in manifest["tracks"]
                    if item["title"] == "Sacrament of Oath")
        self.assertIn("two_distinct_versions", oath["status"])
        self.assertEqual(len(oath["variants"]), 2)
        self.assertTrue(all(v["publication_status"] == "sha256_verified_staged_pending_upload" for v in oath["variants"]))
        with self.assertRaises(HTTPError) as err:
            self.get("/soundtrack/anything.mp3")
        self.assertEqual(err.exception.code, 404)

    def test_auto_soundtrack_catalog_and_audio_range(self):
        sample = Path(self.tmp.name) / "Conflux-Test.mp3"
        sample.write_bytes(b"ID3-0123456789")
        with mock.patch.object(portal.music_library, "library",
            return_value={"available": 1, "tracks": [
                {"title": "Conflux Test", "variants": [{"url": "/music/audio/Conflux-Test.mp3"}]}
            ]}):
            status, payload = self.get("/api/music/library")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(payload)["available"], 1)
        with mock.patch.object(portal.music_library, "local_asset",
                               side_effect=lambda name: sample if name == "Conflux-Test.mp3" else None):
            request = Request(self.base + "/music/audio/Conflux-Test.mp3",
                              headers={"Range": "bytes=4-8"})
            with urlopen(request, timeout=3) as response:
                self.assertEqual(response.status, 206)
                self.assertEqual(response.headers["Content-Range"], "bytes 4-8/14")
                self.assertEqual(response.read(), b"01234")
            with self.assertRaises(HTTPError) as err:
                urlopen(self.base + "/music/audio/secrets", timeout=3)
            self.assertEqual(err.exception.code, 404)

    def test_zip_install_requires_an_explicit_authenticated_post(self):
        request = Request(self.base + "/api/music/install", data=b"ZIP",
                          method="POST", headers={"Content-Type": "application/zip"})
        with self.assertRaises(HTTPError) as err:
            urlopen(request, timeout=3)
        self.assertEqual(err.exception.code, 403)
        request = Request(self.base + "/api/music/install", data=b"ZIP", method="POST",
                          headers={"Content-Type": "application/zip", "Origin": self.base,
                                   "X-Conflux-Token": portal.TOKEN})
        with mock.patch.object(portal.music_library, "install_release_zip",
                               return_value={"installed": 7}) as install:
            with urlopen(request, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.load(response)["installed"], 7)
            install.assert_called_once_with(b"ZIP")

    def test_direct_github_soundtrack_install_requires_explicit_authenticated_post(self):
        route = self.base + "/api/music/install-public"
        unauthorized = Request(route, data=b"", method="POST")
        with self.assertRaises(HTTPError) as err:
            urlopen(unauthorized, timeout=3)
        self.assertEqual(err.exception.code, 403)
        request = Request(route, data=b"", method="POST",
                          headers={"Origin": self.base,
                                   "X-Conflux-Token": portal.TOKEN})
        with mock.patch.object(portal.music_library, "install_from_public_release",
                               return_value={"installed": 11}) as installer:
            with urlopen(request, timeout=3) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(json.load(response)["installed"], 11)
            installer.assert_called_once_with()
        unexpected_body = Request(route, data=b"{}", method="POST",
                                   headers={"Origin": self.base,
                                            "X-Conflux-Token": portal.TOKEN})
        with self.assertRaises(HTTPError) as err:
            urlopen(unexpected_body, timeout=3)
        self.assertEqual(err.exception.code, 400)

    def test_tailscale_updater_is_owner_opt_in_and_scope_isolated(self):
        settings = Path(self.tmp.name) / "tailscale-updates.json"
        host = "portal.example.ts.net"
        user = "owner@example.com"
        identity = {"Host": host, "Tailscale-User-Login": user}
        def request(path, headers=identity, *, send=False):
            body = b"{}" if send else None
            req = Request(self.base + path, data=body,
                          headers={"Content-Type": "application/json", **headers})
            with urlopen(req, timeout=3) as response:
                return json.load(response)

        with mock.patch.object(portal, "UPDATE_OWNER", settings), \
                mock.patch.object(portal.tailscale_media, "private_portal_route") as private, \
                mock.patch.object(portal.UPDATES, "check", return_value={"can_apply": True}) as check, \
                mock.patch.object(portal.UPDATES, "apply", return_value={"updated": True}) as apply:
            private.return_value = True
            with self.assertRaises(HTTPError) as error:
                request("/api/updates/session")
            self.assertEqual(error.exception.code, 403)
            self.assertTrue(self.post("/api/updates/owner", {"login": user})[1]["enabled"])
            self.assertEqual(settings.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(self.get("/api/updates/session")[1]), {"login": user})
            self.assertEqual(set(request("/api/updates/session")), {"update_token", "can_pair"})
            token = request("/api/updates/session")["update_token"]
            write = dict(identity, Origin="https://" + host, **{"X-Conflux-Update-Token":token})
            self.assertTrue(request("/api/updates/check", write, send=True)["can_apply"])
            self.assertTrue(request("/api/updates/apply", write, send=True)["updated"])
            check.assert_called_once_with()
            apply.assert_called_once_with()

            for path, headers, send in (
                ("/api/status", identity, False),
                ("/api/updates/session", {"Host": host}, False),
                ("/api/updates/session", dict(identity, **{"Tailscale-User-Login":"other@example.com"}), False),
                ("/api/updates/check", dict(write, Origin="https://elsewhere.example.org"), True),
                ("/api/updates/check", dict(write, **{"X-Conflux-Update-Token":"f" * 64}), True),
                ("/api/updates/owner", write, True),
                ("/api/desktop/install", write, True),
                ("/api/services/install", write, True)
            ):
                with self.assertRaises(HTTPError) as error:
                    request(path, headers, send=send)
                self.assertEqual(error.exception.code, 403)
            private.return_value = False
            with self.assertRaises(HTTPError) as error:
                request("/api/updates/check", write, send=True)
            self.assertEqual(error.exception.code, 403)
            self.assertFalse(self.post("/api/updates/owner", {"login": ""})[1]["enabled"])
            self.assertFalse(settings.exists())
            private.return_value = True
            with self.assertRaises(HTTPError) as error:
                request("/api/updates/check", write, send=True)
            self.assertEqual(error.exception.code, 403)
            check.assert_called_once_with()

    def test_tagged_client_pairs_once_without_account_email(self):
        from http.cookies import SimpleCookie
        path = Path(self.tmp.name) / "paired-browser.json"
        owner_path = Path(self.tmp.name) / "update-owner.json"
        pairing = portal.update_pairing.BrowserPairing(path)
        host = "portal.example.ts.net"
        origin = "https://" + host
        tagged = {"Host": host, "Origin": origin}
        owner = {**tagged, "Tailscale-User-Login": "owner@example.com"}

        def call(api, *, headers=tagged, body=None):
            req = Request(self.base + "/api/updates/" + api,
                          data=None if body is None else json.dumps(body).encode(),
                          headers={"Content-Type": "application/json", **headers})
            with urlopen(req, timeout=3) as response:
                return json.load(response), response.headers

        def denied(api, **kwargs):
            with self.assertRaises(HTTPError) as error:
                call(api, **kwargs)
            self.assertEqual(error.exception.code, 403)

        with mock.patch.object(portal, "UPDATE_PAIRING", pairing), \
                mock.patch.object(portal, "UPDATE_OWNER", owner_path), \
                mock.patch.object(portal.tailscale_media, "private_portal_route", return_value=True) as private, \
                mock.patch.object(portal.UPDATES, "check", return_value={"can_apply": True}) as check:
            denied("session")
            denied("pair/code", body={})
            code = self.post("/api/updates/pair/code", {})[1]["code"]
            denied("pair", headers={**tagged, "Origin":"https://elsewhere.example.com"}, body={"code":code})
            private.return_value = False
            denied("pair", body={"code": code})
            private.return_value = True
            result, headers = call("pair", body={"code": code})
            self.assertEqual(result, {"paired": True})
            cookie = headers["Set-Cookie"]
            self.assertIn("Secure; HttpOnly; SameSite=Strict", cookie)
            parsed = SimpleCookie(cookie)
            key = portal.update_pairing.COOKIE
            approved = {**tagged, "Cookie": key + "=" + parsed[key].value}
            self.assertNotIn(parsed[key].value, path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            denied("pair", body={"code": code})
            denied("session", headers={**approved, "Host": "other.example.ts.net"})
            token = call("session", headers=approved)[0]["update_token"]
            authorized = {**approved, "X-Conflux-Update-Token": token}
            self.assertTrue(call("check", headers=authorized, body={})[0]["can_apply"])
            denied("pair/code", headers=authorized, body={})
            denied("owner", headers=authorized, body={"login": "other@example.com"})
            private.return_value = False
            denied("check", headers=authorized, body={})
            private.return_value = True
            with mock.patch.object(portal, "UPDATE_SECRET", b"new-process"):
                self.assertNotEqual(call("session", headers=approved)[0]["update_token"], token)
            self.post("/api/updates/owner", {"login":"owner@example.com"})
            owner_token = call("session", headers=owner)[0]["update_token"]
            other_code = call("pair/code", headers={**owner, "X-Conflux-Update-Token": owner_token}, body={})[0]["code"]
            self.assertEqual(len(other_code), 32)
            self.post("/api/updates/pair/revoke", {})
            denied("session", headers=approved)
            denied("pair", body={"code": other_code})
            check.assert_called_once_with()

    def test_service_mirror_script_is_served_and_port_map_visible(self):
        _, html = self.get("/")
        for name in ("mirror-check", "mirror-install", "mirror-approve"):
            self.assertIn('id="' + name + '"', html)
        for port in ("8096", "5000", "4533", "8443", "8444", "8445"):
            self.assertIn(port, html)
        status, script = self.get("/service-setup.js")
        self.assertEqual(status, 200)
        self.assertIn("/api/services/install", script)

    def test_private_media_links_do_not_enable_remote_admin(self):
        links = {"url": None, "apps": {"jellyfin": "https://media.example.ts.net:8096/"}}
        route = self.base + "/api/services/links"
        remote_host = "portal.example.ts.net"
        with mock.patch.object(portal.tailscale_media, "portal_media_links", return_value=links) as discover:
            _, body = self.get("/api/services/links")
            self.assertEqual(json.loads(body), links)
            discover.assert_called_once_with(self.server.server_port, None)
            remote = Request(route, headers={"Host": remote_host})
            with urlopen(remote, timeout=3) as response:
                self.assertEqual(json.load(response), links)
                self.assertEqual(response.headers["Cache-Control"], "no-store")
            discover.assert_called_with(self.server.server_port, remote_host)
            external = Request(route, headers={"Host": "unrelated.example.invalid"})
            with self.assertRaises(HTTPError) as error:
                urlopen(external, timeout=3)
            self.assertEqual(error.exception.code, 403)

        for path in ("/api/services/install", "/api/services/tailscale/register"):
            remote = Request(self.base + path, data=b"{}", method="POST",
                             headers={"Host": remote_host, "Origin": "https://" + remote_host,
                                      "Content-Type": "application/json", "X-Conflux-Token": portal.TOKEN})
            with self.assertRaises(HTTPError) as error:
                urlopen(remote, timeout=3)
            self.assertEqual(error.exception.code, 403)

    def test_mirror_install_needs_authenticated_local_approval(self):
        unauthorized = Request(self.base + "/api/services/install",
                               data=b'{}', method="POST",
                               headers={"Content-Type": "application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(unauthorized, timeout=3)
        self.assertEqual(err.exception.code, 403)

        with mock.patch.object(portal.MEDIA_MIRROR, "issue_plan",
                               return_value={"ready": False, "checks": {}}):
            status, _ = self.post("/api/services/check", {})
        self.assertEqual(status, 200)
        request = {"plan_token": "bad", "explicit_confirmation": "not approved"}
        with mock.patch.object(portal, "confirm_mirror_install_on_host") as confirm:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/install", request)
            self.assertEqual(err.exception.code, 400)
            confirm.assert_not_called()

    def test_mirror_approval_dialog_cancellation_blocks_mutation(self):
        with mock.patch.object(portal.MEDIA_MIRROR, "issue_plan",
                               return_value={"ready": True, "plan_token": "test-plan"}):
            _, report = self.post("/api/services/check", {})
            self.assertEqual(report["plan_token"], "test-plan")
        with mock.patch.object(portal, "confirm_mirror_install_on_host",
                               return_value=False), \
             mock.patch.object(portal.MEDIA_MIRROR, "install") as install:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/install", {
                    "plan_token": "test-plan",
                    "explicit_confirmation": "INSTALL NEW BAZZITE MIRROR"
                })
            self.assertEqual(err.exception.code, 409)
            install.assert_not_called()

    def test_mirror_explicit_approval_calls_manager_without_real_install(self):
        result = {"all_started": True, "services": {}, "installed_files": []}
        with mock.patch.object(portal, "confirm_mirror_install_on_host",
                               return_value=True), \
             mock.patch.object(portal.MEDIA_MIRROR, "install",
                               return_value=result) as installer:
            status, data = self.post("/api/services/install", {
                "plan_token": "test-plan",
                "explicit_confirmation": "INSTALL NEW BAZZITE MIRROR"
            })
            self.assertEqual(status, 200)
            self.assertTrue(data["all_started"])
            installer.assert_called_once_with(
                "test-plan", "INSTALL NEW BAZZITE MIRROR")

    def test_optional_installation_routes_only_the_selected_app(self):
        with mock.patch.object(portal.MEDIA_ADDONS["immich"], "issue_plan",
                               return_value={"ready": True, "plan_token": "i"}) as check, \
             mock.patch.object(portal.MEDIA_ADDONS["searxng"], "install") as unrelated, \
             mock.patch.object(portal.MEDIA_ADDONS["immich"], "install",
                               return_value={"all_started": False}) as selected, \
             mock.patch.object(portal, "confirm_local_service", return_value=True):
            self.assertEqual(self.post("/api/services/addon/check", {"app":"immich"})[1]["plan_token"], "i")
            status, result = self.post("/api/services/addon/install", {
                "app":"immich", "plan_token":"i", "explicit_confirmation":"INSTALL SELECTED ADD-ON",
            })
        self.assertEqual(status, 200)
        self.assertFalse(result["all_started"])
        check.assert_called_once_with()
        selected.assert_called_once_with("i")
        unrelated.assert_not_called()

    def test_optional_install_needs_native_confirmation(self):
        with mock.patch.object(portal, "confirm_local_service", return_value=False), \
             mock.patch.object(portal.MEDIA_ADDONS["searxng"], "install") as app:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/addon/install", {
                    "app":"searxng", "plan_token":"s", "explicit_confirmation":"INSTALL SELECTED ADD-ON",
                })
            self.assertEqual(err.exception.code, 409)
            app.assert_not_called()

    def test_named_advertisement_requires_readiness_and_native_confirmation(self):
        with mock.patch.object(portal.tailscale_media,"issue_plan",
                               return_value={"ready":True, "plan_token":"t"}) as check, \
             mock.patch.object(portal.tailscale_media,"register",
                               return_value={"status":"pending_approval","registered":True}) as register, \
             mock.patch.object(portal, "confirm_local_service", return_value=True):
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/tailscale/check", {"app":"jellyfin"})
            self.assertEqual(err.exception.code,400)
            check.assert_not_called()
            self.post("/api/services/tailscale/check", {"app":"jellyfin", "setup_complete":True})
            status, result = self.post("/api/services/tailscale/register", {
                "plan_token":"t","setup_complete":True,"explicit_confirmation":"REGISTER PRIVATE SERVICE",
            })
        self.assertEqual(status,200)
        self.assertEqual(result["status"],"pending_approval")
        register.assert_called_once_with("t",setup_complete=True)

    def test_new_setup_routes_reject_remote_host_before_check_or_write(self):
        routes = ("/api/services/addon/check", "/api/services/addon/install",
                  "/api/services/tailscale/check", "/api/services/tailscale/register",
                  "/api/services/tailscale/connect", "/api/services/tailscale/disconnect", "/api/desktop/export")
        for route in routes:
            with self.subTest(route=route):
                request = Request(self.base + route, data=b"{}", method="POST", headers={
                    "Content-Type":"application/json", "X-Conflux-Token":portal.TOKEN,
                    "Origin":self.base, "Host":"portal.example.ts.net",
                })
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=3)
                self.assertEqual(error.exception.code,403)

    def test_auto_registry_needs_connection_and_does_not_leak_credentials(self):
        with mock.patch.object(portal.tailscale_media, "_host", return_value="example.ts.net"), \
             mock.patch.object(portal.tailscale_registry, "connect",
                               return_value={"connected":True}) as connect, \
             mock.patch.object(portal.tailscale_registry, "connected", side_effect=[False,True]), \
             mock.patch.object(portal, "confirm_local_service", return_value=True) as dialog, \
             mock.patch.object(portal.tailscale_media, "register",
                               return_value={"registered":True,"definition":"created"}) as action:
            _, connected = self.post("/api/services/tailscale/connect", {
                "tailnet":"TEST", "client_id":"test-client", "client_secret":"private-test-value",
            })
            self.assertEqual(connected, {"connected":True})
            connect.assert_called_once_with("TEST","test-client","private-test-value","example.ts.net")
            body = {"plan_token":"t","setup_complete":True,"create_entry":True,
                    "explicit_confirmation":"REGISTER PRIVATE SERVICE"}
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/tailscale/register", body)
            self.assertEqual(err.exception.code,409)
            dialog.assert_not_called()
            _, result = self.post("/api/services/tailscale/register", body)
        self.assertEqual(result["definition"],"created")
        action.assert_called_once_with("t", setup_complete=True, create_entry=True)

    def test_export_desktop_launcher_is_opt_in(self):
        with mock.patch.object(portal, "export_desktop_launcher", return_value="/checkout/Conflux Portal.desktop") as export:
            self.get("/")
            export.assert_not_called()
            status, result = self.post("/api/desktop/export", {})
        self.assertEqual(status, 200)
        self.assertEqual(result["desktop_entry"], "/checkout/Conflux Portal.desktop")
        export.assert_called_once_with()

    def test_existing_service_storage_preview_never_mutates(self):
        plan = {"will_change":True, "plan_token":"mock-token",
                "service":"jellyfin", "destination":"/media"}
        with mock.patch.object(portal.MEDIA_MOUNTS, "plan", return_value=plan) as method:
            status, data = self.post("/api/services/storage/plan", {
                "service":"jellyfin", "destination":"/media",
                "host_folder":"/run/media/architect/External/Videos"
            })
        self.assertEqual(status, 200)
        self.assertEqual(data["plan_token"], "mock-token")
        method.assert_called_once_with(
            "jellyfin", "/media", "/run/media/architect/External/Videos")

    def test_storage_apply_needs_approval_and_desktop_dialog(self):
        with mock.patch.object(portal.MEDIA_MOUNTS, "apply") as apply:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/storage/apply", {
                    "plan_token":"mock-token", "explicit_confirmation":"yes"
                })
            self.assertEqual(err.exception.code, 400)
            apply.assert_not_called()
        pending = {"info":{"service":"jellyfin","destination":"/media",
                           "new_host_folder":"/external/media"}}
        with mock.patch.dict(portal.MEDIA_MOUNTS.PLANS, {"mock-token":pending}, clear=True), \
             mock.patch.object(portal, "confirm_mirror_storage_on_host",
                               return_value=False), \
             mock.patch.object(portal.MEDIA_MOUNTS, "apply") as apply:
            with self.assertRaises(HTTPError) as err:
                self.post("/api/services/storage/apply", {
                    "plan_token":"mock-token",
                    "explicit_confirmation":"APPLY READ-ONLY MEDIA MOUNT"
                })
            self.assertEqual(err.exception.code, 409)
            apply.assert_not_called()

    def test_storage_approved_path_calls_reviewed_manager(self):
        pending = {"info":{"service":"navidrome","destination":"/music",
                           "new_host_folder":"/external/music"}}
        with mock.patch.dict(portal.MEDIA_MOUNTS.PLANS, {"mock-token":pending}, clear=True), \
             mock.patch.object(portal, "confirm_mirror_storage_on_host",
                               return_value=True) as confirm, \
             mock.patch.object(portal.MEDIA_MOUNTS, "apply",
                               return_value={"updated":True}) as apply:
            status, data = self.post("/api/services/storage/apply", {
                "plan_token":"mock-token",
                "explicit_confirmation":"APPLY READ-ONLY MEDIA MOUNT"
            })
            self.assertEqual(status, 200)
            self.assertTrue(data["updated"])
            confirm.assert_called_once_with("navidrome", "/music", "/external/music")
            apply.assert_called_once_with("mock-token")

    def test_storage_folder_picker_is_local_only_and_cancellable(self):
        with mock.patch.object(portal, "choose_mirror_media_folder",
                               return_value={"cancelled":True}):
            status, data = self.post("/api/services/storage/browse", {})
            self.assertEqual(status, 200)
            self.assertTrue(data["cancelled"])
        unauthorized = Request(self.base + "/api/services/storage/apply",
                               data=b'{}', method="POST",
                               headers={"Content-Type":"application/json"})
        with self.assertRaises(HTTPError) as err:
            urlopen(unauthorized, timeout=3)
        self.assertEqual(err.exception.code, 403)

    def test_discovery_room_and_private_operations(self):
        root = Path(self.tmp.name) / "project"
        root.mkdir()
        source = root / "asset.blend"
        source.write_bytes(b"original")
        db = Path(self.tmp.name) / "private-discovery" / "index.sqlite3"
        with mock.patch.object(portal.discovery_index, "default_db", return_value=db):
            _, html = self.get("/")
            self.assertIn('id="discovery"', html)
            self.assertEqual(self.get("/discovery.js")[0], 200)
            self.assertEqual(self.get("/discovery.css")[0], 200)
            self.assertEqual(self.post("/api/discovery/projects", {})[1], {"projects": []})
            self.assertFalse(db.exists())
            with mock.patch.object(portal.game_locator, "choose_folder", return_value=str(root)):
                self.assertEqual(self.post("/api/discovery/browse", {})[1]["folder"], str(root))
            self.assertFalse(db.exists())
            result = self.post("/api/discovery/scan", {"project":"Demo", "root":str(root)})[1]
            self.assertEqual(result["indexed"], 1)
            rows = self.post("/api/discovery/search", {"query":"blend"})[1]["files"]
            self.assertEqual(rows[0]["path"], "asset.blend")
            topology = self.post("/api/discovery/projects", {})[1]["projects"][0]["topology"]
            self.assertTrue(topology["complete"])
            self.assertEqual(topology["depth"], 0)
            self.assertEqual(self.post("/api/discovery/tree", {"project":"Demo"})[1]["entries"], [])
            folder = self.post("/api/discovery/folder", {"project":"Demo"})[1]
            self.assertEqual(folder["entries"][0]["name"], "asset.blend")
            with mock.patch.object(portal.discovery_index, "open_indexed", return_value={"requested":True}) as opener:
                self.assertTrue(self.post("/api/discovery/open", {"project":"Demo","path":"asset.blend"})[1]["requested"])
                opener.assert_called_once_with(db, "Demo", "asset.blend", reveal=False)
                self.post("/api/discovery/open", {"project":"Demo","path":"asset.blend","app":"blender"})
                opener.assert_called_with(db, "Demo", "asset.blend", reveal=False, app="blender")
            self.assertEqual(self.post("/api/discovery/set-file-association", {"suffix":".blend","app":"blender"})[1]["associations"], {".blend":"blender"})
            self.assertEqual(self.post("/api/discovery/file-associations", {})[1]["associations"], {".blend":"blender"})
            (root / "second.txt").touch()
            self.assertEqual(self.post("/api/discovery/refresh", {"project":"Demo"})[1]["indexed"], 2)
            self.assertFalse(self.post("/api/discovery/preferences", {})[1]["launch_refresh"])
            self.assertTrue(self.post("/api/discovery/set-preferences", {"launch_refresh":True})[1]["launch_refresh"])
            self.assertTrue(self.post("/api/discovery/associate", {"project":"Demo","app":"studio"})[1]["associated"])
            (root / "third.txt").touch()
            self.post("/api/discovery/scan-all", {})
            for _ in range(100):
                state = self.post("/api/discovery/scan-status", {})[1]
                if not state["running"]:
                    break
                threading.Event().wait(.02)
            self.assertFalse(state["running"])
            self.assertEqual(state["errors"], [])
            self.assertEqual(self.post("/api/discovery/projects", {})[1]["projects"][0]["indexed"], 3)
            self.assertEqual(self.post("/api/discovery/forget", {"project":"Demo"})[1]["removed_project_records"], 1)
            self.assertEqual(self.post("/api/discovery/search", {})[1]["files"], [])
            self.assertEqual(source.read_bytes(), b"original")
            self.assertTrue((root / "second.txt").exists())

    def test_discovery_rejects_unauthorized_requests(self):
        db = Path(self.tmp.name) / "private-discovery" / "index.sqlite3"
        valid = {"Content-Type":"application/json", "Origin":self.base, "X-Conflux-Token":portal.TOKEN}
        with mock.patch.object(portal.discovery_index, "default_db", return_value=db):
            for headers in ({}, {**valid, "Host":"evil.example"}, {**valid, "Origin":"http://evil.example"},
                            {**valid, "X-Conflux-Token":"wrong"}):
                request = Request(self.base + "/api/discovery/projects", data=b"{}", headers=headers, method="POST")
                with self.assertRaises(HTTPError) as err:
                    urlopen(request, timeout=3)
                self.assertEqual(err.exception.code, 403)
            with self.assertRaises(HTTPError) as err:
                self.get("/api/discovery/projects")
            self.assertEqual(err.exception.code, 404)
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(self.base + "/api/status", headers={"Host":"evil.example"}), timeout=3)
            self.assertEqual(err.exception.code, 403)
            self.assertFalse(db.exists())

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed; browser syntax check skipped")
    def test_javascript_syntax(self):
        for script_name in ("app.js", "readme.js", "music.js", "link_choice.js", "soundstage.js", "service_setup.js", "theme_studio.js", "portal_chat.js", "discovery.js"):
            script = Path(__file__).with_name(script_name)
            result = subprocess.run(["node", "--check", str(script)],
                                    text=True, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
