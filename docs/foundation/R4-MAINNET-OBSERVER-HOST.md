# R4 isolated mainnet observer host lifecycle

This increment reuses the already tested transactional Lifecycle engine.
No legacy runtime or official artifact lock changes. The signed HVM mainnet
runtime (v1.0.1-mainnet, source 95c1317d5095221b1f0609dac54484c129f513e3)
is consumed through the existing NIP2 signature and digest verifier. The
approved historical R6 public ledger is used only from the already staged
pair of immutable files; an observer key is generated locally by the
official source helper. This is native replay and isolated observer
acceptance, not connected mainnet or validator acceptance.

The host operator runs the SHA-locked wrapper on the authorized .180 host.
It creates a fresh private root under /opt, with a read-only /usr mount,
private canonical paths for HVM, no production data mounts, no host control
sockets, no capabilities, unprivileged UID/GID 65534 inside the root,
and an isolated loopback network. It takes before/after fingerprints of
existing HashBurst systemd services. No persistent systemd unit is written.
The HVM role uses canonical config, native provision/check, real /health,
two identical verified binary generations, a real RPC port-bind conflict,
reverse-order stop, recovery, and a final native replay. The actual R6
validator identities are used only in loopback-only bootnode endpoint
mappings; those mappings deliberately cannot reach validators. They are
not production bootnode configuration.

Run from a clean exact Installer checkout and already acquired exact HVM
source checkout:

```sh
bash bin/hb-v221-mainnet-observer-host "$INSTALLER_SHA" \
  /root/HB-R4-HVM-Jj30wt/public-stage /absolute/hvm-source --historical-g7
```

The optional --historical-g7 mode consumes the preserved public contract
and QC from the official four-host G7 acceptance (run 41235551083).
Their original ZIP hashes and the certified checkpoint ID are pinned
independently. The observer verifies real historical signatures, but
the original G7 workflow exercised a controlled checkpoint on testnet
host tooling. This is not a live connected production federation.

Alternatively, the optional last two positional arguments are an authorized public TEP
evidence envelope and a separate JSON file containing the independently
admitted evidence_sha256, genesis_id and checkpoint_id. The latter must not
be generated from an untrusted evidence response. The TEP source candidate
at 276ee45a0d0a1eeec3aa8893b96bf2f04a7f2b51 is SHA-locked. It is not yet a
published release or a live connected peer. The canonical TEP process
runs as a second role in the same graph if these inputs are supplied.
Absent evidence, only HVM runs and TEP remains HOLD. No synthetic data
are generated on the host.

Local/CI tests cover strict config/health and real canonical TEP processes
with independently pinned synthetic evidence and an injected dependent
socket bind failure. CI does not start the signed HVM against the production
checkpoint. Only operator evidence can establish real isolated HVM replay,
start, stop, continuity and rollback. The wrapper retains logs and private
stage on all outcomes; no cleanup of other hosts or services is authorized.

Connected mainnet HVM, TEP live federation, final signed TEP artifact binding,
and the complete Full Node host lifecycle remain separate gates. This
increment does not authorize the One-Pass Release script or production apply.
