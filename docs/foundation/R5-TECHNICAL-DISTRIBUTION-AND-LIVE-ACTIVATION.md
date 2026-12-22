# Technical distribution and connected mainnet operation

Installer v2.2.1 composes the pinned official components. Distribution and
connected mainnet activation are separate decisions. The accepted runtime
baseline is recorded in `distribution/V221-FULLNODE-TECHNICAL-ACCEPTANCE.json`.
Changes outside the release/evidence overlay invalidate reuse of that baseline.

The private host tests established an isolated nine-role lifecycle and a
persistent seven-role start, stop, restart, identity continuity and failure
rollback. HM1 and AI1 remain in standby in the persistent profile. The official
signer must validate the retained evidence and exact portable inputs before
signing. The signed Installer binds the portable archive digest; signatures
do not authorize productive operation.

The TEP v1.0.1-mainnet-observer checks the historical checkpoint and quorum.
It is not a live federation participant. Legacy TEP transport is separate.
The HVM isolated observer verifies signed runtime bytes and native ledger
replay; connected mainnet is not certified by these tests.

Connected HVM, live TEP federation, productive mining, stakeholder enrollment
and payout authorization remain independent capabilities. A signed technical
release must not represent those capabilities as accepted. Automatic production
application remains disabled. No private host paths, logs, identity data or
credentials are published.
