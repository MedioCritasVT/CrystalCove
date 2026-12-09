"""Mocked named-service registration tests. No live Tailscale changes."""
import subprocess
import unittest
from unittest import mock

import tailscale_media as ts


HOST = "conflux-jellyfin.test.ts.net"
TARGET = "http://127.0.0.1:8096"
SERVICE = "svc:conflux-jellyfin"


def fixture(proxy=TARGET):
    return {"Services": {SERVICE: {
        "TCP": {"443": {"HTTPS": True}},
        "Web": {HOST + ":443": {"Handlers": {"/": {"Proxy": proxy}}}},
    }}}


class NamedServicesTests(unittest.TestCase):
    def setUp(self):
        ts._plans.clear()
        self.addCleanup(ts._plans.clear)

    def test_refuses_non_allowlisted_app(self):
        with self.assertRaises(ValueError):
            ts.issue_plan("localhost:443")

    def test_conflicts_and_funnel_are_rejected(self):
        for config in (fixture("http://127.0.0.1:9999"),
                       {"AllowFunnel": {HOST + ":443": True}},
                       {"Services": {"svc:unrelated": {}}} | {"Foreground": {"1": fixture()}},
                       {"Services": "unreadable"}, {"config": fixture()}):
            with self.subTest(config=config), mock.patch.object(ts, "_json", return_value=config):
                with self.assertRaises(RuntimeError):
                    ts._mapping(SERVICE, HOST, TARGET)

    def test_does_not_modify_identical_mapping(self):
        with mock.patch.object(ts, "_host", return_value="test.ts.net"), \
             mock.patch.object(ts, "_json", return_value=fixture()), \
             mock.patch.object(ts, "_listener", return_value=True), \
             mock.patch.object(ts, "_invoke") as invoke:
            plan = ts.issue_plan("jellyfin")
            self.assertTrue(plan["existing"])
            result = ts.register(plan["plan_token"], setup_complete=True)
            self.assertEqual(result["status"], "approval_unverified")
            invoke.assert_not_called()

    def test_recheck_and_report_pending_approval(self):
        command_result = subprocess.CompletedProcess([], 0, "approval from an admin is required", "")
        with mock.patch.object(ts, "_host", return_value="test.ts.net"), \
             mock.patch.object(ts, "_json", side_effect=[{}, {}, fixture()]), \
             mock.patch.object(ts, "_listener", return_value=True), \
             mock.patch.object(ts, "_invoke", return_value=command_result) as invoke:
            plan = ts.issue_plan("jellyfin")
            with self.assertRaises(ValueError):
                ts.register(plan["plan_token"])
            result = ts.register(plan["plan_token"], setup_complete=True)
            self.assertEqual(result["status"], "pending_approval")
            self.assertEqual(result["url"], "https://" + HOST + "/")
            invoke.assert_called_once_with("serve", "--service=" + SERVICE, "--https=443", TARGET)
            with self.assertRaises(ValueError):
                ts.register(plan["plan_token"], setup_complete=True)

    def test_dead_local_app_is_not_advertised(self):
        with mock.patch.object(ts, "_host", return_value="test.ts.net"), \
             mock.patch.object(ts, "_json", return_value={}), \
             mock.patch.object(ts, "_listener", return_value=False):
            plan = ts.issue_plan("jellyfin")
            self.assertIn("did not answer", plan["detail"])
            self.assertNotIn("plan_token", plan)

    def test_route_changed_since_check(self):
        with mock.patch.object(ts, "_host", return_value="test.ts.net"), \
             mock.patch.object(ts, "_json", side_effect=[{}, fixture()]), \
             mock.patch.object(ts, "_listener", return_value=True), \
             mock.patch.object(ts, "_invoke") as invoke:
            plan = ts.issue_plan("jellyfin")
            with self.assertRaisesRegex(RuntimeError, "changed since"):
                ts.register(plan["plan_token"], setup_complete=True)
            invoke.assert_not_called()

    def test_cli_failed_never_claims_registration(self):
        command_result = subprocess.CompletedProcess([], 1, "", "access denied")
        with mock.patch.object(ts, "_host", return_value="test.ts.net"), \
             mock.patch.object(ts, "_json", return_value={}), \
             mock.patch.object(ts, "_listener", return_value=True), \
             mock.patch.object(ts, "_invoke", return_value=command_result):
            plan = ts.issue_plan("jellyfin")
            with self.assertRaisesRegex(RuntimeError, "did not confirm"):
                ts.register(plan["plan_token"], setup_complete=True)


