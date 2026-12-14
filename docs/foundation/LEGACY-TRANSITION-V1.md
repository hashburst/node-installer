# Physical miner transition contract

The five mandatory historical families are FBC, MCM, SMCM, TOW and FreeInstall.
MCM Summus and TOW2 are outside mandatory acceptance. All legacy releases are
migration sources only, not supported target runtimes.

Distribution recognition is separate from installed state and migration.
The observed archive report contains 54 records, 27 distinct release paths.
It establishes layout only, not cryptographic provenance or installed identity.
Never manufacture absent RainbowMiner configuration or reuse pool credentials
as registration credentials.

## Required execution sequence (not yet implemented end to end)

1. Read-only Linux Lite discovery: OS, architecture, resources, package ownership,
   system and user units, cron/autostart, process executable paths, legacy roots.
2. Select roles and verify signed target package, supported OS, disk capacity,
   dependency plan and recoverability before stopping anything.
3. Quiesce only positively identified legacy services and processes. Record
   original active/enabled state. Capture worker identity, registration API key,
   pool configuration, wallet references, routines and accounting baseline.
4. Encrypt and verify backup and restore, including service definitions,
   executable/package ownership and persistent state. Keep secrets local.
5. Quarantine legacy runtime reversibly; remove only owned components after
   acceptance. Never execute historical root updater or wildcard removal.
6. apt update and explicit supported dependency installation; upgrade pip only
   in isolated venv. OS upgrades require separate recoverable snapshot.
7. Install verified GitHub release through official Full Node bootstrap.
   Mandatory roles: TEP P2P, compute resource, HashBurst validator capability.
   Actual validator admission requires governance; no automatic validator key.
   Optional IPFS/storage based on capacity and consent. Compute workload may
   be mining, AI Edge/Farm or future distributed/PQ workloads when implemented.
8. Import preserved identity; rotate registration key with authenticated issuer,
   retain old worker alias accounting until new credential acknowledgment and
   settlement reconciliation. No automatic wallet change.
9. Verify service health, network, compute and accounting; commit cutover.
   On failure restore runtime, config, persistent state and service state.
   Never revoke old credentials before recoverable handover.

Current implementation recognizes archive layouts and normalizes documented
fields only. It does not stop services, uninstall, update packages, rotate keys,
or activate production. The existing encrypted inactive transaction remains
the installed-state baseline.

## Hardware profiles and unified mining runtime

Operator clarification: MCM is CPU-only, historically cpuminer-multi, and
may run on ARM Raspberry Pi with Raspbian. TOW is a CPU/GPU workstation,
typically NVIDIA, historically using RainbowMiner/bin including CPU miners.
These are migration hints, not trusted hardware detection or version proof.
Do not infer the runtime from the presence of RainbowMiner files in an archive.

Use one target Full Node and one mining catalog/adapter interface. RainbowMiner
is a candidate shared backend/catalog, not a mandatory executable on ARM.
Detect OS, architecture, CPU features, GPU vendor/driver and resource limits.
Require per-platform verified binaries and dependency compatibility; if no
compatible backend exists, hold mining activation rather than install x86
binaries on ARM. Support Raspberry Pi OS/Raspbian only after native acceptance.
Do not assume historical binary licenses or integrity are suitable for release.

AI1 consumes normalized per-worker/per-device telemetry (algorithm, pool,
hashrate, accepted/rejected/stale shares, temperature, power where available,
freshness and backend version). Keep missing measurements unknown, not zero.
Use local scoped read-only API adapters for cpuminer and RainbowMiner/miner
backends where supported; no credential disclosure. AI1 remains shadow-only
until signed policy, verified configuration application and rollback acceptance.
No automatic wallet changes or pool credential reuse. Legacy worker identity
and accounting remain independent of backend and hardware changes.
