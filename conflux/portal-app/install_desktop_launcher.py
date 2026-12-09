"""Build local-only Conflux Portal launchers for the current checkout."""
import os
import stat
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent


def escape_exec_arg(value):
    # XDG Desktop Entry quoting: escape backslash, quote, dollar and backtick.
    if "%" in value or "\n" in value or "\r" in value:
        raise ValueError("Desktop file paths cannot contain percent signs or newlines.")
    backslash = chr(92)
    quoted = "".join(backslash + char if char in {backslash, '"', "$", chr(96)}
                     else char for char in value)
    # Desktop entry string escaping precedes the Exec quoting pass.
    return '"' + quoted.replace(backslash, 2 * backslash) + '"'


def desktop_entry():
    command = " ".join([
        escape_exec_arg(sys.executable),
        escape_exec_arg(str(ROOT / "portal_desktop.py")),
    ])
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Conflux Portal\n"
        "Comment=Your local entrance to Conflux\n"
        "Categories=Game;Utility;\n"
        "Icon=applications-games\n"
        "Terminal=false\n"
        "StartupNotify=true\n"
        "Exec=" + command + "\n"
    )


def install_desktop_launcher():
    data_home = Path(os.environ.get(
        "XDG_DATA_HOME", str(Path.home() / ".local" / "share"))).expanduser()
    if not data_home.is_absolute():
        raise ValueError("XDG_DATA_HOME must be an absolute path.")
    destination = data_home / "applications" / "conflux-portal.desktop"
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Do not replace an arbitrary third-party symlink.
    if destination.is_symlink():
        raise OSError("Refusing to replace a linked desktop entry.")
    destination.write_text(desktop_entry(), encoding="utf-8")
    destination.chmod(0o644)
    return str(destination)


def _matches_launcher(destination, content):
    # Never follow a link or block opening an existing FIFO.
    try:
        fd = os.open(destination, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return False
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        return (stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                and bool(info.st_mode & stat.S_IXUSR)
                and handle.read(len(content) + 1) == content)


def export_desktop_launcher():
    """Write a drag-ready launcher at the checkout root without replacing files."""
    destination = ROOT.parent.parent / "Conflux Portal.desktop"
    content = desktop_entry().encode("utf-8")
    # Create the complete executable off to the side, then publish it at the
    # destination exclusively. Never replace or chmod an existing path.
    with NamedTemporaryFile(dir=destination.parent, prefix=".portal-launcher-") as handle:
        handle.write(content)
        handle.flush()
        os.fchmod(handle.fileno(), 0o755)
        try:
            os.link(handle.name, destination, follow_symlinks=False)
        except FileExistsError:
            if not _matches_launcher(destination, content):
                raise FileExistsError(
                    "Conflux Portal.desktop already exists. Rename or move it "
                    "before exporting a new launcher."
                ) from None
    return str(destination)


if __name__ == "__main__":
    print("Installed:", install_desktop_launcher())
