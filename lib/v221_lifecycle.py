"""Transactional foreground lifecycle; no systemd writes or production activation.

Adapters own their resource cleanup and application probes. The caller owns a
private sandbox and supplies verified generation paths. A journal left by a
crash is a HOLD, never a licence to kill unknown processes or replay state.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import tempfile


@dataclass(frozen=True)
class Role:
    name: str
    dependencies: tuple
    enter: object  # generation -> context manager yielding a health callable


class LifecycleError(RuntimeError):
    pass


class Lifecycle:
    def __init__(self, root, roles, continuity):
        self.root = Path(root).absolute()
        if self.root.resolve() != self.root or not self.root.is_dir():
            raise LifecycleError("private journal directory required")
        info = self.root.stat()
        if info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise LifecycleError("unsafe journal directory")
        self.journal = self.root / "lifecycle.json"
        self.roles = tuple(roles)
        seen = set()
        for role in self.roles:
            if role.name in seen or not set(role.dependencies) <= seen:
                raise LifecycleError("invalid or unordered dependencies")
            seen.add(role.name)
        if not seen:
            raise LifecycleError("empty lifecycle")
        self.continuity = continuity
        self.active = []
        self.current = None
        self.broken = False
        self.events = []

    def _record(self, state, candidate=None):
        data = dict(schema="hb-v221-isolated-lifecycle-v1", state=state,
                    current=self.current, candidate=candidate,
                    events=self.events, automatic_production_apply=False)
        fd, tmp = tempfile.mkstemp(prefix=".lifecycle-", dir=self.root)
        try:
            with os.fdopen(fd, "w") as stream:
                json.dump(data, stream, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, self.journal)
            fd = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)

    @contextmanager
    def session(self):
        fd = os.open(self.root / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if self.journal.exists() or self.journal.is_symlink():
                raise LifecycleError("existing journal: inspect interrupted/prior session")
            self._record("IDLE")
            self.locked = True
            try:
                yield self
            finally:
                try:
                    if not self.broken:
                        self.stop()
                finally:
                    self.locked = False

    def _check(self):
        if not getattr(self, "locked", False) or self.broken:
            raise LifecycleError("lifecycle unavailable or requires recovery")

    def health(self):
        self._check()
        if len(self.active) != len(self.roles):
            raise LifecycleError("incomplete active graph")
        for name, _, probe in self.active:
            if probe() is not True:
                raise LifecycleError("application health failed: " + name)
        return True

    def _start(self, generation):
        for role in self.roles:
            self.events.append(["start-intent", role.name, generation])
            self._record("STARTING", generation)
            resource = role.enter(generation)
            probe = resource.__enter__()
            self.active.append((role.name, resource, probe))
            if probe() is not True:
                raise LifecycleError("application health failed: " + role.name)
            self.events.append(["healthy", role.name, generation])
        self.health()

    def _stop(self):
        failed = False
        while self.active:
            name, resource, _ = self.active.pop()
            self.events.append(["stop-intent", name])
            try:
                self._record("STOPPING")
            except Exception:
                failed = True
            try:
                resource.__exit__(None, None, None)
                self.events.append(["stopped", name])
            except Exception:
                failed = True
                self.events.append(["stop-failed", name])
        if failed:
            self.broken = True
            self._record("HOLD_STOP_FAILED")
            raise LifecycleError("resource cleanup unverified")

    def stop(self):
        self._check()
        self._stop()
        self.current = None
        self._record("STOPPED")

    def activate(self, generation):
        self._check()
        if not isinstance(generation, str) or not generation or len(generation) > 80:
            raise LifecycleError("invalid generation id")
        if self.current == generation:
            return self.health()
        prior = self.current
        self._record("SWITCH_INTENT", generation)
        if prior is not None:
            self.health()
        self._stop()
        before = self.continuity()
        self.current = None
        try:
            self._start(generation)
            if self.continuity() != before:
                raise LifecycleError("persistent state changed")
            self.current = generation
            self._record("ACTIVE")
            return True
        except BaseException:
            self._stop()
            if self.continuity() != before:
                self.broken = True
                self._record("HOLD_STATE_CHANGED", generation)
                raise LifecycleError("persistent state changed; do not overwrite")
            if prior is not None:
                try:
                    self._start(prior)
                    if self.continuity() != before:
                        raise LifecycleError("rollback state changed")
                    self.current = prior
                    self._record("ROLLED_BACK", generation)
                except BaseException:
                    self._stop()
                    self.broken = True
                    self._record("HOLD_ROLLBACK_FAILED", generation)
                    raise LifecycleError("rollback not verified") from None
            else:
                self._record("START_FAILED", generation)
            raise
