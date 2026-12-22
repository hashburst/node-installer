# R4 isolated host lifecycle increment

This foreground, fail-closed acceptance is distinct from the full-node release gate. It cannot authorize distribution, policy application, pool access, wallet changes or production enrollment. It does not install or enable any service.

The launcher stages a Git-SHA-locked archive and copies only locked public release materials into a new `/run` directory. A transient systemd service uses a dynamic user, private loopback network, private temporary filesystem, read-only host filesystem, inaccessible known sensitive paths and control sockets, no capabilities, bounded memory, CPU and runtime. It compares existing active HashBurst service/timer state, invocation IDs and main PIDs before and after the operation; this is service continuity, not an application-specific health certification of those pre-existing services. It never uses their configurations.

The application graph distinguishes CLI and shadow one-shot probes from long-running processes. Node reports its actual persistent encrypted local identity; TEP provides signed challenge and genesis-unbound **testnet** health; signed native HM1 reports authenticated local health against an isolated synthetic Stratum peer; official AI1 runs shadow advice only. HB-Files serves real health and storage summary from a private tenant/registry/storage directory. Its preserved implementation is unchanged: the launcher binds its two hardcoded log/quota-grant paths to disposable configuration. The actual aggregator observes the HB-Files summary and refuses sellable capacity without a primary. WebApp serves and verifies the exact signed-lock static bytes. The browser UX is covered by the separate existing real browser workflow.

Two separately verified directories of the same release are selected, started and stopped in dependency order. A third candidate intentionally fails its real HTTP bind on an occupied local port. The lifecycle engine unwinds all resources in reverse order, reopens the prior generation and checks health and state continuity. The disposable AI1 history is checkpointed into SQLite DELETE journal mode before snapshotting to distinguish persistent state from SQLite WAL/shared-memory bookkeeping; no real history is converted. It does not restore stale identity or journal data; unexpected mutation or failed cleanup is HOLD. A leftover journal needs examination, not blind restart; the transient unit cgroup is the crash cleanup boundary. These tests are not a new-version upgrade, productive mining, IPFS or mainnet federation test.

The mainnet HVM signed runtime and canonical TEP production host runtime still need their own real start/stop/rollback bindings. The preserved legacy transport and embedded chain-1337 binary are not substitutes. No full-node acceptance marker is emitted by this increment. The final release gate remains closed.


Host-specific native loader remediation (2026-12-22): a hardened host may
mount `/run` with `noexec`, causing `libhwloc.so.15: failed to map segment
from shared object` even when its APT digest and dependencies are valid.
The privileged launcher now stages only this signed public APT library in a
new disposable /opt/hb-v221-native.* directory on an executable filesystem,
exports its exact directory only inside the DynamicUser service, and binds it
read-only into that service's mount namespace. Cleanup deletes only that
newly allocated directory; no apt install, daemon reload, or other host
services are changed. This does not constitute HVM/TEP mainnet acceptance.
