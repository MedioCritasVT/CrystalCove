#!/usr/bin/env python3
"""Conflux Portal: a Linux localhost-only launcher and project entrance."""
import json
import hmac
import shutil
import time
import webbrowser
import os
import secrets
import re
import subprocess
import sys
import tempfile
import threading
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import game_locator
import update_pairing
import discovery_index
import sqlite3
import music_library
from app_updater import UpdateManager, UpdateError
from theme_studio import ThemeStudio, StudioError
from portal_chat import ChatError, chat as assistant_chat, status as assistant_status
from portal_auth import AuthError, PortalConnections
from portal_prs import PullDesk, PullError
from portal_changes import ChatEdits, EditError
from portal_codex import CodexBridge, CodexError
from urllib.parse import parse_qs
from install_desktop_launcher import install_desktop_launcher, export_desktop_launcher

ROOT = Path(__file__).resolve().parent
# Bundled, reviewable local service installer: never fetched from the network.
SERVICE_BUNDLE = ROOT.parent / "platforms" / "bazzite-service-bundle"
if SERVICE_BUNDLE.is_dir():
    sys.path.insert(0, str(SERVICE_BUNDLE))
    import service_manager as MEDIA_MIRROR
    import media_mounts as MEDIA_MOUNTS
    import immich_setup
    import searxng_setup
    import tailscale_media
    import tailscale_registry
    MEDIA_ADDONS = {"immich": immich_setup, "searxng": searxng_setup}
else:
    MEDIA_MIRROR = None
    MEDIA_MOUNTS = None
    MEDIA_ADDONS = {}
    tailscale_media = None
    tailscale_registry = None
MIRROR_LOCK = threading.Lock()
DISCOVERY_LOCK = threading.Lock()
DISCOVERY_STATE_LOCK = threading.Lock()
DISCOVERY_STATE = {"running": False, "total": 0, "done": 0, "current": "", "errors": [], "finished": 0}


def discovery_status():
    with DISCOVERY_STATE_LOCK:
        return {**DISCOVERY_STATE, "errors": list(DISCOVERY_STATE["errors"])}


def start_discovery_refresh(db):
    """One bounded background batch; existing snapshots survive failures."""
    if not DISCOVERY_LOCK.acquire(blocking=False):
        raise discovery_index.DiscoveryError("Discovery is busy.")
    try:
        rows = discovery_index.projects(db) if os.path.lexists(db) else []
        with DISCOVERY_STATE_LOCK:
            DISCOVERY_STATE.update(running=True, total=len(rows), done=0, current="", errors=[])
        def worker():
            try:
                for row in rows:
                    name = row["name"]
                    with DISCOVERY_STATE_LOCK:
                        DISCOVERY_STATE["current"] = name
                    try:
                        discovery_index.scan(db, name, row["root"])
                    except (discovery_index.DiscoveryError, OSError, sqlite3.Error, ValueError, RuntimeError):
                        with DISCOVERY_STATE_LOCK:
                            DISCOVERY_STATE["errors"].append(name)
                    finally:
                        with DISCOVERY_STATE_LOCK:
                            DISCOVERY_STATE["done"] += 1
            finally:
                with DISCOVERY_STATE_LOCK:
                    DISCOVERY_STATE.update(running=False, current="", finished=DISCOVERY_STATE["finished"]+1)
                DISCOVERY_LOCK.release()
        threading.Thread(target=worker, daemon=True, name="discovery-refresh").start()
        return discovery_status()
    except BaseException:
        with DISCOVERY_STATE_LOCK:
            DISCOVERY_STATE.update(running=False, current="")
        DISCOVERY_LOCK.release()
        raise


def discovery_on_launch():
    try:
        db = discovery_index.default_db()
        if discovery_index.preferences(db)["launch_refresh"]:
            start_discovery_refresh(db)
    except (discovery_index.DiscoveryError, OSError, sqlite3.Error, ValueError, RuntimeError):
        print("Discovery launch refresh unavailable; existing index retained.", file=sys.stderr)

CONFIG = Path.home() / ".config" / "conflux-portal" / "apps.json"
TOKEN = secrets.token_urlsafe(24)
UPDATE_SECRET = secrets.token_bytes(32)
UPDATE_OWNER = CONFIG.with_name("tailscale-updates.json")
UPDATE_PAIRING = update_pairing.BrowserPairing(CONFIG.with_name("paired-update-browser.json"))
UPDATE_ROUTES = {"/api/updates/check", "/api/updates/apply", "/api/updates/relaunch"}
HOST = "127.0.0.1"
UPDATES = UpdateManager(ROOT.parents[1])
STUDIO = ThemeStudio(ROOT.parents[1])
CONNECTIONS = PortalConnections()
PULLS = PullDesk(STUDIO.repository, CONNECTIONS)
CHANGES = ChatEdits(ROOT.parents[1], CONNECTIONS, PULLS)
CODEX = CodexBridge(ROOT.parents[1])
SUGGESTIONS = set()
SUGGESTIONS_LOCK = threading.Lock()

CATALOG = (
    {"id": "conflux-game", "name": "Conflux Game",
     "state": "published", "download_url": "/downloads"},
    {"id": "conflux-atelier", "name": "Conflux Atelier",
     "state": "bundled", "open_url": "/apps/atelier"},
    {"id": "conflux-ledger", "name": "Conflux Ledger",
     "state": "bundled", "open_url": "/apps/ledger"},
)


