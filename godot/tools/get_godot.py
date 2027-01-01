"""Downloads Godot for the Makefile: python get_godot.py linux|windows|templates

"templates" is what Godot needs to build Wildern.exe; the download is over 1 GB, but only
the Windows file in it is kept. Everything is checked against the checksums below, which
come from SHA512-SUMS.txt in the Godot release. Uses only the standard library.
"""
import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

VERSION = "4.8"
URL = f"https://github.com/godotengine/godot/releases/download/{VERSION}-stable/"
GODOT_DIR = Path(os.environ.get("GODOT_DIR") or Path.home() / "tools" / f"godot-{VERSION}")
TEMPLATE_DIR = Path.home() / f".local/share/godot/export_templates/{VERSION}.stable"

# Name: file to download, file to take out of it, where to put that, SHA-512 of the download
DOWNLOADS = {
    "linux": (f"Godot_v{VERSION}-stable_linux.x86_64.zip",
              f"Godot_v{VERSION}-stable_linux.x86_64", GODOT_DIR,
              ("3b56f9fe8f0ea24c9af9ed820d6f7897664aef4aa0fba5fa8cfc2ed6022782bb"
             "a1a7a1ca69b940e680b0e942b3e154c651db1609c9eb9c96f31f2fad8352193b")),
    "windows": (f"Godot_v{VERSION}-stable_win64.exe.zip",
                f"Godot_v{VERSION}-stable_win64.exe", GODOT_DIR,
                ("77434f7784af1cdec189904028a8ba1fe491c101d95eed480f9fe09d960eb33c"
             "06bd1115b03f5ad70a644315973b869296eb1cc9b8be45940b0acce4a0dd9b7a")),
    "templates": (f"Godot_v{VERSION}-stable_export_templates.tpz",
                  "templates/windows_release_x86_64.exe", TEMPLATE_DIR,
                  ("1a9f118018565249d83751c9278940b08c1c00bf5c02951a55741a122cefed49"
             "7fe7178832ec3818b3887f7adab03b0e4f07b0526080325292d2a08679f7e307")),
}


def get(name):
    archive, member, folder, checksum = DOWNLOADS[name]
    target = folder / Path(member).name
    if target.exists():
        print(f"Already there: {target}")
        return
    print(f"Downloading {archive}", flush=True)
    with tempfile.TemporaryFile() as file:
        with urllib.request.urlopen(URL + archive) as response:
            shutil.copyfileobj(response, file, 1 << 20)
        file.seek(0)
        if hashlib.file_digest(file, "sha512").hexdigest() != checksum:
            sys.exit(f"{archive} does not match its checksum; nothing was installed")
        folder.mkdir(parents=True, exist_ok=True)
        # Under another name until it is complete, so a stopped run leaves no broken file.
        partial = target.with_name(target.name + ".part")
        with zipfile.ZipFile(file) as unpacked, unpacked.open(member) as source:
            with partial.open("wb") as out:
                shutil.copyfileobj(source, out, 1 << 20)
    partial.chmod(0o755)
    partial.replace(target)
    print(f"Installed {target}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in DOWNLOADS:
        sys.exit(__doc__)
    get(sys.argv[1])
