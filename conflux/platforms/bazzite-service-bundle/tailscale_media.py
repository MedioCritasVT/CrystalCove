"""Opt-in host registration for fixed private Tailscale Services."""
import http.client
import json
import re
import secrets
import shlex
import shutil
import subprocess
import time

import tailscale_registry as registry

APPS = {"jellyfin": 8096, "kavita": 5000, "navidrome": 4533, "immich": 2283, "searxng": 8888}
_plans = {}


def _invoke(*args):
    try:
        return subprocess.run(["tailscale", *args], capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError("Could not run Tailscale. Verify that it is installed and running.") from error


def _json(*args):
    result = _invoke(*args)
    if result.returncode:
        raise RuntimeError("Tailscale could not verify its current configuration. Check the connection and operator permissions.")
    try:
        return json.loads(result.stdout)
    except (TypeError, ValueError) as error:
        raise RuntimeError("Tailscale did not provide a readable configuration.") from error


def _listener(port):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/")
        return 200 <= conn.getresponse().status < 400
    except (OSError, http.client.HTTPException):
        return False
    finally:
        conn.close()


def _command(app):
    return ("tailscale", "serve", "--service=svc:conflux-" + app,
            "--https=443", "http://127.0.0.1:" + str(APPS[app]))


def _host(*, require_tag=True):
    if not shutil.which("tailscale"):
        raise RuntimeError("Tailscale is missing on this host.")
    status = _json("status", "--json")
    if not isinstance(status, dict) or status.get("BackendState") != "Running":
        raise RuntimeError("Connect this computer to Tailscale first.")
    node = status.get("Self")
    if require_tag and (not isinstance(node, dict) or not isinstance(node.get("Tags"), list) or not node["Tags"]):
        raise RuntimeError("Tailscale Services requires a tagged host. Check this computer under Machines in the Tailscale admin console.")
    tailnet = status.get("CurrentTailnet")
    suffix = tailnet.get("MagicDNSSuffix") if isinstance(tailnet, dict) else None
    if not isinstance(suffix, str) or not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.ts\.net", suffix):
        raise RuntimeError("A verified Tailscale HTTPS domain was not available.")
    return suffix


def _portal_routes(port, portal_host):
    config = _json("serve", "status", "--json") or {}
    if not (config.get("Web") or config.get("Services")):
        return [], []
    suffix = _host(require_tag=False)
    public = config.get("AllowFunnel") or {}
    routes = []
    # Use device HTTPS routes first. A named registration may still be pending.
    for service in [config, *(config.get("Services") or {}).values()]:
        for socket_name, web in sorted((service.get("Web") or {}).items()):
            hostname, sep, tls_port = socket_name.rpartition(":")
            if (not sep or not re.fullmatch(r"[0-9]{1,5}", tls_port)
                    or not 1 <= int(tls_port) <= 65535
                    or not re.fullmatch(r"[a-z0-9-]+\." + re.escape(suffix), hostname)
                    or public.get(socket_name) or (service.get("AllowFunnel") or {}).get(socket_name)
                    or (service.get("TCP") or {}).get(tls_port, {}).get("HTTPS") is not True):
                continue
            handlers = web.get("Handlers") or {}
            authority = hostname if tls_port == "443" else socket_name
            routes.append((authority, socket_name, handlers))
    root = f"http://127.0.0.1:{port}"
    portals = [(authority, handlers) for authority, socket_name, handlers in routes
               if handlers.get("/", {}).get("Proxy") in (root, root + "/")
               and (portal_host is None or portal_host in (authority, socket_name))]
    return routes, portals


def private_portal_route(port, host):
    """Trust only this checkout's exact private Serve HTTPS origin, never Funnel."""
    try:
        return bool(_portal_routes(port, host)[1])
    except (RuntimeError, AttributeError, TypeError, ValueError):
        return False


def portal_media_links(port, portal_host=None):
    """Read fixed app links from private HTTPS routes owned by this Serve host."""
    empty = {"url": None, "apps": {}}
    try:
        routes, portals = _portal_routes(port, portal_host)
        if portal_host is not None and not portals:
            return empty

        directory = None
        for authority, handlers in portals:
            for path in ("/media-services", "/media-services/"):
                handler = handlers.get(path) or {}
                if handler.get("Path") or handler.get("Proxy"):
                    directory = "https://" + authority + path
                    break
            if directory:
                break
        apps = {}
        for authority, _, handlers in routes:
            proxy = handlers.get("/", {}).get("Proxy")
            for app, backend_port in APPS.items():
                target = f"http://127.0.0.1:{backend_port}"
                if proxy in (target, target + "/"):
                    apps.setdefault(app, "https://" + authority + "/")
        return {"url": directory, "apps": apps}
    except (RuntimeError, AttributeError, TypeError, ValueError):
        return empty


def portal_directory_url(port):
    """The existing directory link remains a fallback for older setups."""
    return portal_media_links(port)["url"]


def _mapping(service, hostname, target):
    raw = _json("serve", "status", "--json")
    if raw is None:  # An empty ServeConfig can be JSON null.
        raw = {}
    socket_name = hostname + ":443"

    def child_map(obj, key):
        child = obj.get(key, {})
        if child is None:
            child = {}
        if not isinstance(child, dict):
            raise RuntimeError("Tailscale returned an unknown route format.")
        return child

    if not isinstance(raw, dict) or set(raw) - {"TCP", "Web", "Services", "AllowFunnel", "Foreground"}:
        raise RuntimeError("Tailscale returned an unknown route format.")
    if child_map(raw, "AllowFunnel").get(socket_name) or socket_name in child_map(raw, "Web"):
        raise RuntimeError("An unrelated or public web route already uses this address.")
    for fg in child_map(raw, "Foreground").values():
        if not isinstance(fg, dict):
            raise RuntimeError("An existing foreground route could not be checked.")
        if (service in child_map(fg, "Services") or socket_name in child_map(fg, "Web")
                or child_map(fg, "AllowFunnel").get(socket_name)):
            raise RuntimeError("An existing foreground route already uses this address.")
    services = child_map(raw, "Services")
    if service not in services:
        return "absent"
    expected = [
        {"TCP": {"443": {"HTTPS": True}},
         "Web": {socket_name: {"Handlers": {"/": {"Proxy": url}}}}}
        for url in (target, target + "/")
    ]
    if services[service] not in expected:
        raise RuntimeError("That named Service points elsewhere or has extra routes. Portal left it unchanged.")
    return "identical"


def issue_plan(app):
    if not isinstance(app, str) or app not in APPS:
        raise ValueError("Choose one of the listed media apps.")
    _plans.clear()
    argv = _command(app)
    service, target = argv[2].split("=", 1)[1], argv[-1]
    plan = {"app": app, "service": service, "local_url": target, "ready": False,
            "command": shlex.join(argv), "guidance": [
                "If it does not exist, define " + service + " with endpoint tcp:443 in the Tailscale admin console.",
                "Keep access limited to the intended tailnet users. Finish accounts and access settings locally before advertising.",
                "After registration, approve this host in Services if it appears as Pending.",
            ]}
    if app == "searxng":
        plan["guidance"].append("SearXNG does not provide an account sign-in. Restrict its Service access in Tailscale before advertising.")
    try:
        hostname = service.removeprefix("svc:") + "." + _host()
        plan["url"] = "https://" + hostname + "/"
        current = _mapping(service, hostname, target)
        if not _listener(APPS[app]):
            raise RuntimeError("The local app did not answer at " + target + ". Open and finish setup there first.")
    except RuntimeError as error:
        plan["detail"] = str(error)
        return plan
    token = secrets.token_urlsafe(24)
    _plans[token] = (time.monotonic() + 300, app, hostname, current)
    plan.update(ready=True, plan_token=token, existing=current == "identical")
    return plan


def register(plan_token, *, setup_complete=False, create_entry=False):
    if setup_complete is not True:
        raise ValueError("Confirm that local setup and access controls are complete first.")
    if not isinstance(plan_token, str):
        raise ValueError("Run a fresh registration check.")
    saved = _plans.pop(plan_token, None)
    if saved is None or time.monotonic() > saved[0]:
        raise ValueError("Registration plan expired. Run the check again.")
    _, app, hostname, previous = saved
    argv = _command(app)
    service, target = argv[2].split("=", 1)[1], argv[-1]
    if service.removeprefix("svc:") + "." + _host() != hostname:
        raise RuntimeError("Tailscale network changed; run a fresh check.")
    current = _mapping(service, hostname, target)
    if current != previous:
        raise RuntimeError("The route changed since the check; run a fresh check.")
    if not _listener(APPS[app]):
        raise RuntimeError("The local app stopped answering; no route was changed.")
    definition = registry.ensure_service(service, hostname.split(".", 1)[1]) if create_entry else None
    message = ""
    if current == "absent":
        try:
            response = _invoke(*argv[1:])
            message = response.stdout.lower() + "\n" + response.stderr.lower()
            if response.returncode:
                raise RuntimeError("Tailscale did not confirm advertisement. Check that the host is tagged and the local user can run Serve.")
            if _mapping(service, hostname, target) != "identical":
                raise RuntimeError("Tailscale did not report the expected local mapping after advertisement.")
        except RuntimeError as exc:
            if not definition:
                raise
            return {"app": app, "service": service, "local_url": target, "registered": False,
                    "definition": definition, "status": "dashboard_verified_host_unverified",
                    "detail": "The dashboard entry is confirmed, but host advertisement is not. " + str(exc)}
    pending = "approval from an admin is required" in message
    status = "pending_approval" if pending else "approval_unverified"
    detail = ("Tailscale reports that this host is awaiting admin approval." if pending else
              "The mapping already exists; Portal did not change it. Check that the host is advertised and approved."
              if current == "identical" else
              "The local mapping is registered. Check host approval and test from an allowed device.")
    return {"app": app, "service": service, "local_url": target,
            "url": "https://" + hostname + "/", "registered": True,
            "status": status, "definition": definition, "detail": detail}
