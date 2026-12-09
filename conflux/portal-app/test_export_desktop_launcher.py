"""Tests for the local, user-initiated drag-to-desktop export."""
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import install_desktop_launcher as launchers


class ExportDesktopLauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.checkout = base / "Crystal Cove"
        self.root = self.checkout / "conflux" / "portal-app"
        self.root.mkdir(parents=True)
        self.desktop = base / "Desktop"
        self.desktop.mkdir()
        self.launcher = self.checkout / "Conflux Portal.desktop"
        mock_root = patch.object(launchers, "ROOT", self.root)
        mock_root.start()
        self.addCleanup(mock_root.stop)

    def test_launcher_can_be_moved_without_changing_target(self):
        self.assertEqual(Path(launchers.export_desktop_launcher()), self.launcher)
        moved = self.desktop / self.launcher.name
        shutil.move(self.launcher, moved)
        self.assertFalse(self.launcher.exists())
        self.assertIn(f'"{self.root / "portal_desktop.py"}"', moved.read_text())
        self.assertNotIn(str(self.desktop), moved.read_text())
        self.assertEqual(stat.S_IMODE(moved.stat().st_mode), 0o755)

    def test_repeat_returns_existing_valid_launcher(self):
        launchers.export_desktop_launcher()
        created = self.launcher.stat()
        self.assertEqual(Path(launchers.export_desktop_launcher()), self.launcher)
        self.assertEqual(self.launcher.stat().st_ino, created.st_ino)

    def test_unrelated_file_not_replaced(self):
        self.launcher.write_text("my own launcher\n")
        with self.assertRaises(FileExistsError):
            launchers.export_desktop_launcher()
        self.assertEqual(self.launcher.read_text(), "my own launcher\n")

    def test_symlink_not_followed_or_replaced(self):
        target = self.desktop / "existing.desktop"
        target.write_text("do not touch")
        self.launcher.symlink_to(target)
        with self.assertRaises(FileExistsError):
            launchers.export_desktop_launcher()
        self.assertTrue(self.launcher.is_symlink())
        self.assertEqual(target.read_text(), "do not touch")

    def test_invalid_path_refused_before_creating_launcher(self):
        with patch.object(launchers, "ROOT", self.root.with_name("bad%path")):
            with self.assertRaises(ValueError):
                launchers.export_desktop_launcher()
        self.assertFalse(self.launcher.exists())


if __name__ == "__main__":
    unittest.main()
