# R4 — scoped v2.2.0 source preservation and inactive composition

The pinned v2.2.0 tag peels to `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`,
tree `3f1cec955fbf1d9becf5ba4fb1a6403708bca403`. The gate compares
all previously tracked files outside historical archive and documentation
trees, except the reviewed additive installer dispatch and CI extensions.
Protected runtime trees are compared exactly, including Git modes, and the
legacy installer body must remain byte-identical. Archive/history and
documentation are outside this scoped marker and require their own review.

The R4 test uses the real signed Node v0.2.1 and locked TEP, AI1 and WebApp
archives. In a disposable workspace it creates two inactive generations
using the official bootstrap, verifies exact prepared bytes and modes,
refuses a tampered-archive upgrade and an unauthorized rollback receipt,
then verifies successful selection rollback and unchanged generation contents.
This is inactive composition, not a simultaneous live Full Node runtime
or productive mining acceptance.

The candidate record is **non-operative evidence** from the upstream Node
v0.2.2 unsigned candidate CI, not a change to the trusted artifact lock
or a substitute for official release bytes. No production authorization
is granted. Final reconciliation remains HOLD until independently signed
release, status verification and new binding acceptance. R3 production
account/payout ownership and the integrated acceptance marker remain open.

## R4 integrated isolated coexistence

The next gate executes the exact locked Node v0.2.1 signed package, TEP
v1.0.0-mainnet bundle's testnet peer, WebApp Core v2.0.0 browser, official
AI1 v0.1.4 shadow CLI, and accepted HM1 source build together in a fresh
Linux loopback-only network namespace. The unprivileged TEP peer and
browser remain alive while the root harness observes the disposable Node
identity and authenticated HM1 runtime and executes the AI1 shadow plan.
A second actual TEP signed challenge and browser network selection verify
continued health; the original HM1 process and route, its config, Node
identity/state, installed runtime and all four inactive package trees must
remain unchanged. The shadow plan is NOT signed/applied. No upgrade or
rollback is repeated by this new gate. Existing standing CI is unchanged
except for the added checks.

Successful execution emits only
`R4_FIVE_RUNTIME_ISOLATED_COEXISTENCE=PASS` and
`R4_CROSS_RUNTIME_STATE_AND_SHADOW_PRESERVATION=PASS` for the newly tested
scope. Registration, pool and AI1 history/market fixtures do not establish
external account or payout ownership; TEP is testnet-only and the WebApp
is not deployed. The gate cannot authorize production. An isolated
coexistence PASS cannot alone establish `R2B2_R3_ACCEPTANCE_COMPLETE`.

### Node v0.2.2 successor (record, not promotion)

Node source PR #20 merged at `11945acfc19c7ebf02aff1cfc3f298de641d68fd`
(main CI 50024777428). Candidate
`f8e0734ed877d9187b15cf3bfe85cd3c40eb29b5` passed isolated upgrade/rollback,
identity and anti-replay preservation, live status and official AI1 shadow
in [run 50025574574](https://github.com/hashburst/node/actions/runs/50025574574),
job 154209765890. The existing candidate evidence JSON records the
candidate artifact ZIP digest and retains the prior candidate. Signature
was not authorized/tested. Keep v0.2.1 as the only active binding, leave
automatic production apply disabled, and wait for an official signature,
public verification and new technical binding acceptance. Stakeholder proof
collection is not a technical distribution prerequisite. The isolated
acceptance does not substitute for authorized real registration,
account/payout ownership, or a full-node bootstrap.
