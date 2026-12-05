"""Validate source bytes stored in Git-compatible working trees."""
import codecs
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = {".ms", ".mcr", ".md", ".mdc", ".py", ".yml", ".yaml", ".json",
          ".list", ".bat", ".cmd", ".ps1", ".nsi", ".nsh"}


def check(path, data):
    if path.name in {"extended_timeline_Mod.ini", "ShowDotNetProperty.ini"}:
        if not data.isascii() or b"\x00" in data:
            if not data.startswith(codecs.BOM_UTF16_LE):
                raise ValueError("getINISetting requires ASCII or UTF-16LE with BOM")
            data[2:].decode("utf-16-le")
        return
    if path.as_posix().endswith("BulletScripts/Res/contributors.ini"):
        data.decode("utf-8-sig")
        return
    if path.suffix.lower() not in SOURCE:
        return
    if path.parent == Path("tools") and path.suffix == ".ps1" and not data.isascii():
        raise ValueError("tools/*.ps1 must be ASCII")
    if b"\x00" in data:
        raise ValueError("unexpected NUL")
    data.decode("utf-8")
    needs_bom = path.suffix.lower() in {".nsi", ".nsh"} or (
        path.suffix.lower() == ".ps1" and not data.removeprefix(codecs.BOM_UTF8).isascii())
    if data.startswith(codecs.BOM_UTF8) != needs_bom:
        raise ValueError("expected UTF-8 " + ("with BOM" if needs_bom else "without BOM"))


if __name__ == "__main__":
    failed = False
    files = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others",
                                     "--exclude-standard"], cwd=ROOT)
    for name in files.decode().split("\0"):
        path = Path(name)
        if path.suffix.lower() in SOURCE | {".ini"} and (ROOT/path).is_file():
            try:
                check(path, (ROOT/path).read_bytes())
            except ValueError as exc:
                print(f"{path}: {exc}", file=sys.stderr)
                failed = True
    sys.exit(int(failed))
