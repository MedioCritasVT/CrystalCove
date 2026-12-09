"""Offline coverage of optional SearXNG registration; never starts containers."""
from __future__ import annotations

from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

import searxng_setup as setup


class SearxngSetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        for key, path in (("ROOT", home / "data" / setup.NAME),
                          ("UNITS", home / "config" / "systemd")):
            p = patch.object(setup, key, path)
            p.start()
            self.addCleanup(p.stop)
        setup._issued.clear()
        self.addCleanup(setup._issued.clear)
        self.commands = []
        self.host = {"ID": "cachyos", "PRETTY_NAME": "CachyOS"}
        self.registered = False

    def command(self, args, timeout=12):
        self.commands.append(tuple(args))
        if args[0] == "podman":
            if args[2] == "info":
                return 0, "true"
            if args[2] == "container":
                return 1, ""
        if args[2] == "show":
            return (0, "loaded") if self.registered else (1, "not-found")
        if args[2] == "daemon-reload":
            self.registered = (setup.UNITS / (setup.NAME + ".container")).exists()
            return 0, ""
        if args[2] in {"show-environment", "start", "is-active"}:
            return 0, ""
        raise AssertionError(f"unexpected command {args}")

    def mock_host(self, **changes):
        from contextlib import ExitStack
        stack = ExitStack()
        self.addCleanup(stack.close)
        for name, value in (("read_os_release", self.host),
                            ("command_available", True), ("port_free", True)):
            stack.enter_context(patch.object(setup.media, name, return_value=value))
        stack.enter_context(patch.object(setup.os, "geteuid", return_value=1000))
        stack.enter_context(patch.object(setup, "_quadlet_available", return_value=True))
        stack.enter_context(patch.object(setup, "_command", side_effect=self.command))
        stack.enter_context(patch.object(setup, "_healthy", return_value=True))
        for name, value in changes.items():
            stack.enter_context(patch.object(setup, name, return_value=value))

    def test_preview_checks_requirements_but_writes_nothing(self):
        self.mock_host()
        plan = setup.issue_plan()
        self.assertTrue(plan["ready"])
        self.assertIsInstance(plan["plan_token"], str)
        self.assertEqual(plan["platform"], "cachyos")
        self.assertFalse(setup.ROOT.exists())
        self.assertFalse(setup.UNITS.exists())
        self.assertNotIn("start", {arg for cmd in self.commands for arg in cmd})
        self.assertNotIn("daemon-reload", {arg for cmd in self.commands for arg in cmd})

    def test_install_only_own_loopback_instance_with_persistent_private_secret(self):
        self.mock_host()
        plan = setup.issue_plan()
        outcome = setup.install(plan["plan_token"])
        self.assertTrue(outcome["registered"])
        self.assertTrue(outcome["all_started"])
        self.assertEqual(outcome["services"]["searxng"]["url"], "http://127.0.0.1:8888")
        unit = (setup.UNITS / (setup.NAME + ".container")).read_text()
        self.assertIn("Image=ghcr.io/searxng/searxng@sha256:", unit)
        self.assertIn("PublishPort=127.0.0.1:8888:8080/tcp", unit)
        self.assertIn("WantedBy=default.target", unit)
        self.assertIn("UserNS=keep-id:uid=977,gid=977", unit)
        self.assertNotIn("AutoUpdate", unit)
        self.assertNotIn("tailscale", unit.lower())
        settings = setup.ROOT / "config" / "settings.yml"
        self.assertEqual(stat.S_IMODE(settings.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(setup.ROOT.stat().st_mode), 0o700)
        text = settings.read_text()
        self.assertRegex(text, r'secret_key: "[a-f0-9]{64}"')
        self.assertIn("limiter: false", text)
        self.assertIn("public_instance: false", text)
        self.assertNotIn("secret_key", repr(outcome))
        self.assertIn(("systemctl", "--user", "start", setup.UNIT), self.commands)

    def test_existing_state_or_dangling_unit_prevents_plan(self):
        self.mock_host()
        setup.ROOT.mkdir(parents=True)
        self.assertFalse(setup.issue_plan()["ready"])
        setup.ROOT.rmdir()
        setup.UNITS.mkdir(parents=True)
        (setup.UNITS / (setup.NAME + ".container")).symlink_to(setup.ROOT / "does-not-exist")
        self.assertFalse(setup.issue_plan()["ready"])

    def test_detects_existing_container_even_if_other_paths_free(self):
        self.mock_host()
        with patch.object(setup, "_command", side_effect=lambda a, **kw:
                          (0, "") if "exists" in a else self.command(a, **kw)):
            plan = setup.issue_plan()
        self.assertFalse(plan["checks"]["name_available"])
        self.assertNotIn("plan_token", plan)

    def test_existing_unit_in_other_systemd_search_directory_blocks_setup(self):
        self.mock_host()
        self.registered = True
        self.assertFalse(setup.issue_plan()["ready"])

    def test_unsupported_distro_and_missing_quadlet_block_setup(self):
        self.host["ID"] = "arch"
        self.mock_host()
        self.assertFalse(setup.issue_plan()["ready"])
        self.assertFalse(self.commands)
        self.host["ID"] = "cachyos"
        with patch.object(setup, "_quadlet_available", return_value=False):
            self.assertNotIn("plan_token", setup.issue_plan())

    def test_conflict_after_plan_stops_before_install(self):
        self.mock_host()
        token = setup.issue_plan()["plan_token"]
        with patch.object(setup.media, "port_free", return_value=False):
            with self.assertRaisesRegex(ValueError, "destination changed"):
                setup.install(token)
        self.assertFalse(setup.ROOT.exists())
        with self.assertRaisesRegex(ValueError, "expired"):
            setup.install(token)

    def test_reload_failure_removes_only_new_files(self):
        self.mock_host()
        token = setup.issue_plan()["plan_token"]
        setup.UNITS.mkdir(parents=True)
        other = setup.UNITS / "existing.container"
        other.write_text("untouched")
        with patch.object(setup, "_command", side_effect=lambda a, **kw:
                          (1, "") if "daemon-reload" in a else self.command(a, **kw)):
            with self.assertRaisesRegex(RuntimeError, "reload"):
                setup.install(token)
        self.assertFalse(setup.ROOT.exists())
        self.assertFalse((setup.UNITS / (setup.NAME + ".container")).exists())
        self.assertEqual(other.read_text(), "untouched")

    def test_failed_health_does_not_claim_started(self):
        self.mock_host()
        with patch.object(setup, "_healthy", return_value=False):
            result = setup.install(setup.issue_plan()["plan_token"])
        self.assertTrue(result["registered"])
        self.assertFalse(result["all_started"])
        self.assertFalse(result["services"]["searxng"]["healthy"])
        self.assertTrue(setup.ROOT.exists())

    def test_bazzite_uses_relabel_only_on_new_search_paths(self):
        self.host["ID"] = "bazzite"
        self.mock_host()
        result = setup.install(setup.issue_plan()["plan_token"])
        self.assertTrue(result["registered"])
        unit = (setup.UNITS / (setup.NAME + ".container")).read_text()
        self.assertIn(":/etc/searxng:Z", unit)
        self.assertIn(":/var/cache/searxng:Z", unit)


if __name__ == "__main__":
    unittest.main()
