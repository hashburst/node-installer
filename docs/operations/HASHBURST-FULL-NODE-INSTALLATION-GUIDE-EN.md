# HashBurst — Full Node Installation

**Status:** Candidate operational supplement; unpublished capabilities explicitly identified.

## 1. Requirements and release boundary

Check the supported platform, dependencies, storage, time synchronization, network and authorized node role. Follow the [Installer public guide](HASHBURST-NODE-INSTALLER-PUBLIC-GUIDE-EN.md) for v2.2.0 HVM. Do not execute the historical live install.sh path as if it were the new Full Node bootstrap.

## 2. Composition candidate

The v2.2.1 candidate preserves HVM, HB-Files and aggregator and uses an artifact lock for Node, TEP, AI1 and WebApp. In a disposable supported environment, the reviewed source exposes `./install.sh --stage-v221 --cache "$CACHE" --fetch` and `./install.sh --prepare-v221 --cache "$CACHE" --target "$NEW_TARGET"` (new target, existing parent). These prepare inactive files, not a production installation. The official `--bootstrap-v221` interface and final signed package must be verified against the published release before any real deployment; never assemble unrelated packages manually.

## 3. Acceptance and recovery

Only the signed release, verified backup/restore, authorized identity and service configuration permit the designated bootstrap. Check installed versions/digests, service readiness, API, ledger/network, storage, identity and persistent state. Preserve the last known good release and recovery records. Mining and economic destinations need separate authorization; automatic production apply remains off.
