"""Bounded local systemd operations for explicitly configured mining units."""
import re
import subprocess

class MiningService:
    def __init__(self, unit):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.service", unit):
            raise ValueError("invalid unit")
        self.unit = unit

    def _run(self, *args):
        return subprocess.run(["/usr/bin/systemctl", *args, self.unit],
                              stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=90, check=True)

    def verify(self):
        self._run("is-active", "--quiet")
        return True

    def restart(self):
        self._run("restart")
        return self.verify()