def configured_apps():
    try:
        data = json.loads(CONFIG.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [a for a in data if isinstance(a, dict) and
                isinstance(a.get("id"), str) and
                isinstance(a.get("executable"), str)]
    except (OSError, ValueError):
        return []


def apps_public():
    game = next((a for a in configured_apps() if a["id"] == "conflux-game"), None)
    path = Path(game["executable"]).expanduser() if game else None
    ready = bool(path and path.is_file() and os.access(path, os.X_OK))
    output = []
    for entry in CATALOG:
        if entry["id"] == "conflux-game":
            output.append({**entry, "installed": ready,
                           "action": "launch" if ready else "download"})
        else:
            output.append({**entry, "installed": True, "action": "open"})
    return output


def register_game(path):
    if not game_locator.valid_launcher(path):
        raise game_locator.LocateError("The selected PlayConflux.sh is missing or not executable.")
    with SUGGESTIONS_LOCK:
        if path not in SUGGESTIONS:
            raise game_locator.LocateError("Choose and inspect this folder using the Portal first.")
        SUGGESTIONS.clear()
    # Preserve unrelated configuration; fail rather than overwrite invalid data.
    if CONFIG.exists():
        try:
            entries = json.loads(CONFIG.read_text(encoding="utf-8"))
            if not isinstance(entries, list):
                raise ValueError("Not an array")
        except (OSError, ValueError) as exc:
            raise game_locator.LocateError("Existing apps.json is invalid; back it up and correct it first.") from exc
    else:
        entries = []
    entries = [a for a in entries if not (isinstance(a, dict) and a.get("id") == "conflux-game")]
    entries.append({"id": "conflux-game", "name": "Conflux Game", "executable": path})
    CONFIG.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=CONFIG.parent, prefix=".apps-",
                                         suffix=".json", delete=False) as handle:
            temp_path = Path(handle.name)
            os.chmod(temp_path, 0o600)
            json.dump(entries, handle, indent=2)
        os.replace(temp_path, CONFIG)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def confirm_mirror_install_on_host():
    """Independent physical-desktop confirmation: no remote-only installs."""
    message = (
        "Create NEW, separate Jellyfin, Kavita and Navidrome services on this "
        "computer? This can download images and start containers. "
        "Existing media will NOT be copied, backed up or changed. "
        "Services will listen on localhost only."
    )
    return confirm_local_service(message)


