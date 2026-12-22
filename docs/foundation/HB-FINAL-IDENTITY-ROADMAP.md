# HB-FINAL — Foundation identity integration
Status: approved design direction; implementation and legal acceptance pending.

## Scope / Ambito
Preserve v2.2.0 composition and PR43 runtime integration. HIK (.hbks) is a locally encrypted portable identity container, not a consensus change. Separate Ed25519 identity, HVM secp256k1, TEP, personal IPFS/IPNS keys and scoped worker/API credentials. No founder, validator or shared swarm secrets. AES-256-GCM, Argon2id, versioned envelope, RFC 8785 signed payloads. External wallet references allowed. Never upload plaintext keystore.
Identita portabile non custodial, chiavi distinte, esportazione e ripristino locali. Nessuna chiave infrastrutturale nel keystore.

## Workstreams
- Orchestrator v0.2.0: SHA-locked tasks, dependency DAG, durable checkpoints, actual test evidence, no automatic production mutation.
- HIK v1: schema, crypto implementation, cross-platform vectors, tamper rejection, local backup restore.
- Foundation Enrollment: verified legacy entitlement, free enrollment, challenge response, issuer-signed stakeholder attestations, revocation, replay protection.
- Wizard IT/EN: explain services, rights and obligations, separate contractual acceptance and privacy choices, local key generation, staged rotation, encrypted download and restore.
- Maintenance/enhancement agent: scoped read and proposed patches, CI evidence; no autonomous production apply.
- Management agent: scoped user/worker reconciliation, entitlement and accounting reports; no private key access, no autonomous payouts or revocation.

## Legal boundary
Historical PHP and enterprise ToS dated 2024-12-23 are procedural references, not adopted terms. Do not inherit 20% royalty, ten-day permanent disconnection, enterprise operator or jurisdiction. MIT license applies only to covered software; service terms cannot remove granted MIT rights. Foundation operator, contribution thresholds, fees, privacy controller, retention and dispute rules require approval.
Active stakeholder status depends on verified contribution under approved policy; inactivity must not erase ownership or accrued rights. No automatic equity or financial entitlement.
Acceptance: exact versioned IT/EN documents, canonical signed challenge, nonce, UTC, issuer countersignature, protected archive, optional independent timestamp and privacy-preserving HVM commitment. Not automatically a qualified electronic signature.

## Documentation deliverables
Update canonical architecture and technical documentation IT/EN, deployment/operations and secure signing/keystore guides IT/EN, user enrollment guide and agent runbooks. Preserve historical release documentation; label new capabilities pending until tested.

## Gates
HIK_ENCRYPTED_EXPORT, HIK_CROSS_PLATFORM_IMPORT, HIK_PRIVATE_KEY_BOUNDARY, HIK_BACKUP_RESTORE, FOUNDATION_CHALLENGE_AUTH, FOUNDATION_STAKEHOLDER_CERTIFICATE, FOUNDATION_LEGACY_FREE_ENROLLMENT, ENROLLMENT_WIZARD_IT_EN, ENROLLMENT_FORENSIC_EVIDENCE, ENROLLMENT_HVM_ANCHOR, LEGACY_CREDENTIAL_REVOCATION.
No gate is asserted by this document. The technical distribution scope is independent of individual stakeholder onboarding, live authority references and Foundation governance/terms. Those user-operated capabilities require their applicable checks before activation; no such evidence is required merely to build and distribute verified software. Keep official signing, deployment and cleanup blocked until their own technical/evidence/authorization gates. No additional signing-host diagnostics.
