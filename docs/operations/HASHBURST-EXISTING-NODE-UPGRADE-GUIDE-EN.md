# HashBurst — Existing Node Upgrade

**Status:** Candidate operational supplement; unpublished capabilities explicitly identified.

## 1. Preflight

Record the currently running release, identity, network, persistent journal and service configuration. Confirm sufficient capacity and an encrypted, tested restore. Review the [Operations guide](HASHBURST-DEPLOYMENT-OPERATIONS-GUIDE-EN.md) and verify the new official artifact before changing state.

## 2. Upgrade

Use the version-specific lifecycle procedure, not an installer copied from another release. On v2.2.0 HVM the public guide documents `hb-hvm-lifecycle upgrade`; check its `--help` and supply the verified target, install root and existing identity root. Stage before activation, maintain runtime/state separation and validate the same identity, wallet references, anti-replay journal and health after the change.

## 3. Rollback and stop conditions

If integrity, readiness, identity or state changes unexpectedly, stop activation and use the official compatible rollback. On v2.2.0 see `hb-hvm-lifecycle rollback`. Verify restored state, version and service health; do not recreate or overwrite identities. Never bypass signature or authorization checks to obtain a successful status.
