"""Optional, local-only Tailscale Services API connection for fixed Portal apps."""
from __future__ import annotations

import http.client
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from urllib.parse import quote, urlencode

CONFIG = Path.home() / ".config" / "conflux-portal" / "tailscale-services.json"
MAX_RESPONSE = 2 * 1024 * 1024
LABELS = {
    "svc:conflux-jellyfin": "Conflux Jellyfin",
    "svc:conflux-kavita": "Conflux Kavita",
    "svc:conflux-navidrome": "Conflux Navidrome",
    "svc:conflux-immich": "Conflux Immich",
    "svc:conflux-searxng": "Conflux SearXNG",
}


def _checked(value, limit, label):
    if not isinstance(value, str):
        raise ValueError("Enter the " + label + " from Tailscale.")
    value = value.strip()
    if len(value) > limit or not re.fullmatch(r"[A-Za-z0-9_.@+-]+", value) or value in {".", ".."}:
        raise ValueError("The " + label + " is not in the expected format.")
    return value


def _dir(create=False):
    parent = CONFIG.parent
    if create:
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        info = parent.lstat()
    except FileNotFoundError:
        return False
    # Other Portal settings may live in an older 0755 directory. No other
    # user may write the directory, and the credential itself must be 0600.
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o022:
        raise RuntimeError("The local Portal settings directory is not safe to use.")
    return True


def _config():
    if not _dir():
        return None
    try:
        fd = os.open(CONFIG, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise RuntimeError("Portal could not open its private Tailscale credential.") from exc
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
            raise RuntimeError("The saved Tailscale credential is not a private regular file.")
        try:
            value = json.loads(f.read(8192))
            if type(value) is not dict:
                raise ValueError()
            return {
                "tailnet": _checked(value.get("tailnet"), 160, "Tailnet ID"),
                "client_id": _checked(value.get("client_id"), 160, "OAuth client ID"),
                "client_secret": _checked(value.get("client_secret"), 400, "OAuth client secret"),
                "suffix": _checked(value.get("suffix"), 90, "host network suffix"),
            }
        except (ValueError, UnicodeError) as exc:
            raise RuntimeError("The saved Tailscale connection is invalid.") from exc


def connected(suffix):
    current = _config()
    return current is not None and current["suffix"] == suffix


def _request(method, path, *, payload=None, access=None, form=False):
    headers = {"Accept": "application/json", "User-Agent": "Conflux-Portal"}
    if access:
        headers["Authorization"] = "Bearer " + access
    data = None
    if payload is not None:
        if form:
            data = urlencode(payload).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            data = json.dumps(payload).encode()
            headers["Content-Type"] = "application/json"
    # Fixed HTTPS host, no environment proxy, redirects or shell processes.
    conn = http.client.HTTPSConnection("api.tailscale.com", timeout=12)
    try:
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        status = resp.status
        contents = resp.read(MAX_RESPONSE + 1)
        if not 200 <= status < 300:
            return status, None   # Don't surface provider responses or secrets.
        if len(contents) > MAX_RESPONSE:
            raise RuntimeError("The Tailscale response exceeded the expected size.")
        if not contents:
            return status, None
        return status, json.loads(contents)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise RuntimeError("Portal could not verify the Tailscale API response.") from exc
    finally:
        conn.close()


def _access(config):
    rc, result = _request("POST", "/api/v2/oauth/token", form=True, payload={
        "grant_type": "client_credentials", "client_id": config["client_id"],
        "client_secret": config["client_secret"], "scope": "services",
    })
    if rc != 200 or not isinstance(result, dict):
        raise RuntimeError("Tailscale did not accept that OAuth client for Services access.")
    token = result.get("access_token")
    if not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_.+~/-]{12,4096}=*", token):
        raise RuntimeError("Tailscale did not return a usable scoped access token.")
    scopes = result.get("scope")
    names = set(scopes.split()) if isinstance(scopes, str) else set()
    if "services" not in names or names - {"services", "services:read"}:
        raise RuntimeError("Tailscale did not return a Services-only credential.")
    return token


def _path(config, service=None):
    path = "/api/v2/tailnet/" + quote(config["tailnet"], safe="") + "/services"
    return path + ("/" + quote(service, safe="") if service else "")


def connect(tailnet, client_id, client_secret, suffix):
    config = {"tailnet": _checked(tailnet, 160, "Tailnet ID"),
              "client_id": _checked(client_id, 160, "OAuth client ID"),
              "client_secret": _checked(client_secret, 400, "OAuth client secret"),
              "suffix": _checked(suffix, 90, "host network suffix")}
    if config["tailnet"] == "-":
        raise ValueError("Enter the actual Tailnet ID from Tailscale's General Settings.")
    _config()  # Refuse replacing an unsafe existing config before making calls.
    access = _access(config)
    rc, listing = _request("GET", _path(config), access=access)
    if rc != 200 or not isinstance(listing, dict) or not isinstance(listing.get("vipServices"), list):
        raise RuntimeError("Tailscale would not list Services for that Tailnet ID. Check the ID and OAuth permissions.")
    _dir(create=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=CONFIG.parent, prefix=".tailscale-services-",
                                    encoding="utf-8", delete=False) as f:
        temp = Path(f.name)
        try:
            os.fchmod(f.fileno(), 0o600)
            json.dump(config, f)
            f.flush()
            os.fsync(f.fileno())
            os.replace(temp, CONFIG)
        finally:
            temp.unlink(missing_ok=True)
    return {"connected": True, "detail": "Tailscale Services connected. No entries or policies changed."}


def disconnect():
    if _config() is not None:
        CONFIG.unlink()
    return {"connected": False, "detail": "Local connection removed. Existing Tailscale services stayed as they were."}


def _exact(info, service):
    return isinstance(info, dict) and info.get("name") == service and info.get("ports") == ["tcp:443"]


def ensure_service(service, suffix):
    if not isinstance(service, str) or service not in LABELS:
        raise ValueError("Only the listed Portal apps may be registered.")
    config = _config()
    if config is None or config["suffix"] != suffix:
        raise RuntimeError("Connect Tailscale Services in Portal for this network first.")
    access = _access(config)
    path = _path(config, service)
    rc, found = _request("GET", path, access=access)
    if rc == 200 and _exact(found, service):
        return "existing"
    if rc != 404:
        raise RuntimeError("That Tailscale name has a different definition or is not readable. Portal did not overwrite it.")
    rc, saved = _request("PUT", path, access=access, payload={
        "name": service, "displayName": LABELS[service],
        "comment": "Created by Conflux Portal", "ports": ["tcp:443"],
    })
    if rc != 200 or not _exact(saved, service):
        raise RuntimeError("The Tailscale entry could not be verified. Check Services before retrying.")
    rc, found = _request("GET", path, access=access)
    if rc != 200 or not _exact(found, service):
        raise RuntimeError("The Tailscale entry could not be read back. Check Services before retrying.")
    return "created"
