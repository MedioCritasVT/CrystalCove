"""A separate, first-run-only SearXNG appliance for a local Portal session."""
from __future__ import annotations

import http.client
import os
from pathlib import Path
import re
import secrets
import subprocess
import time

import service_manager as media


IMAGE = "ghcr.io/searxng/searxng@sha256:649ac027b32c7175cd21f7dfb52d2aac208a4366d8fdb5df9861320b8c377581"
NAME = "conflux-portal-searxng"
UNIT = NAME + ".service"
PORT = 8888
URL = f"http://127.0.0.1:{PORT}"
ROOT = Path.home() / ".local" / "share" / NAME
UNITS = Path.home() / ".config" / "containers" / "systemd"
PLAN_WINDOW = 300
_issued: dict[str, float] = {}


def _command(args: list[str], *, timeout: int = 12) -> tuple[int, str]:
    try:
        p = subprocess.run(args, capture_output=True, check=False,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout or "").strip()[:500]
    except (OSError, subprocess.TimeoutExpired):
        return 125, ""


def _quadlet_available() -> bool:
    return Path("/sys/fs/cgroup/cgroup.controllers").is_file() and any(
        os.access(path, os.X_OK) for path in (
            "/usr/lib/systemd/user-generators/podman-user-generator",
            "/usr/local/lib/systemd/user-generators/podman-user-generator",
        )
    )


def _paths_supported() -> bool:
    # Interpolated verbatim in a Quadlet: reject escaping/specifier characters
    # rather than risking another mount path. This is not a generic unit writer.
    return all(p.is_absolute() and re.fullmatch(r"/[a-zA-Z0-9._/-]+", str(p))
               for p in (ROOT, UNITS))


def summarize() -> dict:
    info = media.read_os_release()
    bazzite = media.on_bazzite(info)
    cachyos = info.get("ID", "").lower() == "cachyos"
    podman = media.command_available("podman")
    systemctl = media.command_available("systemctl")
    rc, rootless = _command([
        "podman", "--remote=false", "info", "--format", "{{.Host.Security.Rootless}}"
    ]) if podman and (bazzite or cachyos) and os.geteuid() != 0 else (125, "")
    rootless = rc == 0 and rootless == "true"
    user_session = systemctl and (bazzite or cachyos) and _command(
        ["systemctl", "--user", "show-environment"])[0] == 0
    unit_absent = user_session and _command(
        ["systemctl", "--user", "show", "--property=LoadState", "--value", UNIT]
    )[1] == "not-found"
    container_absent = rootless and _command(
        ["podman", "--remote=false", "container", "exists", NAME])[0] == 1

    checks = {
        "supported_host": bazzite or cachyos,
        "podman": podman,
        "podman_rootless": rootless,
        "user_systemd": user_session,
        "user_quadlet": _quadlet_available(),
        "native_desktop_confirmation": media.command_available("kdialog") or media.command_available("zenity"),
        "local_port_free": media.port_free(PORT),
        "new_safe_paths": _paths_supported() and not os.path.lexists(ROOT)
                          and not os.path.lexists(UNITS / (NAME + ".container")),
        "name_available": unit_absent and container_absent,
    }
    guidance = ["Separate localhost-only instance; no existing search data, routes, or configuration are changed."]
    if cachyos and not podman:
        guidance.append("Install Podman from the CachyOS package manager, then check again. Setup cannot install OS packages.")
    if not checks["user_quadlet"]:
        guidance.append("Requires Podman's user Quadlet generator and cgroup v2.")
    if not checks["name_available"] or not checks["new_safe_paths"]:
        guidance.append("Setup does not adopt or overwrite a pre-existing or unverifiable SearXNG instance.")
    return {"host": info.get("PRETTY_NAME", info.get("ID", "unknown")),
            "platform": "bazzite" if bazzite else "cachyos" if cachyos else "unsupported",
            "checks": checks, "ready": all(checks.values()), "guidance": guidance,
            "services": {"searxng": {"local_url": URL, "port": PORT, "image": IMAGE}}}


def issue_plan() -> dict:
    report = summarize()
    _issued.clear()
    if report["ready"]:
        token = secrets.token_urlsafe(24)
        _issued[token] = time.monotonic() + PLAN_WINDOW
        report["plan_token"] = token
    return report


