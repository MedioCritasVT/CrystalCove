"""One-time browser pairing for the narrowly scoped Portal updater."""
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time
from pathlib import Path

COOKIE = "__Host-conflux-portal-update"
COOKIE_AGE = 365 * 24 * 60 * 60
CODE_AGE = 10 * 60


def digest(value):
    return hashlib.sha256(value.encode("ascii")).hexdigest()


class BrowserPairing:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.pending = None

    def issue(self):
        with self.lock:
            code = secrets.token_urlsafe(24)
            self.pending = (digest(code), time.monotonic() + CODE_AGE)
            return code

    def redeem(self, code, host):
        if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}", code):
            return None
        with self.lock:
            if (self.pending is None or time.monotonic() >= self.pending[1]
                    or not hmac.compare_digest(digest(code), self.pending[0])):
                return None
            cookie = secrets.token_urlsafe(32)
            self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd, temp = tempfile.mkstemp(dir=self.path.parent, prefix=".portal-update-pair.")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump({"host": host, "hash": digest(cookie),
                               "expires": time.time() + COOKIE_AGE}, stream)
                os.replace(temp, self.path)
            finally:
                Path(temp).unlink(missing_ok=True)
            self.pending = None
            return cookie

    def verify(self, cookie, host):
        if not isinstance(cookie, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", cookie):
            return False
        try:
            with self.path.open(encoding="utf-8") as stream:
                paired = json.loads(stream.read(1024))
            return (paired["host"] == host and paired["expires"] > time.time()
                    and hmac.compare_digest(digest(cookie), paired["hash"]))
        except (OSError, ValueError, TypeError, KeyError):
            return False

    def revoke(self):
        with self.lock:
            self.path.unlink(missing_ok=True)
            self.pending = None
