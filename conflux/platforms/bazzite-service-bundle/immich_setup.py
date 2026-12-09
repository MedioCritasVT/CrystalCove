"""Optional local Immich installation using pinned upstream Docker Compose assets."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import secrets
import shutil
import socket
import stat
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

import service_manager

RELEASE = "v3.4.2"
RELEASE_URL = f"https://github.com/immich-app/immich/releases/download/{RELEASE}/"
ASSETS = {
    "docker-compose.yml": "1455e3f474687cb96ecb2eab23a0a7268ac5515b094022c66f3902ceb7f0a564",
    "example.env": "dda820cecbcf5fd5d6afecc54107bbd3c973088c631d380dfc83e9f0f2c6b210",
}
ASSET_HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
ROOT = Path.home() / ".local" / "share" / "conflux-media-extras" / "immich"
PROJECT = "conflux-immich"
PORT = 2283
LOCAL_URL = f"http://127.0.0.1:{PORT}/"
MIN_FREE_BYTES = 10 * 1024 ** 3  # Conflux's fresh-stack floor, not a library capacity estimate.
SERVICES = {"immich-server", "immich-machine-learning", "redis", "database"}
NAMES = {"immich_server", "immich_machine_learning", "immich_redis", "immich_postgres"}
LOCAL_FS = {"ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "bcachefs"}
X86_V2 = {"pni", "ssse3", "sse4_1", "sse4_2", "popcnt", "cx16", "lahf_lm"}
REQUIREMENTS = [
    "A working local Docker Engine 28+ and the Docker Compose plugin (docker compose), not a Podman alias.",
    "6 GB RAM, two CPU cores on ARM64 or x86-64-v2, and a local Linux filesystem with at least 10 GiB free for this new stack. Photos and thumbnails take additional space.",
    "Starts Immich Server, Machine Learning, Valkey and PostgreSQL on a separate project. Only the web app is published, to localhost on port 2283.",
    "Creates an empty library and separate private app state. No existing library is copied, no remote route is created, and host packages are never installed here.",
]
_plans: dict[str, tuple[float, str]] = {}


def _docker_sockets():
    roots = (Path("/run/user") / str(os.getuid()) / "docker.sock", Path("/run/docker.sock"))
    for path in roots:
        try:
            if stat.S_ISSOCK(path.stat().st_mode):
                yield "unix://" + str(path)
        except OSError:
            continue


def _docker(socket_url, args, *, timeout=12, cwd=None):
    # Never select a user's remote context, inherit Compose overrides, or expose
    # credentials from Compose diagnostics. The subprocess uses a fixed local socket.
    permitted = ("PATH", "HOME", "XDG_RUNTIME_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
                 "LANG", "LC_ALL")
    env = {name: os.environ[name] for name in permitted if name in os.environ}
    try:
        result = subprocess.run(["docker", "--host", socket_url, *args], cwd=cwd, env=env,
                                capture_output=True, text=True, check=False, timeout=timeout)
        return result.returncode == 0, result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return False, ""


def _has_cpu():
    machine = platform.machine().lower()
    count = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 0
    if count < 2:
        return False
    if machine in {"aarch64", "arm64"}:
        return True
    if machine not in {"x86_64", "amd64"}:
        return False
    try:
        flags = [set(line.partition(":")[2].split())
                 for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("flags")]
        return bool(flags) and all(X86_V2 <= cpu for cpu in flags)
    except (OSError, UnicodeError):
        return False


def _has_memory():
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") >= 6_000_000_000
    except (OSError, ValueError):
        return False


def _path_checks():
    # Refuse redirects into an existing installation or an unexpected symlink.
    home = Path.home()
    try:
        ancestor = ROOT
        while ancestor != home:
            if ancestor == ancestor.parent or ancestor.is_symlink():
                return False, False, False
            ancestor = ancestor.parent
        fresh = not os.path.lexists(ROOT)
        ancestor = ROOT.parent
        while not ancestor.is_dir() and ancestor != home:
            if os.path.lexists(ancestor):
                return False, False, False
            ancestor = ancestor.parent
        query = subprocess.run(["findmnt", "-n", "-o", "FSTYPE", "--target", str(ancestor)],
                               capture_output=True, text=True, check=False, timeout=5)
        local = query.returncode == 0 and query.stdout.strip() in LOCAL_FS
        free = shutil.disk_usage(ancestor).free >= MIN_FREE_BYTES
        return fresh, local, free
    except (OSError, subprocess.TimeoutExpired):
        return False, False, False


def _docker_is_clear(socket_url):
    for resource, args in (
        ("containers", ["ps", "-a", "--format", '{{.Names}}|{{.Label "com.docker.compose.project"}}']),
        ("volumes", ["volume", "ls", "--format", "{{.Name}}"]),
        ("networks", ["network", "ls", "--format", "{{.Name}}"]),
    ):
        ok, listing = _docker(socket_url, args)
        if not ok:
            return False
        for line in listing.splitlines():
            name, _, label = line.partition("|")
            if (name.startswith(PROJECT + "_") or name.startswith(PROJECT + "-")
                    or label == PROJECT or (resource == "containers" and name in NAMES)):
                return False
    return True


def _probe():
    distro = service_manager.read_os_release()
    supported = (service_manager.on_bazzite(distro) or
                 distro.get("ID", "").lower() == "cachyos")
    regular = os.geteuid() != 0
    native_dialog = bool(shutil.which("kdialog") or shutil.which("zenity"))
    fresh, local_disk, disk_space = _path_checks()
    checks = {
        "supported_linux_host": supported,
        "regular_user": regular,
        "native_desktop_confirmation": native_dialog,
        "minimum_ram": _has_memory(),
        "supported_cpu": _has_cpu(),
        "fresh_state_directory": fresh,
        "local_database_filesystem": local_disk,
        "minimum_free_home_space": disk_space,
        "local_port_2283_free": service_manager.port_free(PORT),
        "local_docker_engine": False,
        "docker_loopback_safe": False,
        "docker_compose_plugin": False,
        "no_docker_project_or_name_collisions": False,
    }
    selected = None
    if supported and regular and shutil.which("docker"):
        for candidate in _docker_sockets():
            ok, components = _docker(candidate, ["version", "--format", "{{json .Server.Components}}"])
            if not ok:
                continue
            try:
                details = json.loads(components)
                engine = next((row for row in details
                               if isinstance(row, dict) and row.get("Name") == "Engine"), None)
            except (ValueError, TypeError):
                engine = None
            if not engine:
                continue
            checks["local_docker_engine"] = True
            major = str(engine.get("Version", "")).partition(".")[0]
            # Older engines may leak localhost-published ports to same-L2 peers.
            checks["docker_loopback_safe"] = major.isdecimal() and int(major) >= 28
            ok, version = _docker(candidate, ["compose", "version", "--short"])
            checks["docker_compose_plugin"] = bool(ok and version)
            checks["no_docker_project_or_name_collisions"] = _docker_is_clear(candidate)
            selected = candidate
            break  # Never fail over to a different engine to dodge collisions.
    setup_commands = []
    if distro.get("ID", "").lower() == "cachyos" and (
            not checks["local_docker_engine"] or not checks["docker_compose_plugin"]
            or not checks["docker_loopback_safe"]):
        setup_commands.append({
            "label": "Install or update Docker and Compose on CachyOS. Review the full package transaction before confirming.",
            "command": "sudo pacman -Syu --needed docker docker-compose",
        })
        if not checks["local_docker_engine"]:
            setup_commands.extend([
                {"label": "Start the system Docker service if you are not using rootless Docker.",
                 "command": "sudo systemctl enable --now docker"},
                {"label": "Only if local Docker reports permission denied: this grants administrator-equivalent Docker access. Then log out and back in.",
                 "command": 'sudo usermod -aG docker "$USER"'},
            ])
    return {
        "host": distro.get("PRETTY_NAME", distro.get("ID", "unknown")),
        "checks": checks,
        "setup_commands": setup_commands,
        "ready": all(checks.values()),
        "requirements": list(REQUIREMENTS),
        "release": RELEASE,
        "local_url": LOCAL_URL,
    }, selected


def issue_plan():
    report, engine = _probe()
    _plans.clear()
    if report["ready"]:
        token = secrets.token_urlsafe(24)
        _plans[token] = (time.monotonic()+300, engine)
        report["plan_token"] = token
    return report


def plan_is_current(token):
    plan = _plans.get(token) if isinstance(token, str) else None
    return bool(plan and plan[0] >= time.monotonic())


class _ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if url.scheme != "https" or url.hostname not in ASSET_HOSTS:
            raise RuntimeError("Unexpected redirect fetching pinned Immich release assets.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _fetch(asset):
    opener = urllib.request.build_opener(_ReleaseRedirect())
    try:
        with opener.open(RELEASE_URL + asset, timeout=20) as response:
            payload = response.read(65537)
    except (OSError, ValueError) as exc:
        raise RuntimeError("Could not download the pinned Immich release assets.") from exc
    if len(payload) > 65536 or hashlib.sha256(payload).hexdigest() != ASSETS[asset]:
        raise RuntimeError("Pinned Immich asset checksum did not match. Nothing was started.")
    return payload.decode("utf-8")


def _prepare():
    compose = _fetch("docker-compose.yml")
    publish = "      - '2283:2283'\n"
    if compose.count(publish) != 1:
        raise RuntimeError("Unexpected Immich port definition. Nothing was started.")
    compose = compose.replace(publish, "      - '127.0.0.1:2283:2283'\n")
    env = _fetch("example.env")
    replacements = {"IMMICH_VERSION": RELEASE, "DB_PASSWORD": secrets.token_hex(32),
                    "DB_DATA_LOCATION": "./postgres", "UPLOAD_LOCATION": "./library"}
    lines = env.splitlines()
    for key, value in replacements.items():
        matches = [i for i, line in enumerate(lines) if line.startswith(key + "=")]
        if len(matches) != 1:
            raise RuntimeError("Unexpected Immich environment file. Nothing was started.")
        lines[matches[0]] = key + "=" + value
    return compose, "\n".join(lines) + "\n"


def _ready(timeout=45):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with opener.open(LOCAL_URL + "api/server/ping", timeout=3) as response:
                if json.loads(response.read(4096)).get("res") == "pong":
                    return True
        except (OSError, ValueError, AttributeError):
            pass
        time.sleep(2)
    return False


def install(plan_token):
    if not plan_is_current(plan_token):
        raise ValueError("Immich plan missing or expired. Run a new check.")
    _, expected_engine = _plans.pop(plan_token)
    report, engine = _probe()
    if not report["ready"] or expected_engine != engine:
        raise ValueError("Immich host checks changed. Run a new check.")
    compose, env = _prepare()
    # Re-check immediately before provisioning; an install never adopts prior state.
    fresh, checked_engine = _probe()
    if not fresh["ready"] or engine != checked_engine:
        raise ValueError("Immich host checks changed during download. Run a new check.")
    if not engine:  # Defensive assertion for a mocked or inconsistent probe.
        raise RuntimeError("Local Docker Engine unavailable.")
    ROOT.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    ROOT.mkdir(mode=0o700, exist_ok=False)
    prestart = True
    created = []
    try:
        for name, content in (("docker-compose.yml", compose), (".env", env)):
            target = ROOT / name
            with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600),
                           "w", encoding="utf-8") as file:
                created.append(target)
                file.write(content)
        command = ["compose", "--project-name", PROJECT, "--file", "docker-compose.yml",
                   "--env-file", ".env"]
        ok, _ = _docker(engine, command+["config", "--quiet"], cwd=ROOT)
        if not ok:
            raise RuntimeError("Docker Compose declined the pinned Immich configuration; nothing was started.")
        prestart = False
        started, _ = _docker(engine, command+["up", "-d"], cwd=ROOT, timeout=300)
    finally:
        if prestart:
            for file in reversed(created):
                file.unlink(missing_ok=True)
            try:
                ROOT.rmdir()
            except OSError:
                pass
    ready = started and _ready()
    checked, running = _docker(engine, command+["ps", "--status", "running", "--services"],
                              cwd=ROOT) if started else (False, "")
    all_started = ready and checked and SERVICES <= set(running.splitlines())
    return {"started": started, "all_started": all_started, "ready": all_started,
            "api_ready": ready,
            "local_url": LOCAL_URL, "release": RELEASE,
            "detail": ("Verified the local Immich API. Finish first-run setup in Immich."
                       if all_started else
                       "Immich did not pass its local readiness check. A new stack may be partially running; check the dedicated Compose project's status before retrying. No existing data was touched.")}