def _unit_text(*, selinux_labels: bool) -> str:
    if not _paths_supported():
        raise ValueError("SearXNG paths cannot be represented safely in a Quadlet")
    label = ":Z" if selinux_labels else ""
    # 977 is the official image's searxng UID/GID; mapping it to the local user
    # preserves access to the mode-700 bind mounts without recursive chown.
    return "\n".join((
        "[Unit]", "Description=Conflux Portal private SearXNG",
        "[Container]", "Image=" + IMAGE, "ContainerName=" + NAME,
        f"PublishPort=127.0.0.1:{PORT}:8080/tcp",
        "UserNS=keep-id:uid=977,gid=977", "User=977", "Group=977",
        "Environment=FORCE_OWNERSHIP=false",
        f"Volume={ROOT}/config:/etc/searxng{label}",
        f"Volume={ROOT}/data:/var/cache/searxng{label}",
        "[Service]", "Restart=on-failure", "TimeoutStartSec=300",
        "UnsetEnvironment=CONTAINER_HOST CONTAINER_CONNECTION",
        "[Install]", "WantedBy=default.target", "",
    ))


def _settings(secret: str) -> str:
    # secret comes only from token_hex below and cannot alter YAML structure.
    return ("use_default_settings: true\n"
            "server:\n"
            f"  secret_key: \"{secret}\"\n"
            "  limiter: false\n"
            "  public_instance: false\n"
            "  image_proxy: false\n")


def _healthy(wait_seconds: float = 20) -> bool:
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
        try:
            conn.request("GET", "/healthz")
            response = conn.getresponse()
            if response.status == 200 and response.read(16).strip() == b"OK":
                return True
        except (OSError, http.client.HTTPException):
            pass
        finally:
            conn.close()
        time.sleep(0.5)
    return False


def install(plan_token: str) -> dict:
    """Called only after Portal's desktop confirmation; no sudo or remote access."""
    if not isinstance(plan_token, str):
        raise ValueError("A fresh SearXNG setup plan is required")
    expiry = _issued.pop(plan_token, None)
    if expiry is None or time.monotonic() > expiry:
        raise ValueError("SearXNG plan expired; check dependencies again")
    fresh = summarize()
    if not fresh["ready"]:
        raise ValueError("SearXNG requirements, ports or destination changed; check again")

    created_dirs: list[Path] = []
    created_files: list[Path] = []
    target = UNITS / (NAME + ".container")
    reload = ["systemctl", "--user", "daemon-reload"]
    try:
        for path in (ROOT, ROOT / "config", ROOT / "data"):
            path.mkdir(mode=0o700, parents=path == ROOT, exist_ok=False)
            created_dirs.append(path)
        settings = ROOT / "config" / "settings.yml"
        fd = os.open(settings, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        created_files.append(settings)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(_settings(secrets.token_hex(32)))
        UNITS.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as f:
            created_files.append(target)
            f.write(_unit_text(selinux_labels=fresh["platform"] == "bazzite"))
        if _command(reload)[0] != 0:
            raise RuntimeError("Could not reload the local user service manager.")
        code, state = _command(["systemctl", "--user", "show", "--property=LoadState", "--value", UNIT])
        if code or state != "loaded":
            raise RuntimeError("The user Quadlet generator did not load the SearXNG unit.")
    except Exception:
        for path in reversed(created_files):
            path.unlink(missing_ok=True)
        for path in reversed(created_dirs):
            try:
                path.rmdir()
            except OSError:
                pass
        if target in created_files:
            _command(reload)
        raise

    code, _ = _command(["systemctl", "--user", "start", UNIT], timeout=310)
    active = _command(["systemctl", "--user", "is-active", UNIT])[0] == 0
    ready = code == 0 and active and _healthy()
    return {"installed_files": [str(target)], "registered": True,
            "all_started": ready,
            "services": {"searxng": {"started": active, "healthy": ready, "url": URL}},
            "warning": ("Local HTTP health passed. No search engine, remote link, or public access was tested."
                        if ready else
                        "User service registered but local HTTP readiness was not verified. Check its local logs; no remote access was configured.")}
