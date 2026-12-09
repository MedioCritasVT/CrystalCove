import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import tailscale_media as media
import tailscale_registry as reg


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config = Path(self.temp.name) / "settings" / "secret.json"
        self.addCleanup(self.temp.cleanup)
        self._p = patch.object(reg, "CONFIG", self.config)
        self._p.start()
        self.addCleanup(self._p.stop)
        self.scope = "cfx-test.ts.net"
        self.args = ("TTESTCNTRL", "client-123", "secret-for-test", self.scope)

    def test_connect_validates_scope_and_stores_only_private_local_config(self):
        with patch.object(reg, "_request", side_effect=[
                (200, {"access_token":"test-bearer-token-abc", "scope":"services"}),
                (200, {"vipServices":[]})]) as request:
            result = reg.connect(*self.args)
        self.assertTrue(result["connected"])
        self.assertNotIn("secret-for-test", str(result))
        self.assertEqual(os.stat(self.config).st_mode & 0o777, 0o600)
        self.assertEqual(request.call_args_list[0].kwargs["payload"]["scope"], "services")
        self.assertEqual(request.call_args_list[1].args, ("GET", "/api/v2/tailnet/TTESTCNTRL/services"))
        self.assertTrue(reg.connected(self.scope))
        self.assertFalse(reg.connected("different.ts.net"))

    def test_broad_scope_and_bad_tailnet_do_not_persist(self):
        with patch.object(reg,"_request",return_value=(
                200, {"access_token":"test-bearer-token-abc", "scope":"all"})):
            with self.assertRaises(RuntimeError):
                reg.connect(*self.args)
        with patch.object(reg, "_request", side_effect=AssertionError("no request")):
            with self.assertRaises(ValueError):
                reg.connect("-", *self.args[1:])
        self.assertFalse(self.config.exists())

    def test_registry_does_not_rewrite_existing_service(self):
        service = "svc:conflux-navidrome"
        existing = {"name":service,"ports":["tcp:443"],"tags":["tag:existing"]}
        current = dict(zip(("tailnet", "client_id", "client_secret", "suffix"), self.args))
        with patch.object(reg, "_config", return_value=current), patch.object(reg,"_access",return_value="token"), \
             patch.object(reg,"_request",return_value=(200,existing)) as request:
            self.assertEqual(reg.ensure_service(service, self.scope), "existing")
            self.assertEqual([c.args[0] for c in request.call_args_list], ["GET"])
            existing["ports"].append("tcp:80")
            with self.assertRaisesRegex(RuntimeError, "did not overwrite"):
                reg.ensure_service(service,self.scope)
        self.assertTrue(all(call.args[0] == "GET" for call in request.call_args_list))

    def test_create_missing_fixed_name_and_read_it_back(self):
        service = "svc:conflux-jellyfin"
        info = {"name":service,"ports":["tcp:443"]}
        current = dict(zip(("tailnet", "client_id", "client_secret", "suffix"), self.args))
        with patch.object(reg, "_config", return_value=current), patch.object(reg,"_access",return_value="token"), \
             patch.object(reg,"_request",side_effect=[(404,None),(200,info),(200,info)]) as request:
            self.assertEqual(reg.ensure_service(service,self.scope),"created")
            with self.assertRaises(ValueError):
                reg.ensure_service("svc:unrelated", self.scope)
            with self.assertRaises(RuntimeError):
                reg.ensure_service(service, "other.ts.net")
        self.assertEqual([c.args[0] for c in request.call_args_list], ["GET","PUT","GET"])
        self.assertEqual(request.call_args_list[1].kwargs["payload"]["ports"], ["tcp:443"])
        self.assertNotIn("tags", request.call_args_list[1].kwargs["payload"])

    def test_saved_symlink_is_refused_and_disconnect_never_calls_provider(self):
        self.config.parent.mkdir(mode=0o700)
        other = Path(self.temp.name) / "existing"
        other.write_text(json.dumps({"keep":True}))
        self.config.symlink_to(other)
        with patch.object(reg, "_request", side_effect=AssertionError("unexpected call")):
            with self.assertRaises(RuntimeError):
                reg.disconnect()
            self.config.unlink()
            self.assertFalse(reg.disconnect()["connected"])
        self.assertTrue(other.exists())

    def test_definition_and_advertisement_are_reported_separately(self):
        with patch.object(media,"_host",return_value=self.scope), \
             patch.object(media,"_mapping",return_value="absent"), \
             patch.object(media,"_listener",return_value=True), \
             patch.object(media,"_invoke",side_effect=RuntimeError("not permitted")), \
             patch.object(reg,"ensure_service",return_value="created") as create:
            plan = media.issue_plan("navidrome")
            result = media.register(plan["plan_token"],setup_complete=True,create_entry=True)
        create.assert_called_once_with("svc:conflux-navidrome", self.scope)
        self.assertFalse(result["registered"])
        self.assertEqual(result["status"], "dashboard_verified_host_unverified")


if __name__ == "__main__":
    unittest.main()
