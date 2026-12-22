# R2B.2 — Node v0.2.1 signed runtime acceptance

This gate uses the official signed `HashBurst-Node-v0.2.1.tar.gz` (SHA256
`6c93aa38a4b41ab03734a82d3d28f385853b0a526f8656adca9c9e4d107eec8b`).
The existing release trust anchor, artifact lock, manifest, provenance, SBOM
digest and detached Ed25519 signature are checked before preparation.
The official installer and rollback operate in a fresh root loopback-only
Linux namespace. No host paths, real accounts, production services or
network peers are used.

The test installs the official predecessor v0.2.0 from its pinned tag source
(`05f5a4ece5a2a1eed4ec03731aa0aeaaca123bc4`), not a fabricated previous
release. This source is not an independently signed distributable artifact.
The source-pinned Enrollment vendor ZIP in Node v0.2.1 commit
`4d04740714a29d58e3aaf78f5c3adb2c957bce11` is independently digest-pinned
and checked against its complete inventory before extracting the four
required Python modules. It is not part of the signed Node archive.
Both identities are disposable and encrypted; passphrases are confined to
private PTYs, not command lines, logs, artifacts or environment variables.

The executable release trees and persistent state are separately
snapshotted. The real CLI opens the encrypted identity and reports its
fingerprint, state path and safety flags. A signed read-only probe creates
the predecessor journal; v0.2.1 rejects replay, accepts a distinct probe,
rejects expired and modified envelopes, and the real CLI verifies the
signed ACK/NACK, intent digest and safety flags. Rollback refuses a
disposable interrupted-exploration fixture, then succeeds through the
official rollback script after the fixture is removed. Identity and
journal bytes, file permissions, release trees, and anti-replay behavior
must survive the rollback; duplicate install must not change the selection.
The signed policy requires `automatic_production_apply=false` and
`production_apply_eligible=false`.

## Important scope and status mismatch

The released artifact contains the v0.2.1 package but the live CLI status
currently reports `version=0.1.0-dev2` and `signed_intents=false`.
The actual signed-control commands can be exercised independently of that
metadata. Do not repair a verified archive in-place or silently override
its output. The workflow separates the scoped real runtime, identity and
rollback marker from `NODE_RUNTIME_STATUS_VERSION_CONSISTENCY=HOLD`.
A successful job alone does not clear that HOLD, a full R2B.2/R3 acceptance
or any production authorization. Correct the upstream reporting contract
and verify any newly signed artifact through the official release process
before asserting the full gate. No production enrollment, permanent
application, real worker binding, mining or economic operations are tested.

Local artifact-only check:
```sh
python bin/hb-v221-node-acceptance --cache /path/to/locked/cache --verify-only
```

The CI job runs the complete test; execute the full test only in a dedicated
disposable Linux runner with root and an isolated loopback namespace.