if __name__ == "__main__":
    unittest.main()

class PortalDirectoryTests(unittest.TestCase):
    def test_only_existing_private_directory_on_portal_route_is_returned(self):
        from unittest.mock import patch
        import tailscale_media
        suffix = "example.ts.net"
        socket = "portal.example.ts.net:443"
        entry = {
            "TCP": {"443": {"HTTPS": True}},
            "Web": {socket: {"Handlers": {
                "/": {"Proxy": "http://127.0.0.1:8765"},
                "/media-services": {"Path": "/var/lib/portal/media-services.html"},
            }}},
        }
        config = {"Services": {"svc:portal": entry}}
        with patch.object(tailscale_media, "_host", return_value=suffix), \
                patch.object(tailscale_media, "_json", return_value=config):
            self.assertEqual(tailscale_media.portal_directory_url(8765),
                             "https://portal.example.ts.net/media-services")
            self.assertIsNone(tailscale_media.portal_directory_url(8766))
            config["AllowFunnel"] = {socket: True}
            self.assertIsNone(tailscale_media.portal_directory_url(8765))
            del config["AllowFunnel"]
            del entry["Web"][socket]["Handlers"]["/media-services"]
            self.assertIsNone(tailscale_media.portal_directory_url(8765))


    def test_same_media_links_for_local_portal_and_its_private_origin(self):
        from unittest.mock import patch
        import tailscale_media

        def route(config, host, port, target, tls=True):
            socket = f"{host}:{port}"
            config.setdefault("TCP", {})[str(port)] = {"HTTPS": tls}
            config.setdefault("Web", {})[socket] = {"Handlers": {
                "/": {"Proxy": target}
            }}

        device = "media.example.ts.net"
        portal = "portal.example.ts.net"
        config = {"Services": {"svc:portal": {}, "svc:conflux-jellyfin": {}}}
        route(config["Services"]["svc:portal"], portal, 443, "http://127.0.0.1:8765")
        route(config["Services"]["svc:conflux-jellyfin"], "named.example.ts.net",
              443, "http://127.0.0.1:8096")
        expected = {}
        for app, port in tailscale_media.APPS.items():
            route(config, device, port, f"http://127.0.0.1:{port}")
            expected[app] = f"https://{device}:{port}/"
        route(config, device, 9998, "http://127.0.0.1:8096", tls=False)
        route(config, "public.example.ts.net", 9999, "http://127.0.0.1:8096")
        config["AllowFunnel"] = {"public.example.ts.net:9999": True}
        route(config, "not-our-tailnet.other.ts.net", 8000, "http://127.0.0.1:8096")
        with patch.object(tailscale_media, "_host", return_value="example.ts.net"), \
                patch.object(tailscale_media, "_json", return_value=config):
            self.assertEqual(tailscale_media.portal_media_links(8765)["apps"], expected)
            self.assertEqual(tailscale_media.portal_media_links(8765, portal)["apps"], expected)
            self.assertEqual(tailscale_media.portal_media_links(8765, "unknown.example.ts.net")["apps"], {})
            self.assertEqual(tailscale_media.portal_media_links(8766, portal)["apps"], {})
            del config["Services"]["svc:conflux-jellyfin"]
            config["AllowFunnel"][f"{device}:8096"] = True
            self.assertNotIn("jellyfin", tailscale_media.portal_media_links(8765, portal)["apps"])
