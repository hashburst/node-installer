#!/usr/bin/env python3
"""Stage distro-signed HM1 hwloc runtime library privately; never install a host package.

On Ubuntu 24.04 x86_64 only. Metadata must already be in the local APT cache,
which is populated from signed repository indexes by the host administrator.
No apt update, apt install, dpkg install, or maintainer scripts are executed.
"""
import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import subprocess
import sys


class NativeDependencyHold(RuntimeError):
    pass


def run(argv, **kwargs):
    return subprocess.run(argv, check=True, text=True, capture_output=True,
                          timeout=45, **kwargs).stdout


def parse_metadata(text, version):
    matches = []
    for stanza in re.split(r"\n\s*\n", text):
        data = {}
        for line in stanza.splitlines():
            if line and not line.startswith(" ") and ": " in line:
                key, value = line.split(": ", 1)
                data[key] = value
        if data.get("Package") == "libhwloc15" and data.get("Version") == version:
            digest = data.get("SHA256", "")
            if re.fullmatch(r"[a-f0-9]{64}", digest):
                matches.append(digest)
    if len(set(matches)) != 1:
        raise NativeDependencyHold("APT signed-index digest unavailable or ambiguous")
    return matches[0]


def verify_tree(root):
    root = root.resolve(strict=True)
    for path in root.rglob("*"):
        if path.is_symlink() and (not (path.parent / os.readlink(path)).resolve().is_relative_to(root)):
            raise NativeDependencyHold("package contains escaping symbolic link")
        if not (path.is_dir() or path.is_file() or path.is_symlink()):
            raise NativeDependencyHold("unexpected package entry type")
    library = root / "usr/lib/x86_64-linux-gnu/libhwloc.so.15"
    if not library.is_file() or not library.resolve().is_relative_to(root):
        raise NativeDependencyHold("libhwloc.so.15 absent from verified package")
    return str(library.parent)


def stage(destination, force_private=False):
    if platform.machine() != "x86_64":
        raise NativeDependencyHold("unsupported host architecture")
    distro = dict(line.split("=", 1) for line in Path("/etc/os-release").read_text().splitlines() if "=" in line)
    if distro.get("ID", "").strip('"') != "ubuntu" or distro.get("VERSION_ID", "").strip('"') != "24.04":
        raise NativeDependencyHold("Ubuntu 24.04 host required for Ubuntu native sidecar")
    if not force_private and subprocess.run(["/usr/bin/python3", "-c",
                       "import ctypes; ctypes.CDLL('libhwloc.so.15')"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                      timeout=5).returncode == 0:
        return ""
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise NativeDependencyHold("native sidecar destination already exists")
    destination.mkdir(mode=0o755)
    try:
        # apt-get download reads signed-index metadata and writes the .deb only
        # inside the new private staging directory. Never run package scripts.
        run(["/usr/bin/apt-get", "download", "libhwloc15"], cwd=destination)
        packages = list(destination.glob("libhwloc15_*.deb"))
        if len(packages) != 1 or packages[0].is_symlink():
            raise NativeDependencyHold("missing or ambiguous hwloc package")
        package = packages[0]
        version = run(["/usr/bin/dpkg-deb", "-f", str(package), "Version"]).strip()
        expected = parse_metadata(run(["/usr/bin/apt-cache", "show", "-a", "libhwloc15"]), version)
        if hashlib.sha256(package.read_bytes()).hexdigest() != expected:
            raise NativeDependencyHold("hwloc package digest mismatch")
        extracted = destination / "extracted"
        extracted.mkdir(mode=0o755)
        run(["/usr/bin/dpkg-deb", "--extract", str(package), str(extracted)])
        library_dir = verify_tree(extracted)
        # Native library visible to the transient DynamicUser only.
        package.unlink()
        return library_dir
    except BaseException:
        import shutil
        shutil.rmtree(destination)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--force-private", action="store_true", help="CI proof of private extraction even if system library exists")
    args = parser.parse_args()
    try:
        print(stage(args.stage, force_private=args.force_private))
    except (NativeDependencyHold, OSError, subprocess.SubprocessError) as error:
        print("V221_HM1_PRIVATE_HWLOC=HOLD: " + str(error), file=sys.stderr)
        raise SystemExit(73)


if __name__ == "__main__":
    main()
