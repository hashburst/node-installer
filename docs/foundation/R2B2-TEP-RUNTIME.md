# R2B.2 — TEP release consumer and isolated native protocol peer

The official v1.0.0-mainnet bundle is pinned by the existing artifact lock.
The consumer verifies its exact outer SHA-256, the nested archive, provenance
and SPDX document SHA-256 values, source commit and release identity, and
the complete set of 49 SBOM member hashes. Only bounded regular files and
directories are admitted; no untrusted archive extraction is used by the
probe. Inactive preparation refuses a TEP bundle that fails this validation.
These are digest-bound provenance checks, not independent verification of
a detached TEP release signature. The outer bundle does not contain one.

The released executable `tools/testnet_peer_v040.py` exposes the explicit
`v0.4.0-testnet` health profile. The isolated probe runs those verified bytes
as an unprivileged user in a loopback-only network namespace. A fresh private
temporary state directory is separate from the executable. It verifies
health identity, a random signed Ed25519 challenge, invalid nonce rejection,
absence of production genesis binding, key mode, identity persistence across
restart and distinct identities for separate state. It discards the temporary
state after the test. It never uses existing operator keys or writes a service,
genesis, enrollment or ledger; the legacy onboarding path is unchanged.

`bin/hb-v221-tep-probe --cache CACHE` verifies the artifact without running it.
`--isolated-probe` requires the network and privilege boundary described
above. Marker `R2B2_TEP_OFFICIAL_TESTNET_PEER_CHALLENGE_RESTART=PASS` is scoped
to this released peer, not the production federation, canonical TEP address
binding, network-wide finality, enrollment or mainnet acceptance. A separately
authorized canonical identity/network configuration and signature evidence
are prerequisites for those gates. No production service is activated.
