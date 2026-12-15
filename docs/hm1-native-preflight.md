# HM1 native provisioning boundary

This increment introduces an explicitly invoked installer-side integration for
HashburstMiner source `7a2f0b30b80aa301b2e40d214e11fc90926d57be`.
No service, pool account, wallet, payout or production policy is activated.
RainbowMiner's existing entry point is retained.

- `lib.hm1_adapter.preflight` prepares an advisory-bound credential reference for
  the existing Ed25519 intent contract. AI1 is shadow/advisory, not authority.
  The reference commits to the local credential identifier, full pre-change
  configuration, worker identity, selected preconfigured route and advisory.
- `lib.mining_runtime.provision_hm1` reuses signed staging, durable sequence
  consumption, configuration transaction and recovery. The renderer changes
  only enable flags; all existing credentials, wallet/account fields and
  HTTP/worker settings are preserved. No new pool entries or payout fields are
  written. The selected route must preserve the literal pool user and rig ID;
  cross-account mappings require separate authorized payout equivalence proof.
  Identical user text across providers does not itself prove payout ownership.
  Duplicate endpoints, ambiguous active routes, no-op requests and
  invalid worker/donation/API boundaries fail closed.
- The trusted local process-identity reader must bind the actual miner PID and
  start identity to the expected executable and configuration. Linux has a
  `/proc` helper; macOS process binding/acceptance is not established by this
  increment. HM1 watches the atomic configuration file; no restart, signal
  or write to the native API is used. Acknowledgement requires two stable
  authenticated native summary observations, non-regressing uptime, unchanged
  process identity, worker alias, expected endpoint/algorithm, live connection,
  positive job difficulty and zero donation. Rollback acknowledges restored
  configuration too. Failed recovery retains the durable recovery marker;
  a successful reconciliation requires fresh authorization. Recovery after an
  external process restart does not prove continuity with the pre-crash PID.
- The native adapter is separate from the AI1 v0.1.4 release; the upstream HM1
  acceptance used AI1 source `9f434941baa808611ee6389177b61eefa9a827af`.
  This patch does not change the pinned AI1 artifact or claim collector parity.

## Evidence classes

`tests.test_foundation_hm1_adapter` uses HTTP fixtures for negative boundaries,
signature, expiry, replay, preservation, timeout and durable rollback. These
are unit/integration fixtures, not proof of real runtime behavior.

The `HM1 native signed provisioning (isolated)` CI job checks out the pinned HM1
source, builds it with the accepted native CPU options, records the binary
digest and runs the actual process in a loopback-only network namespace. A
synthetic stratum peer supplies a non-chain job; a second route enables a
successful signed reload and a deliberately non-acknowledging third peer forces
rollback. No production pool, real credentials or authorized payout are used.
The marker `HM1_LOCAL_NATIVE_SIGNED_RELOAD_ROLLBACK=PASS` is emitted only after
both native acknowledgements and verified PID/start identity continuity.

The local native marker is not `R3_HM1_AI1_BINDING=PASS` and is not evidence of
productive mining. Those broader gates remain dependent on official runtime
composition, authorized worker provisioning and integrated acceptance.
