"""Offline tests for the isolated opt-in Immich setup."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import immich_setup as setup


class ImmichSetupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "immich"
        self.engine = "unix:///run/docker.sock"
        handle = patch.object(setup, "ROOT", self.root)
        handle.start()
        self.addCleanup(handle.stop)
        setup._plans.clear()

    def _probe(self, *, old_engine=False, pman=False, compose=True, collide=False,
               distro="cachyos"):
        def docker(host, args, **kw):
            self.assertEqual(host, self.engine)
            if args[0] == "version":
                name = "Podman Engine" if pman else "Engine"
                return True, json.dumps([{"Name": name, "Version": "27.1.0" if old_engine else "28.1.0"}])
            if args[0] == "compose":
                return compose, "2.35.0"
            if args[0] == "ps" and collide:
                return True, "immich_machine_learning|an-existing-project"
            return True, ""
        with patch.object(setup.service_manager, "read_os_release", return_value={"ID": distro}), \
             patch.object(setup.service_manager, "port_free", return_value=True), \
             patch.object(setup.shutil, "which", return_value="/usr/bin/demo"), \
             patch.object(setup.os, "geteuid", return_value=1000), \
             patch.object(setup, "_path_checks", return_value=(True, True, True)), \
             patch.object(setup, "_has_cpu", return_value=True), \
             patch.object(setup, "_has_memory", return_value=True), \
             patch.object(setup, "_docker_sockets", return_value=[self.engine]), \
             patch.object(setup, "_docker", side_effect=docker):
            return setup.issue_plan()

    def test_cachyos_working_engine_offers_one_fresh_plan(self):
        first = self._probe()
        second = self._probe()
        self.assertTrue(first["ready"])
        self.assertTrue(second["ready"])
        self.assertFalse(setup.plan_is_current(first["plan_token"]))
        self.assertTrue(setup.plan_is_current(second["plan_token"]))
        self.assertFalse(self.root.exists())

    def test_unsupported_or_busy_engines_do_not_offer_install(self):
        for params in ({"old_engine": True}, {"pman": True}, {"compose": False},
                       {"collide": True}, {"distro": "arch"}):
            with self.subTest(params=params):
                plan = self._probe(**params)
                self.assertFalse(plan["ready"])
                self.assertNotIn("plan_token", plan)

    def test_bind_is_loopback_and_env_is_fresh_and_version_pinned(self):
        original = "services:\n  immich-server:\n    ports:\n      - '2283:2283'\n"
        env = "IMMICH_VERSION=v3\nDB_PASSWORD=postgres\nDB_DATA_LOCATION=\nUPLOAD_LOCATION=\n"
        with patch.object(setup, "_fetch", side_effect=[original, env]):
            compose, rendered = setup._prepare()
        self.assertIn("'127.0.0.1:2283:2283'", compose)
        self.assertIn("IMMICH_VERSION="+setup.RELEASE, rendered)
        self.assertNotIn("DB_PASSWORD=postgres", rendered)
        self.assertIn("DB_DATA_LOCATION=./postgres", rendered)
        self.assertIn("UPLOAD_LOCATION=./library", rendered)

    def test_release_digest_guard_rejects_tampering(self):
        opener = Mock()
        response = opener.open.return_value
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b"untrusted content"
        with patch.object(setup.urllib.request, "build_opener", return_value=opener):
            with self.assertRaisesRegex(RuntimeError, "checksum"):
                setup._fetch("docker-compose.yml")

    def test_release_redirect_rejects_unrelated_hosts(self):
        with self.assertRaisesRegex(RuntimeError, "Unexpected redirect"):
            setup._ReleaseRedirect().redirect_request(
                None, None, 302, "", {}, "https://example.com/a")

    def test_bad_port_template_is_rejected_before_install(self):
        with patch.object(setup, "_fetch", return_value="ports: ['2284:2283']"):
            with self.assertRaises(RuntimeError):
                setup._prepare()
        self.assertFalse(self.root.exists())

    def test_install_private_fresh_secret_and_verified_result(self):
        token = self._probe()["plan_token"]
        with patch.object(setup, "_probe", return_value=({"ready": True}, self.engine)), \
             patch.object(setup, "_prepare", return_value=("verified compose", "private env")), \
             patch.object(setup, "_ready", return_value=True), \
             patch.object(setup, "_docker", side_effect=[
                 (True, ""), (True, ""), (True, "\n".join(setup.SERVICES))]) as commands:
            result = setup.install(token)
        self.assertTrue(result["all_started"])
        self.assertEqual(result["local_url"], "http://127.0.0.1:2283/")
        self.assertEqual(os.stat(self.root).st_mode & 0o777, 0o700)
        self.assertEqual(os.stat(self.root / ".env").st_mode & 0o777, 0o600)
        self.assertNotIn("private env", str(result))
        self.assertEqual(commands.call_args_list[0].args[1][-2:], ["config", "--quiet"])
        self.assertEqual(commands.call_args_list[1].args[1][-2:], ["up", "-d"])
        with self.assertRaises(ValueError):
            setup.install(token)

    def test_rejected_compose_config_cleans_only_empty_new_setup(self):
        token = self._probe()["plan_token"]
        with patch.object(setup, "_probe", return_value=({"ready": True}, self.engine)), \
             patch.object(setup, "_prepare", return_value=("verified compose", "private env")), \
             patch.object(setup, "_docker", return_value=(False, "do not leak secret")) as calls:
            with self.assertRaisesRegex(RuntimeError, "nothing was started"):
                setup.install(token)
            self.assertEqual(calls.call_count, 1)
        self.assertFalse(self.root.exists())

    def test_failed_api_readiness_is_not_reported_as_success(self):
        token = self._probe()["plan_token"]
        with patch.object(setup, "_probe", return_value=({"ready": True}, self.engine)), \
             patch.object(setup, "_prepare", return_value=("verified compose", "private env")), \
             patch.object(setup, "_ready", return_value=False), \
             patch.object(setup, "_docker", return_value=(True, "")):
            result = setup.install(token)
        self.assertFalse(result["all_started"])
        self.assertFalse(result["ready"])
        self.assertTrue((self.root / ".env").is_file())

    def test_when_state_appears_after_download_nothing_is_overwritten(self):
        token = self._probe()["plan_token"]
        self.root.mkdir()
        (self.root / ".env").write_text("existing")
        with patch.object(setup, "_probe", side_effect=[
                 ({"ready": True}, self.engine), ({"ready": False}, self.engine)]), \
             patch.object(setup, "_prepare", return_value=("verified compose", "private env")), \
             patch.object(setup, "_docker") as calls:
            with self.assertRaisesRegex(ValueError, "changed during download"):
                setup.install(token)
            calls.assert_not_called()
        self.assertEqual((self.root / ".env").read_text(), "existing")


if __name__ == "__main__":
    unittest.main()