def confirm_local_service(message):
    """Require the PC where Portal is running to approve service mutations."""
    program = shutil.which("kdialog")
    if program:
        cmd = [program, "--warningyesno", message, "--title", "Conflux service installer"]
    else:
        program = shutil.which("zenity")
        if not program:
            return False
        cmd = [program, "--question", "--title=Conflux service installer",
               "--text=" + message]
    try:
        return subprocess.run(cmd, capture_output=True, check=False,
                              timeout=90).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def confirm_mirror_storage_on_host(service, target, folder):
    """Explicit physical-desktop approval for a reviewed existing-service edit."""
    message = (
        f"Change ONLY the {service} media mount {target} to:\n{folder}\n\n"
        "The source must remain mounted. The selected service may restart. "
        "No media files, databases or application state will be moved or erased. "
        "The original Quadlet will be backed up. Proceed?"
    )
    program = shutil.which("kdialog")
    if program:
        cmd = [program, "--warningyesno", message, "--title",
               "Conflux existing media mount update"]
    else:
        program = shutil.which("zenity")
        if not program:
            return False
        cmd = [program, "--question", "--title=Conflux existing media mount update",
               "--text=" + message]
    try:
        return subprocess.run(cmd, capture_output=True, check=False, timeout=90).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def choose_mirror_media_folder():
    """Optional native folder picker; never creates or writes the selection."""
    if shutil.which("kdialog"):
        argv = ["kdialog", "--getexistingdirectory", str(Path.home()),
                "--title", "Choose a mounted external media folder"]
    elif shutil.which("zenity"):
        argv = ["zenity", "--file-selection", "--directory",
                "--title=Choose a mounted external media folder"]
    else:
        return {"cancelled": True, "detail": "No native picker; paste an absolute path from Dolphin."}
    try:
        result = subprocess.run(argv, capture_output=True, text=True,
                                timeout=100, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"cancelled": True}
    if result.returncode != 0:
        return {"cancelled": True}
    selected = result.stdout.strip()
    # Selection alone is not validation. The subsequent Plan operation
    # independently verifies a separate mounted filesystem.
    return {"cancelled": not bool(selected), "folder": selected}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload, *, cookie=None):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if cookie is not None:
            self.send_header("Set-Cookie", cookie)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_file(self, path, mime):
        try:
            body = path.read_bytes()
        except OSError:
            return self.respond(404, {"error": "file-not-found"})
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        if mime.startswith("text/html"):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline'; img-src 'self' data:; " +
                ("connect-src https://api.github.com https://codeload.github.com; " if path == ROOT / "apps" / "migration.html" else "connect-src 'self'; ") +
                "media-src 'self' https://github.com https://*.githubusercontent.com; "
                "base-uri 'none'; form-action 'none'")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def serve_music(self, path):
        """Serve only known, installed soundtrack MP3s with browser seeking."""
        asset = path
        size = asset.stat().st_size
        start, end, status = 0, size - 1, 200
        req = self.headers.get("Range")
        if req:
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", req.strip())
            if not match:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            start = int(match.group(1))
            end = int(match.group(2)) if match.group(2) else end
            if start >= size or end >= size or end < start:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.end_headers()
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "private, max-age=3600")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        try:
            with asset.open("rb") as source:
                source.seek(start)
                remaining = end - start + 1
                while remaining:
                    chunk = source.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        route = urlsplit(self.path).path
        if route in ("/", "/downloads", "/index.html"):
            return self.serve_file(ROOT / "index.html", "text/html; charset=utf-8")
        if route == "/technical-atlas.html":
            return self.serve_file(ROOT / "technical-atlas.html", "text/html; charset=utf-8")
        if route in ("/about-arch.html", "/philosophy.html"):
            return self.serve_file(ROOT.parents[1] / "docs" / route.lstrip("/"), "text/html; charset=utf-8")
        if route in ("/book-of-inquiry", "/book-of-inquiry.html"):
            return self.serve_file(ROOT.parents[1] / "docs" / "book-of-inquiry.html", "text/html; charset=utf-8")
        if route == "/familiars.css":
            return self.serve_file(ROOT / "familiars.css", "text/css; charset=utf-8")
        if route == "/theme_studio.css":
            return self.serve_file(ROOT / "theme_studio.css", "text/css; charset=utf-8")
        if route in ("/assistant", "/assistant/"):
            return self.serve_file(ROOT / "assistant.html", "text/html; charset=utf-8")
        if route == "/pull_desk.js":
            return self.serve_file(ROOT / "pull_desk.js", "text/javascript; charset=utf-8")
        if route == "/pull_desk.css":
            return self.serve_file(ROOT / "pull_desk.css", "text/css; charset=utf-8")
        if route == "/assistant_frame.js":
            return self.serve_file(ROOT / "assistant_frame.js", "text/javascript; charset=utf-8")
        if route == "/assistant_frame.css":
            return self.serve_file(ROOT / "assistant_frame.css", "text/css; charset=utf-8")
        # Small, pinned OFL typefaces bundled in the checkout; no Google
        # Fonts or network fetch at runtime. Only these names are served.
        font_assets = {
            "/fonts/Marcellus-Latin.woff2": "Marcellus-Latin.woff2",
            "/fonts/SourceSans3-Latin.woff2": "SourceSans3-Latin.woff2",
            "/fonts/JetBrainsMono-Latin.woff2": "JetBrainsMono-Latin.woff2",
        }
        if route in font_assets:
            return self.serve_file(ROOT / "fonts" / font_assets[route], "font/woff2")
        if route == "/portal_typography.css":
            return self.serve_file(ROOT / "portal_typography.css", "text/css; charset=utf-8")
        if route == "/portal_optical.css":
            return self.serve_file(ROOT / "portal_optical.css", "text/css; charset=utf-8")
        if route == "/portal_symbols.css":
            return self.serve_file(ROOT / "portal_symbols.css", "text/css; charset=utf-8")
        if route == "/portal_finish.css":
            return self.serve_file(ROOT / "portal_finish.css", "text/css; charset=utf-8")
        if route == "/portal_polish.css":
            return self.serve_file(ROOT / "portal_polish.css", "text/css; charset=utf-8")
        if route == "/portal_codex.css":
            return self.serve_file(ROOT / "portal_codex.css", "text/css; charset=utf-8")
        if route == "/portal_codex.js":
            return self.serve_file(ROOT / "portal_codex.js", "text/javascript; charset=utf-8")
        if route == "/portal_bridge.css":
            return self.serve_file(ROOT / "portal_bridge.css", "text/css; charset=utf-8")
        if route == "/portal_bridge.js":
            return self.serve_file(ROOT / "portal_bridge.js", "text/javascript; charset=utf-8")
        if route == "/portal_chat.css":
            return self.serve_file(ROOT / "portal_chat.css", "text/css; charset=utf-8")
        if route == "/portal_chat.js":
            return self.serve_file(ROOT / "portal_chat.js", "text/javascript; charset=utf-8")
        if route == "/theme_studio.js":
            return self.serve_file(ROOT / "theme_studio.js", "text/javascript; charset=utf-8")
        if route == "/soundstage.css":
            return self.serve_file(ROOT / "soundstage.css", "text/css; charset=utf-8")
        if route == "/soundstage.js":
            return self.serve_file(ROOT / "soundstage.js", "text/javascript; charset=utf-8")
        if route == "/video_tour.js":
            return self.serve_file(ROOT.parents[1] / "docs" / "video_tour.js", "text/javascript; charset=utf-8")
        if route == "/video-tour/catalog.json":
            return self.serve_file(ROOT.parent / "video-tour" / "catalog.json", "application/json; charset=utf-8")
        if route == "/discovery.js":
            return self.serve_file(ROOT / "discovery.js", "text/javascript; charset=utf-8")
        if route == "/discovery.css":
            return self.serve_file(ROOT / "discovery.css", "text/css; charset=utf-8")
        if route == "/app.js":
            return self.serve_file(ROOT / "app.js", "text/javascript; charset=utf-8")
        if route == "/node_atlas.js":
            return self.serve_file(ROOT / "node_atlas.js", "text/javascript; charset=utf-8")
        if route == "/node_atlas.css":
            return self.serve_file(ROOT / "node_atlas.css", "text/css; charset=utf-8")
        if route == "/workflow_instrument.js":
            return self.serve_file(ROOT / "workflow_instrument.js", "text/javascript; charset=utf-8")
        if route == "/workflow_instrument.css":
            return self.serve_file(ROOT / "workflow_instrument.css", "text/css; charset=utf-8")
        if route == "/readme.js":
            return self.serve_file(ROOT / "readme.js", "text/javascript; charset=utf-8")
        if route == "/link_choice.js":
            return self.serve_file(ROOT / "link_choice.js", "text/javascript; charset=utf-8")
        if route == "/project/README.md":
            # Bundled README reflects the *installed* checkout, including
            # content updated through the explicit Git updater.
            return self.serve_file(ROOT.parents[1] / "README.md",
                                   "text/markdown; charset=utf-8")
        if route == "/music.js":
            return self.serve_file(ROOT / "music.js", "text/javascript; charset=utf-8")
        if route == "/soundtrack/catalog.json":
            return self.serve_file(ROOT.parent / "soundtrack" / "catalog.json",
                                   "application/json; charset=utf-8")
        if route == "/api/music/library":
            return self.respond(200, music_library.library())
        if route.startswith("/music/audio/"):
            asset = music_library.local_asset(route[len("/music/audio/"):])
            return self.serve_music(asset) if asset else self.respond(404, {"error": "unknown-track"})
        if route == "/apps/migration":
            return self.serve_file(ROOT / "apps" / "migration.html", "text/html; charset=utf-8")
        if route in ("/apps/atelier", "/apps/ledger"):
            file = "atelier.html" if route == "/apps/atelier" else "ledger.html"
            return self.serve_file(ROOT / "apps" / file, "text/html; charset=utf-8")
        if route == "/api/services/links":
            host = self.headers.get("Host", "")
            if self.client_address[0] != "127.0.0.1":
                return self.respond(403, {"error": "Use Portal on its host or through its private Tailscale address."})
            local = (host == "127.0.0.1:" + str(self.server.server_port)
                     and "Tailscale-User-Login" not in self.headers
                     and "X-Forwarded-Host" not in self.headers)
            if not local and not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]{1,5})?", host):
                return self.respond(403, {"error": "This is not a configured private Tailscale Portal address."})
            links = (tailscale_media.portal_media_links(self.server.server_port, None if local else host)
                     if tailscale_media else {"url": None, "apps": {}})
            return self.respond(200, links)
        if route == "/api/services/directory":
            if (self.client_address[0] != "127.0.0.1" or
                    self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port) or
                    "Tailscale-User-Login" in self.headers or "X-Forwarded-Host" in self.headers):
                return self.respond(403, {"error": "Read the directory configuration on this computer."})
            url = tailscale_media.portal_directory_url(self.server.server_port) if tailscale_media else None
            return self.respond(200, {"url": url})
        if route == "/service-setup.js":
            return self.serve_file(ROOT / "service_setup.js",
                                   "text/javascript; charset=utf-8")
        if route in ("/auth/chatgpt/callback", "/auth/github/callback"):
            # Browser OAuth callback from the provider. State and nonce were
            # created only by an authorized POST from the locally served Portal.
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local OAuth callback only."})
            kind = "chatgpt" if route.startswith("/auth/chatgpt") else "github"
            try:
                CONNECTIONS.finish(kind, parse_qs(urlsplit(self.path).query,
                                                   keep_blank_values=True))
                success = True
                label = kind.title() + " connected. Return to the Portal assistant."
            except AuthError:
                success = False
                label = "Sign-in could not complete. Return to the Portal and retry."
            data = ("<!doctype html><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<title>Conflux connection</title>"
                    "<style>body{font:1.1rem system-ui;max-width:36rem;margin:12vh auto;"
                    "padding:2rem;background:#151b2a;color:#f5f2f6}"
                    "a{color:#9cdec0}</style><h1>Conflux Portal</h1><p>"
                    + label + "</p><p>You can close this tab.</p>").encode("utf-8")
            self.send_response(200 if success else 400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if route in ("/api/pulls/list", "/api/pulls/detail"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local PR desk only."})
            try:
                if route.endswith("/list"):
                    return self.respond(200, PULLS.list())
                num = parse_qs(urlsplit(self.path).query).get("number", [""])[0]
                return self.respond(200, PULLS.detail(num))
            except PullError as error:
                return self.respond(409, {"error": str(error)[:350]})
        if route in ("/api/codex/status", "/api/codex/events"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Codex is local desktop only."})
            try:
                if route.endswith("/status"):
                    return self.respond(200, CODEX.snapshot())
                query = parse_qs(urlsplit(self.path).query)
                since = int(query.get("since", ["0"])[0])
                return self.respond(200, CODEX.poll(since))
            except (CodexError, ValueError, TypeError) as error:
                return self.respond(400, {"error": str(error)[:250]})
        if route == "/api/changes/files":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local agent editing only."})
            return self.respond(200, {"files": CHANGES.files(), "scope": "reviewed CSS files"})
        if route == "/api/connections/status":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local connections only."})
            return self.respond(200, CONNECTIONS.status())
        if route == "/api/assistant/status":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use the local Portal to access the assistant."})
            return self.respond(200, assistant_status())
        if route == "/api/studio/status":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use the local Portal to inspect Studio."})
            return self.respond(200, STUDIO.status())
        if route == "/api/studio/theme":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use the local Portal to inspect themes."})
            try:
                slug = parse_qs(urlsplit(self.path).query).get("slug", [""])[0]
                return self.respond(200, STUDIO.inspect_theme(slug))
            except StudioError as error:
                return self.respond(404, {"error": str(error)[:400]})
        if route == "/api/updates/session":
            if self.is_local_update_client():
                return self.respond(200, {"login": self.update_owner() or ""})
            token = self.remote_update_token()
            if not token:
                return self.respond(403, {"error": "This browser is not approved for updates. Use Pair this browser below.",
                                          "pairing": True})
            session = {"update_token": token}
            if self.tailscale_owner():
                session["can_pair"] = True
            return self.respond(200, session)
        if route == "/api/status":
            if not self.is_local_update_client():
                return self.respond(403, {"error": "Local Portal only."})
            return self.respond(200, {
                "platform": sys.platform, "mode": "local-preview",
                "portal_root": str(ROOT),
                "vos": "not-connected", "apps": apps_public(),
                "picker_available": game_locator.picker_program() is not None,
                "launch_token": TOKEN,
            })
        return self.respond(404, {"error": "not-found"})

    def is_local_update_client(self):
        return (self.client_address[0] == HOST
                and self.headers.get_all("Host") == [f"{HOST}:{self.server.server_port}"]
                and not any(x in self.headers for x in
                            ("Tailscale-User-Login", "X-Forwarded-Host", "X-Forwarded-For")))

    def update_owner(self):
        try:
            with UPDATE_OWNER.open(encoding="utf-8") as saved:
                data = json.loads(saved.read(1024))
            login = data.get("login")
            return login if isinstance(login, str) else None
        except (OSError, ValueError, AttributeError):
            return None

    def set_update_owner(self, login):
        if not isinstance(login, str):
            return self.respond(400, {"error": "Enter the login shown in Tailscale, or choose Turn off."})
        login = login.strip().lower()
        if login and not re.fullmatch(r"[^\s@]+@[^\s@]+", login):
            return self.respond(400, {"error": "Enter your Tailscale account email."})
        if len(login) > 254:
            return self.respond(400, {"error": "That Tailscale login is too long."})
        try:
            if not login:
                UPDATE_OWNER.unlink(missing_ok=True)
            else:
                UPDATE_OWNER.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                fd, temp = tempfile.mkstemp(dir=UPDATE_OWNER.parent, prefix=".tailscale-updates.")
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as config:
                        json.dump({"login": login}, config, ensure_ascii=False)
                    os.replace(temp, UPDATE_OWNER)
                finally:
                    Path(temp).unlink(missing_ok=True)
        except OSError:
            return self.respond(409, {"error": "Couldn't save the Portal updater setting."})
        return self.respond(200, {"enabled": bool(login)})

    def tailscale_owner(self):
        logins = self.headers.get_all("Tailscale-User-Login") or []
        login = self.update_owner() if len(logins) == 1 else None
        return login if login and logins[0].lower() == login else None

    def private_update_host(self):
        hosts = self.headers.get_all("Host") or []
        if (self.client_address[0] != HOST or not tailscale_media or len(hosts) != 1
                or not re.fullmatch(r"[a-z0-9-]+\.[a-z0-9-]+\.ts\.net(?::[0-9]{1,5})?", hosts[0])):
            return None
        return hosts[0] if tailscale_media.private_portal_route(self.server.server_port, hosts[0]) else None

    def browser_update_cookie(self):
        cookies = self.headers.get_all("Cookie") or []
        try:
            item = SimpleCookie("; ".join(cookies)).get(update_pairing.COOKIE)
            return item.value if item else None
        except CookieError:
            return None

    def remote_update_token(self, *, owner_only=False):
        login = self.tailscale_owner()
        host = self.headers.get("Host", "")
        if login:
            principal = "owner:" + login
        else:
            cookie = self.browser_update_cookie()
            if owner_only or not UPDATE_PAIRING.verify(cookie, host):
                return None
            principal = "paired:" + cookie
        if not self.private_update_host():
            return None
        # Keep updater authorization separate from all other local Portal actions.
        value = (host + "\n" + principal).encode("utf-8")
        return hmac.new(UPDATE_SECRET, value, "sha256").hexdigest()

    def remote_update_authorized(self, *, owner_only=False):
        supplied = self.headers.get_all("X-Conflux-Update-Token") or []
        if (len(supplied) != 1 or not re.fullmatch(r"[a-f0-9]{64}", supplied[0])
                or self.headers.get_all("Origin") != ["https://" + self.headers.get("Host", "")]):
            return False
        expected = self.remote_update_token(owner_only=owner_only)
        return expected is not None and hmac.compare_digest(supplied[0], expected)

    def update_browser_pairing(self, route):
        if route == "/api/updates/pair":
            host = self.private_update_host()
            if not host or self.headers.get_all("Origin") != ["https://" + host]:
                return self.respond(403, {"error": "Pair through the host's private Tailscale Portal."})
            body = self.read_json()
            if body is None:
                return self.respond(400, {"error": "Enter the approval code."})
            try:
                cookie = UPDATE_PAIRING.redeem(body.get("code"), host)
            except OSError:
                return self.respond(409, {"error": "Could not save the browser approval."})
            if not cookie:
                return self.respond(403, {"error": "That code is incorrect, expired, or already used."})
            return self.respond(200, {"paired": True}, cookie=(
                f"{update_pairing.COOKIE}={cookie}; Max-Age={update_pairing.COOKIE_AGE}; "
                "Path=/; Secure; HttpOnly; SameSite=Strict"))
        if not ((self.is_local_update_client() and self.authorized())
                or self.remote_update_authorized(owner_only=True)):
            return self.respond(403, {"error": "Create or revoke a code from the host or a signed-in owner browser."})
        if self.read_json() != {}:
            return self.respond(400, {"error": "Expected an empty request."})
        if route == "/api/updates/pair/code":
            return self.respond(200, {"code": UPDATE_PAIRING.issue()})
        try:
            UPDATE_PAIRING.revoke()
        except OSError:
            return self.respond(409, {"error": "Could not revoke the browser approval."})
        return self.respond(200, {"revoked": True})

    def authorized(self):
        origin = self.headers.get("Origin", "")
        expected = "http://127.0.0.1:" + str(self.server.server_port)
        return origin == expected and self.headers.get("X-Conflux-Token") == TOKEN

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 1 <= length <= 8192:
                return None
            data = json.loads(self.rfile.read(length))
            return data if isinstance(data, dict) else None
        except (OSError, TypeError, ValueError):
            return None

    def discovery_request(self, route):
        """Private local operations; only indexed, explicit desktop handoffs."""
        expected = "127.0.0.1:" + str(self.server.server_port)
        if (self.client_address[0] != "127.0.0.1"
                or self.headers.get("Host") != expected or not self.authorized()):
            return self.respond(403, {"error": "Discovery is local only."})
        action = route.removeprefix("/api/discovery/")
        if action not in ("projects", "search", "browse", "scan", "refresh", "forget", "folder", "tree", "open", "reveal", "preferences", "set-preferences", "scan-all", "scan-status", "apps", "associate", "open-project", "file-associations", "set-file-association"):
            return self.respond(404, {"error": "not-found"})
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self.respond(400, {"error": "Expected JSON."})
        body = self.read_json()
        if body is None:
            return self.respond(400, {"error": "invalid-request"})
        # Serialize scans, refresh and forget so an in-flight scan cannot
        # silently restore a project that the user has just forgotten.
        db = discovery_index.default_db()
        if action == "scan-status":
            return self.respond(200, discovery_status())
        if action == "scan-all":
            try:
                return self.respond(200, start_discovery_refresh(db))
            except (discovery_index.DiscoveryError, OSError, sqlite3.Error, ValueError, RuntimeError):
                return self.respond(409, {"error": "Could not start refresh. Discovery may be busy."})
        # Read snapshots while the background batch scans. Mutations remain serialized.
        read_only = action in ("projects", "search", "folder", "tree", "preferences", "apps", "file-associations")
        if not read_only and not DISCOVERY_LOCK.acquire(blocking=False):
            return self.respond(409, {"error": "Discovery is busy. Try again after the current operation."})
        try:
            if action == "preferences":
                result = discovery_index.preferences(db)
            elif action == "set-preferences":
                result = discovery_index.set_preferences(db, body.get("launch_refresh"))
            elif action == "apps":
                result = {"apps": discovery_index.app_options(), "desktop_extensions": sorted(discovery_index.DESKTOP_SUFFIXES)}
            elif action == "file-associations":
                result = {"associations": discovery_index.file_associations(db)}
            elif action == "set-file-association":
                result = discovery_index.set_file_association(db, body.get("suffix"), body.get("app"))
            elif action == "associate":
                if not os.path.lexists(db):
                    raise discovery_index.DiscoveryError("No project index exists.")
                result = discovery_index.associate(db, body.get("project"), body.get("app"), body.get("directory", ""))
            elif action == "open-project":
                if not os.path.lexists(db):
                    raise discovery_index.DiscoveryError("No project index exists.")
                result = discovery_index.open_project(db, body.get("project"))
            elif action == "browse":
                folder = game_locator.choose_folder(title="Choose a project folder for Discovery")
                result = {"folder": folder, "cancelled": folder is None}
            elif action in ("projects", "search") and not os.path.lexists(db):
                # Viewing an empty room does not initialize storage.
                result = {"projects" if action == "projects" else "files": []}
            elif action == "projects":
                result = {"projects": discovery_index.projects(db)}
            elif action == "search":
                offset = body.get("offset", 0)
                rows = discovery_index.search(db, body.get("query", ""), body.get("project"), limit=26, offset=offset)
                result = {"files": rows[:25], "more": len(rows) > 25}
            elif action in ("folder", "tree", "open", "reveal"):
                if not os.path.lexists(db):
                    raise discovery_index.DiscoveryError("No project index exists.")
                if action in ("folder", "tree"):
                    reader = discovery_index.tree_page if action == "tree" else discovery_index.folder_page
                    result = reader(db, body.get("project"), body.get("directory", ""), body.get("offset", 0))
                else:
                    kwargs = {"reveal": action == "reveal"}
                    if "app" in body:
                        kwargs["app"] = body["app"]
                    result = discovery_index.open_indexed(db, body.get("project"), body.get("path"), **kwargs)
            elif action == "scan":
                root = body.get("root")
                if not isinstance(root, str) or not root.strip() or len(root) > 4096:
                    raise discovery_index.DiscoveryError("Choose an explicit project folder.")
                result = discovery_index.scan(db, body.get("project"), root)
            elif action == "refresh":
                name = discovery_index.project_name(body.get("project"))
                rows = discovery_index.projects(db) if os.path.lexists(db) else []
                found = next((row for row in rows if row["name"] == name), None)
                if found is None:
                    raise discovery_index.DiscoveryError("Project is not registered.")
                result = discovery_index.scan(db, name, found["root"])
            else:
                name = discovery_index.project_name(body.get("project"))
                result = discovery_index.forget(db, name) if os.path.lexists(db) else {"removed_project_records": 0}
            return self.respond(200, result)
        except (discovery_index.DiscoveryError, game_locator.LocateError) as exc:
            return self.respond(400, {"error": str(exc)[:350]})
        except (OSError, sqlite3.Error, ValueError, RuntimeError, TypeError):
            return self.respond(400, {"error": "Discovery could not complete the operation. Check folder availability and private index permissions. Existing successful snapshots are retained on scan failure."})
        finally:
            if not read_only:
                DISCOVERY_LOCK.release()

    def do_POST(self):
        route = urlsplit(self.path).path
        if route in {"/api/updates/pair", "/api/updates/pair/code", "/api/updates/pair/revoke"}:
            return self.update_browser_pairing(route)
        if route.startswith("/api/discovery/"):
            return self.discovery_request(route)
        if route not in ("/api/music/install", "/api/music/install-public", "/api/launch", "/api/game/browse",
                         "/api/game/find", "/api/game/register",
                         "/api/updates/check", "/api/updates/apply",
                         "/api/updates/relaunch", "/api/updates/owner", "/api/desktop/install", "/api/desktop/export",
                         "/api/services/check", "/api/services/install",
                         "/api/services/addon/check", "/api/services/addon/install",
                         "/api/services/tailscale/check", "/api/services/tailscale/register",
                         "/api/services/tailscale/connect", "/api/services/tailscale/disconnect",
                         "/api/services/storage/plan", "/api/services/storage/apply",
                         "/api/services/storage/browse",
                         "/api/studio/propose", "/api/studio/publish",
                         "/api/studio/preview", "/api/studio/main",
                         "/api/assistant/chat",
                         "/api/connections/start", "/api/connections/sign-out",
                         "/api/pulls/merge", "/api/changes/propose", "/api/changes/publish",
                         "/api/codex/start", "/api/codex/login", "/api/codex/message",
                         "/api/codex/new", "/api/codex/edits", "/api/codex/approval",
                         "/api/codex/interrupt", "/api/codex/stop"):
            return self.respond(404, {"error": "not-found"})
        if not (self.authorized() or
                (route in UPDATE_ROUTES and self.remote_update_authorized())):
            return self.respond(403, {"error": "forbidden"})
        if route == "/api/music/install-public":
            # Explicitly authenticated user gesture. The backend selects one
            # known GitHub Release asset; caller cannot supply arbitrary URLs.
            if self.headers.get("Content-Length") not in (None, "", "0"):
                return self.respond(400, {"error": "No request body expected."})
            try:
                return self.respond(200, music_library.install_from_public_release())
            except music_library.MusicError as exc:
                return self.respond(400, {"error": str(exc)})
            except (OSError, ValueError):
                return self.respond(400, {"error": "Could not install soundtrack into local music storage."})
        if route == "/api/music/install":
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 1 <= size <= music_library.MAX_ZIP_BYTES:
                    return self.respond(413, {"error": "The soundtrack ZIP must be smaller than 70 MB."})
                payload = self.rfile.read(size)
                return self.respond(200, music_library.install_release_zip(payload))
            except music_library.MusicError as exc:
                return self.respond(400, {"error": str(exc)})
            except (OSError, ValueError):
                return self.respond(400, {"error": "Could not install soundtrack ZIP."})
        body = self.read_json()
        if body is None:
            return self.respond(400, {"error": "invalid-request"})
        if route.startswith("/api/codex/"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Codex only runs on the local desktop."})
            try:
                if route.endswith("/start"):
                    result = CODEX.start(resume=body.get("resume"))
                elif route.endswith("/login"):
                    result = CODEX.login()
                elif route.endswith("/message"):
                    result = CODEX.send(body.get("message"))
                elif route.endswith("/new"):
                    result = CODEX.start_thread()
                elif route.endswith("/edits"):
                    result = CODEX.edits(body.get("enabled"))
                elif route.endswith("/approval"):
                    result = CODEX.decide(body.get("request_id"), body.get("decision"))
                elif route.endswith("/interrupt"):
                    result = CODEX.interrupt()
                elif route.endswith("/stop"):
                    result = CODEX.stop()
                else:
                    return self.respond(404, {"error": "not-found"})
                return self.respond(200, result)
            except CodexError as error:
                return self.respond(409, {"error": str(error)[:350]})
        if route in ("/api/changes/propose", "/api/changes/publish"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local agent editing only."})
            try:
                if route.endswith("/propose"):
                    return self.respond(200, CHANGES.propose(body))
                return self.respond(200, CHANGES.publish(body))
            except EditError as error:
                return self.respond(409, {"error": str(error)[:380]})
        if route == "/api/pulls/merge":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local PR merge only."})
            try:
                return self.respond(200, PULLS.merge(body))
            except PullError as error:
                return self.respond(409, {"error": str(error)[:350]})
        if route in ("/api/connections/start", "/api/connections/sign-out"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Local account connection only."})
            try:
                kind = body.get("provider")
                if route.endswith("/start"):
                    callback = "http://127.0.0.1:" + str(self.server.server_port) + "/auth/" + str(kind) + "/callback"
                    return self.respond(200, CONNECTIONS.start(kind, callback))
                return self.respond(200, CONNECTIONS.sign_out(kind))
            except AuthError as error:
                return self.respond(409, {"error": str(error)[:300]})
        if route == "/api/assistant/chat":
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use the local Portal to chat."})
            try:
                return self.respond(200, assistant_chat(body, connections=CONNECTIONS))
            except ChatError as error:
                return self.respond(400, {"error": str(error)[:400]})
        if route.startswith("/api/studio/"):
            # Studio never permits remote/Tailscale callers to mutate local Git.
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use 127.0.0.1 to manage your Studio."})
            try:
                if route == "/api/studio/propose":
                    return self.respond(200, STUDIO.propose(body))
                if route == "/api/studio/publish":
                    return self.respond(200, STUDIO.publish(body))
                if route == "/api/studio/preview":
                    result = STUDIO.preview(body)
                else:
                    result = STUDIO.return_to_main(body)
                UPDATES.pending = None
                UPDATES.restart_needed = True
                return self.respond(200, result)
            except StudioError as error:
                return self.respond(409, {"error": str(error)[:400]})
        if route in ("/api/services/addon/check", "/api/services/addon/install",
                     "/api/services/tailscale/check", "/api/services/tailscale/register",
                     "/api/services/tailscale/connect", "/api/services/tailscale/disconnect"):
            expected = "127.0.0.1:" + str(self.server.server_port)
            if self.client_address[0] != "127.0.0.1" or self.headers.get("Host") != expected:
                return self.respond(403, {"error": "Open Portal on this computer at 127.0.0.1 to manage services."})
            if not MIRROR_LOCK.acquire(blocking=False):
                return self.respond(409, {"error": "Another service action is running."})
            try:
                if route.startswith("/api/services/tailscale/"):
                    if tailscale_media is None:
                        return self.respond(501, {"error": "Named service setup is unavailable."})
                    if route.endswith("/connect"):
                        return self.respond(200, tailscale_registry.connect(
                            body.get("tailnet"), body.get("client_id"), body.get("client_secret"),
                            tailscale_media._host()))
                    if route.endswith("/disconnect"):
                        return self.respond(200, tailscale_registry.disconnect())
                    if body.get("setup_complete") is not True:
                        return self.respond(400, {"error": "Finish local app setup before advertising a private link."})
                    if route.endswith("/check"):
                        return self.respond(200, tailscale_media.issue_plan(body.get("app")))
                    token = body.get("plan_token")
                    if not isinstance(token, str) or body.get("explicit_confirmation") != "REGISTER PRIVATE SERVICE":
                        return self.respond(400, {"error": "Review the named service and approve registration first."})
                    create_entry = body.get("create_entry") is True
                    if create_entry and not tailscale_registry.connected(tailscale_media._host()):
                        return self.respond(409, {"error": "Open Connect Tailscale Services and authorize Portal once."})
                    intent = ("Create the selected Tailscale Services dashboard entry if needed and advertise this computer? "
                              if create_entry else "Advertise the reviewed app as a private named Tailscale Service? ")
                    if not confirm_local_service(
                        intent + "The app must already be set up locally. "
                        "This does not make it public or change access rules."
                    ):
                        return self.respond(409, {"error": "Private service registration was cancelled."})
                    if create_entry:
                        return self.respond(200, tailscale_media.register(token, setup_complete=True, create_entry=True))
                    return self.respond(200, tailscale_media.register(token, setup_complete=True))
                name = body.get("app")
                addon = MEDIA_ADDONS.get(name) if isinstance(name, str) else None
                if addon is None:
                    return self.respond(400, {"error": "Choose Immich or SearXNG."})
                if route.endswith("/check"):
                    return self.respond(200, addon.issue_plan())
                token = body.get("plan_token")
                if not isinstance(token, str) or body.get("explicit_confirmation") != "INSTALL SELECTED ADD-ON":
                    return self.respond(400, {"error": "Review the prerequisites and approve a fresh install first."})
                label = {"immich": "Immich", "searxng": "SearXNG"}[name]
                if not confirm_local_service(
                    "Download and start a new " + label + " instance on this computer? "
                    "Existing media and services are not imported or changed. "
                    "The app initially listens on localhost only."
                ):
                    return self.respond(409, {"error": "The optional installation was cancelled."})
                return self.respond(200, addon.install(token))
            except (ValueError, RuntimeError, OSError) as error:
                return self.respond(409, {"error": str(error)[:450]})
            finally:
                MIRROR_LOCK.release()
        # Privileged service changes are desktop-local; the remote Tailscale
        # website may be viewed but cannot run host installer actions.
        if route in ("/api/services/check", "/api/services/install",
                      "/api/services/storage/plan", "/api/services/storage/apply",
                         "/api/services/storage/browse"):
            if self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port):
                return self.respond(403, {"error": "Use the local Portal at 127.0.0.1 to manage services."})
            if MEDIA_MIRROR is None:
                return self.respond(501, {"error": "Media bundle missing from this Portal checkout."})
            if not MIRROR_LOCK.acquire(blocking=False):
                return self.respond(409, {"error": "A service check or installation is already running."})
            try:
                if route == "/api/services/check":
                    return self.respond(200, MEDIA_MIRROR.issue_plan())
                if route == "/api/services/storage/browse":
                    return self.respond(200, choose_mirror_media_folder())
                if route == "/api/services/storage/plan":
                    if MEDIA_MOUNTS is None:
                        return self.respond(501, {"error": "Storage manager unavailable."})
                    return self.respond(200, MEDIA_MOUNTS.plan(
                        body.get("service"), body.get("destination"),
                        body.get("host_folder")))
                if route == "/api/services/storage/apply":
                    if MEDIA_MOUNTS is None:
                        return self.respond(501, {"error": "Storage manager unavailable."})
                    token = body.get("plan_token")
                    if (not isinstance(token, str)
                            or body.get("explicit_confirmation") != "APPLY READ-ONLY MEDIA MOUNT"):
                        return self.respond(400, {"error": "Review a current storage plan and approve it."})
                    pending = MEDIA_MOUNTS.PLANS.get(token)
                    if not pending:
                        return self.respond(409, {"error": "Storage plan missing or expired; inspect again."})
                    info = pending["info"]
                    if not confirm_mirror_storage_on_host(
                            info["service"], info["destination"], info["new_host_folder"]):
                        return self.respond(409, {"error": "Physical-desktop approval was declined."})
                    return self.respond(200, MEDIA_MOUNTS.apply(token))
                # A direct install call without a fresh token and explicit
                # user approval cannot proceed. Local dialog is an additional
                # safeguard against remote/proxied manipulation.
                plan_token = body.get("plan_token")
                confirmation = body.get("explicit_confirmation")
                if not isinstance(plan_token, str) or not isinstance(confirmation, str):
                    return self.respond(400, {"error": "A fresh plan and explicit confirmation are required."})
                if confirmation != "INSTALL NEW BAZZITE MIRROR":
                    return self.respond(400, {"error": "Confirmation was not accepted."})
                if not confirm_mirror_install_on_host():
                    return self.respond(409, {"error": "Installation was cancelled or no local confirmation dialog is available."})
                return self.respond(200, MEDIA_MIRROR.install(plan_token, confirmation))
            except (ValueError, RuntimeError, OSError) as error:
                return self.respond(409, {"error": str(error)[:400]})
            finally:
                MIRROR_LOCK.release()
        try:
            if route == "/api/updates/owner":
                if not self.is_local_update_client():
                    return self.respond(403, {"error": "Enable or disable remote updates on the host's local Portal."})
                return self.set_update_owner(body.get("login"))
            if route == "/api/updates/check":
                return self.respond(200, UPDATES.check())
            if route == "/api/updates/apply":
                return self.respond(200, UPDATES.apply())
            if route == "/api/desktop/install":
                entry = install_desktop_launcher()
                return self.respond(200, {"installed": True,
                                          "desktop_entry": entry})
            if route == "/api/desktop/export":
                if (self.client_address[0] != "127.0.0.1"
                        or self.headers.get("Host") != "127.0.0.1:" + str(self.server.server_port)):
                    return self.respond(403, {"error": "Export the launcher from your local Portal."})
                try:
                    return self.respond(200, {"desktop_entry": export_desktop_launcher()})
                except (ValueError, OSError) as error:
                    return self.respond(409, {"error": str(error)[:300]})
            if route == "/api/updates/relaunch":
                if not UPDATES.restart_needed:
                    return self.respond(409, {"error": "Apply an update before relaunching."})
                # Spawn the newly checked-out Portal, which waits for this
                # server to release the stable port. Never execute a shell.
                state = Path.home() / ".local" / "state" / "conflux-portal"
                state.mkdir(parents=True, exist_ok=True)
                with (state / "portal.log").open("a", encoding="utf-8") as log:
                    child = subprocess.Popen(
                        [sys.executable, str(ROOT / "portal.py"), "--handoff"],
                        cwd=str(ROOT), start_new_session=True,
                        stdin=subprocess.DEVNULL, stdout=log,
                        stderr=subprocess.STDOUT, close_fds=True)
                self.respond(200, {"relaunching": True, "pid": child.pid})
                def stop_old_server():
                    time.sleep(0.2)
                    self.server.shutdown()
                threading.Thread(target=stop_old_server, daemon=True).start()
                return
            if route == "/api/game/browse":
                directory = game_locator.choose_folder()
                if directory is None:
                    return self.respond(200, {"cancelled": True})
                result = game_locator.scan_folder(directory)
                with SUGGESTIONS_LOCK:
                    SUGGESTIONS.clear()
                    SUGGESTIONS.update(c["path"] for c in result["candidates"] if c["ready"])
                return self.respond(200, result)
            if route == "/api/game/find":
                result = game_locator.scan_folder(body.get("directory"))
                with SUGGESTIONS_LOCK:
                    SUGGESTIONS.clear()
                    SUGGESTIONS.update(c["path"] for c in result["candidates"] if c["ready"])
                return self.respond(200, result)
            if route == "/api/game/register":
                path = body.get("path")
                if not isinstance(path, str):
                    return self.respond(400, {"error": "Choose a valid game path."})
                register_game(path)
                return self.respond(200, {"registered": True, "apps": apps_public()})
            if body.get("id") != "conflux-game":
                return self.respond(404, {"error": "game-not-configured"})
            games = [a for a in configured_apps() if a.get("id") == "conflux-game"]
            if len(games) != 1:
                return self.respond(404, {"error": "game-not-configured"})
            path = Path(games[0]["executable"]).expanduser().resolve(strict=True)
            if not path.is_file() or not os.access(path, os.X_OK):
                return self.respond(409, {"error": "game-unavailable"})
            subprocess.Popen([str(path)], cwd=str(path.parent), start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, close_fds=True)
            return self.respond(200, {"started": True, "id": "conflux-game"})
        except UpdateError as exc:
            return self.respond(409, {"error": str(exc)})
        except game_locator.LocateError as exc:
            return self.respond(400, {"error": str(exc)})
        except (OSError, ValueError, RuntimeError):
            return self.respond(400, {"error": "request-failed"})

    def log_message(self, fmt, *args):
        # OAuth callbacks carry one-time codes; never print query strings.
        if self.path.startswith("/auth/"):
            print("Conflux OAuth callback handled", file=sys.stderr)
        else:
            print(fmt % args, file=sys.stderr)


if __name__ == "__main__":
    if not sys.platform.startswith("linux"):
        raise SystemExit("This Portal preview supports Linux only.")
    try:
        port = int(os.environ.get("CONFLUX_PORTAL_PORT", "8765"))
        if not 1024 <= port <= 65535:
            raise ValueError("port out of range")
    except ValueError:
        raise SystemExit("CONFLUX_PORTAL_PORT must be 1024–65535.")
    handoff = "--handoff" in sys.argv[1:]
    if handoff:
        deadline = time.monotonic() + 35
        while True:
            try:
                server = ThreadingHTTPServer((HOST, port), Handler)
                break
            except OSError as exc:
                if time.monotonic() >= deadline:
                    raise SystemExit("Relaunch failed to bind port %d: %s" % (port, exc))
                time.sleep(0.25)
    else:
        try:
            server = ThreadingHTTPServer((HOST, port), Handler)
        except OSError as exc:
            raise SystemExit("Could not bind Portal to 127.0.0.1:%d: %s" % (port, exc))
    threading.Thread(target=discovery_on_launch, daemon=True, name="discovery-launch-check").start()
    if "--open-browser" in sys.argv[1:]:
        webbrowser.open("http://127.0.0.1:%d" % port)
    print("Conflux Portal: http://127.0.0.1:%d" % server.server_port, flush=True)
    print("Ctrl+C to stop; browser storage uses this exact port.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        # The optional Codex child must not outlive the Portal process.
        CODEX.stop()
        server.server_close()
