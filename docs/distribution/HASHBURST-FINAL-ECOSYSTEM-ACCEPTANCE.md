# HashBurst Final Ecosystem Acceptance Record

**Phase:** F5 — Final Ecosystem Acceptance Record  
**Status:** CLOSED_ACCEPTED  
**Repository:** `hashburst/node-installer`  
**Base main commit:** `fd5825176edec6ab6b0c0d1fd2f4dbe009dba773`

## 1. Purpose

This record closes the post-E8 ecosystem acceptance sequence without
reopening or mutating previously accepted release, production,
federation, WebApp, security, or Phase C boundaries.

F5 is an acceptance and release-binding record. It is not a deployment,
runtime mutation, release promotion, key-management, or historical
release-rewrite operation.

## 2. Phase E release consolidation

Phase E remains closed.

- E5 Component Release Manifest:
  `c4bc344b99a694d3ee88eb21a4f5670fd91c48af`
- E8 Ecosystem Release Index:
  `b6d1b4f001bb00d925a343044f8f988d01bf5aeb`

F5 does not replace E5 or E8 and does not rewrite their component
classification or release authority.

## 3. F1 — Ecosystem Release Reconciliation

**Result:** PASS / CLOSED

F1 established that the E5 and E8 records are incorporated into the
canonical Node Installer main history.

No deployment or repository mutation was required for the acceptance
result.

## 4. F2 — Production Federation Acceptance

**Result:** PASS / CLOSED_ACCEPTED

The production HVM federation was accepted 4/4.

Acceptance established:

- runtime identity: 4/4 PASS;
- mainnet service active/enabled: 4/4 PASS;
- local API topology: 4/4 PASS;
- P2P listener topology: 4/4 PASS;
- private-key boundary: 4/4 PASS;
- federation runtime acceptance: 4/4 PASS.

Canonical HVM binding:

- release: `v1.0.1-mainnet`
- source commit: `95c1317d5095221b1f0609dac54484c129f513e3`
- runtime SHA-256:
  `180c95e92d150cec96e08fc03a938e3c3bd6f903a7e08666df1ffcc6c3a6f296`

F2 was read-only. No service/configuration mutation, deployment, or
private-key access was performed.

## 5. F3 — Public Ecosystem Acceptance

**Result:** PASS / CLOSED_ACCEPTED

The canonical public HVM EVM surface was accepted with:

- HTTPS reachability: PASS;
- chain ID: `4735489` / `0x484201`;
- client identity: `HashBurst/HVM-Network/EVM-Cancun`;
- public chain liveness: PASS;
- public block read: PASS;
- RPC repeatability: PASS.

F3 did not mutate infrastructure, federation, or WebApp state.

## 6. F4 — Residual Component Classification

**Result:** PASS / CLOSED_CLASSIFIED

### HashBurst Node v0.1.0-rc2

Classification: **KEEP_RC**

The RC remains explicitly non-stable and non-promoted:

- stable: false;
- mainnet: false;
- production_apply: false;
- permanent_apply: false.

F5 does not promote the Node RC.

### Mining Accelerator / AI1

Classification: **SEPARATE_RELEASE_TRACK**

Mining Accelerator / AI1 remains an independently versioned component
and is not retroactively inserted into the E8 stable release set.

### HB-Files / private IPFS

Classification: **INTEGRATED_CAPABILITY**

HB-Files/private-IPFS is a role-dependent integrated production
capability. Its materialization on selected fleet members does not imply
a standalone E8 release or a 4/4 federation requirement.

### Replication

Classification: **INTEGRATED_CAPABILITY_FAIL_CLOSED**

Replication remains opt-in/role-dependent and is not globally or
automatically enabled by this record.

## 7. Security follow-up

F4 discovery identified a historical test-token reference in existing
material.

This F5 record deliberately does **not** reproduce the credential value.

The reference is recorded as a non-blocking security-hygiene follow-up:
verify whether the historical test credential remains valid, revoke it
if necessary, and redact it from any public-facing documentation.

This follow-up does not alter the already established F1-F4 acceptance
results.

## 8. Immutable boundaries

F5 explicitly records:

- runtime mutation: NO;
- federation mutation: NO;
- WebApp mutation: NO;
- Phase C mutation: NO;
- release promotion: NO;
- private-key access: NO;
- retroactive historical tag re-signing: NO.

Previously accepted WebApp/D6, Phase C, HVM production, TEP and Phase E
release gates are not reopened by F5.

## 9. Final ecosystem acceptance

The following acceptance chain is closed:

```text
Phase E = CLOSED
F1 Ecosystem Release Reconciliation = PASS / CLOSED
F2 Production Federation Acceptance = PASS / CLOSED_ACCEPTED
F3 Public Ecosystem Acceptance = PASS / CLOSED_ACCEPTED
F4 Residual Component Classification = PASS / CLOSED_CLASSIFIED
F5 Final Ecosystem Acceptance Record = CLOSED_ACCEPTED
```

The final record binds the accepted release state, HVM production
runtime identity, public-chain acceptance and explicit residual-component
classifications without promoting, rewriting or redeploying any
component.
