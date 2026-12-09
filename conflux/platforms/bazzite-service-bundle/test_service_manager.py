"""Offline, non-mutating tests; no Podman images or services required."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import service_manager as sm

class ServiceManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.root = sm.ROOT
        self.units = sm.UNITS
        sm.ROOT = self.home / "local" / "mirror"
        sm.UNITS = self.home / "config" / "containers" / "systemd"
        sm._issued.clear()

    def tearDown(self):
        sm.ROOT = self.root
        sm.UNITS = self.units
        self.tmp.cleanup()

    def ready(self):
        info={"ID":"bazzite","PRETTY_NAME":"Bazzite"}
        def fake_run(argv, timeout=12):
            return (True,"true")
        with mock.patch.object(sm,"read_os_release",return_value=info), \
             mock.patch.object(sm,"command_available",return_value=True), \
             mock.patch.object(sm,"run_readonly",side_effect=fake_run), \
             mock.patch.object(sm,"port_free",return_value=True):
            return sm.issue_plan()

    def test_supported_os_detection_is_explicit(self):
        self.assertEqual(sm.supported_platform({"VARIANT_ID":"bazzite"}), "bazzite")
        self.assertEqual(sm.supported_platform({"ID":"cachyos"}), "cachyos")
        self.assertIsNone(sm.supported_platform({"ID":"arch","PRETTY_NAME":"CachyOS-like"}))

    def cachyos(self, generator=True, podman=True, unit_state="not-found"):
        def fake_run(argv, timeout=12):
            if "LoadState" in " ".join(argv):
                return True, unit_state
            return True, "true"
        with mock.patch.object(sm, "read_os_release", return_value={"ID":"cachyos"}), \
             mock.patch.object(sm, "command_available", side_effect=lambda n: n != "podman" or podman), \
             mock.patch.object(sm, "run_readonly", side_effect=fake_run), \
             mock.patch.object(sm, "port_free", return_value=True), \
             mock.patch.object(sm, "cgroup_v2_available", return_value=True), \
             mock.patch.object(sm, "user_quadlet_available", return_value=generator), \
             mock.patch.object(sm, "cachyos_dependency_report", return_value={"profile":"media-mirror"}):
            return sm.issue_plan()

    def test_cachyos_uses_existing_rootless_check_and_issues_plan(self):
        report = self.cachyos()
        self.assertTrue(report["ready"])
        self.assertEqual(report["platform"], "cachyos")
        self.assertEqual(report["dependency_plan"]["profile"], "media-mirror")
        self.assertIn("plan_token", report)
        self.assertFalse(sm.ROOT.exists())
        self.assertFalse(sm.UNITS.exists())

    def test_cachyos_rejects_missing_rootless_prerequisites_and_name_conflicts(self):
        for kwargs in ({"generator": False}, {"podman": False}, {"unit_state": "loaded"}):
            with self.subTest(kwargs=kwargs):
                self.assertNotIn("plan_token", self.cachyos(**kwargs))

    def test_cachyos_registers_three_quadlets_without_package_actions(self):
        plan = self.cachyos()
        def fake_run(argv, timeout=12):
            return True, "loaded" if "LoadState" in " ".join(argv) else ""
        with mock.patch.object(sm,"summarize",return_value={"ready":True,"platform":"cachyos"}), \
             mock.patch.object(sm,"run_readonly",side_effect=fake_run) as commands:
            result = sm.install(plan["plan_token"], "INSTALL NEW BAZZITE MIRROR")
        self.assertTrue(result["all_started"])
        self.assertEqual(set(result["services"]), {"jellyfin","navidrome","kavita"})
        for f in map(Path, result["installed_files"]):
            self.assertIn("WantedBy=default.target",f.read_text())
        self.assertTrue(all(call.args[0][0] == "systemctl" for call in commands.call_args_list))

    def test_cachyos_reload_failure_never_starts_service(self):
        plan = self.cachyos()
        with mock.patch.object(sm,"summarize",return_value={"ready":True,"platform":"cachyos"}), \
             mock.patch.object(sm,"run_readonly",return_value=(True,"not-found")) as commands:
            with self.assertRaisesRegex(RuntimeError, "no services started"):
                sm.install(plan["plan_token"], "INSTALL NEW BAZZITE MIRROR")
        self.assertFalse(sm.ROOT.exists())
        self.assertFalse(any("start" in call.args[0] for call in commands.call_args_list))

    def test_quads_loopback_and_media_read_only(self):
        for name in sm.SUPPORTED:
            unit=sm.unit_for(name)
            self.assertIn("PublishPort=127.0.0.1:",unit)
            self.assertIn(":ro,z",unit)
            self.assertNotIn("AutoUpdate=registry",unit)
            self.assertNotIn("Password=",unit)

    def test_plan_fails_if_any_existing_data(self):
        (sm.ROOT/"state"/"jellyfin").mkdir(parents=True)
        plan=self.ready()
        self.assertFalse(plan["ready"])
        self.assertNotIn("plan_token",plan)

    def test_plan_cannot_be_reused(self):
        plan=self.ready()
        with mock.patch.object(sm,"summarize",return_value={"ready":True}), \
             mock.patch.object(sm,"run_readonly",return_value=(True,"")):
            result=sm.install(plan["plan_token"],"INSTALL NEW BAZZITE MIRROR")
            self.assertEqual(len(result["installed_files"]),3)
            with self.assertRaises(ValueError):
                sm.install(plan["plan_token"],"INSTALL NEW BAZZITE MIRROR")

    def test_plan_requires_explicit_phrase(self):
        plan=self.ready()
        with self.assertRaises(ValueError):
            sm.install(plan["plan_token"],"sure")
        self.assertFalse(sm.UNITS.exists())

    def test_port_conflict_blocked(self):
        with mock.patch.object(sm,"read_os_release",return_value={"ID":"bazzite"}), \
             mock.patch.object(sm,"command_available",return_value=True), \
             mock.patch.object(sm,"run_readonly",return_value=(True,"")), \
             mock.patch.object(sm,"port_free",return_value=False):
            self.assertNotIn("plan_token",sm.issue_plan())

    def test_tailscale_mapping_is_only_advice(self):
        plan = self.ready()
        self.assertTrue(plan["ready"])
        self.assertEqual(plan["services"]["jellyfin"]["port"], 8096)
        self.assertEqual(plan["services"]["jellyfin"]["optional_tailscale_https_port"], 8443)
        self.assertEqual(plan["services"]["kavita"]["optional_tailscale_https_port"], 8444)
        self.assertEqual(plan["services"]["navidrome"]["optional_tailscale_https_port"], 8445)
        self.assertNotIn("tailscale", sm.unit_for("jellyfin"))

    def test_no_native_dialog_is_not_ready(self):
        with mock.patch.object(sm, "read_os_release",
                               return_value={"ID": "bazzite"}), \
             mock.patch.object(sm, "command_available",
                               side_effect=lambda name: name in {"podman", "systemctl"}), \
             mock.patch.object(sm, "run_readonly",
                               return_value=(True, "true")), \
             mock.patch.object(sm, "port_free", return_value=True):
            report = sm.issue_plan()
        self.assertFalse(report["checks"]["native_desktop_confirmation"])
        self.assertNotIn("plan_token", report)

    def test_existing_mirror_root_blocks_install(self):
        sm.ROOT.mkdir(parents=True)
        report = self.ready()
        self.assertTrue(report["mirror_root_conflict"])
        self.assertFalse(report["ready"])

    def test_failed_reload_rolls_back_own_new_files(self):
        plan = self.ready()
        with mock.patch.object(sm, "summarize", return_value={"ready": True}), \
             mock.patch.object(sm, "run_readonly", return_value=(False, "simulated reload failure")):
            with self.assertRaises(RuntimeError):
                sm.install(plan["plan_token"], "INSTALL NEW BAZZITE MIRROR")
        self.assertFalse(sm.ROOT.exists())
        for name in sm.SUPPORTED:
            self.assertFalse(sm.file_for(name).exists())

    def test_unit_file_conflict_prevents_plan(self):
        sm.UNITS.mkdir(parents=True)
        sm.file_for("kavita").write_text("owned by someone else")
        self.assertFalse(self.ready()["ready"])

if __name__ == "__main__":
    unittest.main()
