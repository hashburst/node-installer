# Persistent and portable private bootstrap

The host controller requires Linux x86_64, Python 3.10 or later, the host Ed25519 and PTY dependencies, systemd and an executable `/opt` filesystem. The legacy keystore Argon2id dependency is not part of this bootstrap. The portable target must provide an ABI-compatible `libhwloc.so.15`; no system package upgrades or installs are automatic.

`install.sh --bootstrap-v221 --persistent --workspace ... --operation stage` accepts either an admitted retained acceptance directory and its evidence or `--portable-directory ... --release-directory ... --commit ...` with the exact official signed Installer and portable public inputs. The modes are exclusive. Use `--operation acceptance` to exercise private start/stop/restart/rollback; use `--operation status` to inspect the journal. Acceptance removes only the dedicated stopped unit, preserving private state and journal. The test is not a connected mainnet test.

`python3 -B -m lib.v221_portable_bootstrap --operation export --directory ... --retained ...` creates an unsigned candidate containing only explicitly named public artifacts. No local identities, keys, private journals, account data or host configuration are exported. The public input container is not itself an official release until signed with the same pinned Ed25519 authority, using `--operation sign --directory ... --installer ... --commit ... --key ...` after the Installer release signing gate. `--operation verify` checks the same exact release and portable input inventory independently. The portable bootstrap cannot consume an unsigned Installer or unsigned public-input candidate. Never publish an unverified candidate.

The controller keeps automatic production apply disabled. The private lifecycle provides seven active services; HM1 and AI1 remain verified, nonproductive standby. HVM connected mainnet and TEP live federation require separate evidence and are not established by this private acceptance. No runtime is automatically enabled at boot and no existing service or middleware is replaced.


## Operator quick start and failure handling

On Linux x86_64, first confirm the target is systemd with cgroup v2 and that
/opt permits execution. Debian/Ubuntu compatible packages are
`python3-cryptography python3-pexpect libhwloc15`; install only when missing.
Inspect the official release signing public-key fingerprint against an
independent trusted reference, not just against the downloaded key. The
pinned verifier binds the Installer archive, manifest, provenance, SBOM, and
the bootstrap archive to the signed release. SHA256SUMS alone does not cover
the separate public bootstrap archive.

From a new extraction of the independently verified Installer archive:
```sh
# BASE is the absolute directory holding all signed release assets.
# COMMIT is the exact source SHA from the verified release, not a branch name.
python3 -B -m lib.v221_release_signing --directory "$BASE" --commit "$COMMIT"
python3 -B -m lib.v221_portable_bootstrap --operation verify --directory "$BASE" --installer "$BASE" --commit "$COMMIT"
WS=/opt/hb-v221-persistent.operator01
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation stage --portable-directory "$BASE" --release-directory "$BASE" --commit "$COMMIT"
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation install
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation start
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation status
```

Use a fresh dedicated workspace name containing 8 to 32 alphanumeric
characters after the dot. Do not mix extracted source files with generated
bytecode or change an inventory to bypass a rejection. The unit is static,
not an automatically enabled boot service. Start success requires ACTIVE and
all seven private roles; it does not certify external IPFS, TEP federation or
HVM mainnet connectivity.

In the field-maintenance candidate, preflight checks the actual native hwloc
library before a portable workspace is created. If staging later fails,
stage-transaction.json records HOLD_STAGE_FAILED and preserves the partial
workspace. Do not install its unit or reuse partial files. Review the error,
then stage into another fresh directory with verified inputs.

If first start fails, preserve the unit journal, controller journal and HB
Files log locally. The field-maintenance candidate provides structured
endpoint timings and non-sensitive local quota/authentication checks. The
isolated dependency profile explicitly reports IPFS and historical TEP
discovery as not configured; no external storage capability is asserted.
The controller preserves the original application error and checks its
dedicated systemd cgroup for live processes before permitting recovery.

Only with a field-maintenance build that has passed the official signing and
distribution process, and only after diagnosing an unsuccessful first start:
```sh
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation status
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation recover
sudo ./install.sh --bootstrap-v221 --persistent --workspace "$WS" --operation start
```
Recovery does not alter signed bytes, clear identities, force journal state
or automatically restart. It rejects a live cgroup, mismatched selection,
tampered inventory, and interrupted upgrades/rollback. This operation is
not available in the original v2.2.1 release. Do not apply a candidate
controller to an older signed workspace or modify its inventory.

For a real host acceptance, use the signed maintenance build on a fresh
workspace and invoke the documented acceptance operation. The existing
legacy installations must remain unchanged.
