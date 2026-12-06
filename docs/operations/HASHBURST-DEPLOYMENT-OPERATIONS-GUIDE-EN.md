# HashBurst Deployment & Operations Guide

## English edition

**Baseline:** HashBurst Node Installer v2.2.0  
**Release source commit:** `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

## 1. Purpose and scope

This guide defines the canonical operational process for deployment, activation, verification, routine operation, upgrade, rollback, recovery and controlled decommissioning of a HashBurst node.

The procedure covers release acquisition and verification, authorized configuration, local enrollment, identity binding, service activation, and health and readiness checks.

The guide is intentionally separated from the internal history of development gates, forensic evidence and restricted infrastructure administration procedures.

## 2. Operational principles

Every HashBurst deployment must be reproducible, verifiable and attributable to an authorized release.

Operations must follow these principles:

- verifiable artifact provenance;
- integrity verification before activation;
- separation between immutable artifacts and local configuration;
- least privilege;
- local custody of cryptographic identities;
- explicit service activation;
- health and readiness verification;
- controlled rollback capability;
- preservation of information required for recovery.

## 3. Prerequisites

Before deployment, verify that the system satisfies the requirements of the Node Installer release being used.

At minimum, the following must be available:

- supported operating system;
- authorized administrative access;
- connectivity required by the node role;
- sufficient disk space;
- integrity verification tools;
- reliable time configuration;
- installation and runtime directories with appropriate ownership and permissions.

The operator must know the intended role of the node and use only configurations compatible with that role.

## 4. Release acquisition

The release must be acquired exclusively through the official channel defined by the HashBurst project.

The operator must precisely identify:

- release version;
- source repository;
- authorized source commit or reference;
- expected artifact;
- any associated integrity or provenance manifest.

For this edition of the guide, the operational baseline is **HashBurst Node Installer v2.2.0**, associated with source commit:

`6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

## 5. Provenance and integrity

Before installation, verify that the acquired artifact corresponds to the provenance declared by the release.

When SHA-256 digests, manifests or other verification metadata are published, they must be checked before executing the artifact.

An artifact that fails integrity verification must not be installed or activated.

Provenance verification does not replace integrity verification, and integrity verification does not replace provenance verification. Both contribute to the deployment authorization decision.

## 6. Immutable release store

Verified artifacts should be retained in a local release store treated as immutable.

A release that has already been verified must not be modified in place.

Updates and corrections must be introduced as a new release or new verifiable artifact, keeping the previous and subsequent versions distinguishable.

This model enables deterministic rollback and simplifies subsequent verification.

## 7. Authorized configuration

Node configuration must remain separate from release artifacts.

Before activation verify:

- node role;
- selected network;
- network parameters;
- required endpoints;
- data directories;
- ownership;
- permissions;
- startup policy;
- release-specific configuration.

Do not reuse configurations from different environments without explicitly verifying their compatibility.

## 8. Enrollment and identity binding

Enrollment associates the installed instance with its operational identity according to the model defined by the release.

Identity binding must be performed locally without exporting private keys.

Founder keys, validator keys and private node identities remain under the custody defined by their respective operational policies and must not be incorporated into public release artifacts.

Public documentation may describe enrollment and its verification procedures without exposing confidential cryptographic material.

## 9. Installation

Installation must use the verified artifact and authorized configuration.

Before modifying an existing installation:

1. identify the active version;
2. verify service status;
3. preserve data required by the recovery strategy;
4. verify availability of the previous release when rollback is required;
5. apply the new release according to the official procedure.

Installation must not implicitly authorize activation of services that are not intended for the node.

## 10. Service activation

After installation, services must be explicitly activated according to the node role.

Verify separately:

- loaded configuration;
- service enabled when required;
- service active;
- absence of immediate startup errors;
- availability of required endpoints.

Process startup alone is not proof of readiness.

## 11. Health and readiness

Post-deployment verification must distinguish process health from operational readiness.

Checks may include, according to the node role:

- service state;
- health endpoint;
- readiness endpoint;
- network connectivity;
- synchronization;
- availability of expected APIs;
- peer state;
- chain progression where applicable.

A node should be considered operational only when the checks required for its role have been satisfied.

## 12. Post-deployment verification

After activation record at least:

- installed version;
- release reference;
- integrity verification result;
- configuration or operational profile used;
- final service state;
- health and readiness results;
- operation timestamp.

Public reports do not need to include credentials, private keys or other secrets.

## 13. Routine operations

Routine management should favor observable and reversible operations.

Typical activities include:

- checking service state;
- checking disk space;
- checking synchronization;
- checking connectivity;
- reviewing logs;
- checking endpoints;
- log rotation when required;
- checking installed versions.

Manual modification of release artifacts should be avoided.

## 14. Logging and observability

Logs must support operational diagnosis without becoming a channel for secret disclosure.

Avoid logging:

- private keys;
- credentials;
- authentication tokens;
- signing material;
- confidential information not required for diagnosis.

Retention must be proportionate to operational needs and applicable policies.

## 15. Upgrade

Every upgrade must be treated as a transition between two identifiable releases.

Before upgrading:

1. verify the new release;
2. check its provenance and integrity;
3. verify prerequisites;
4. identify the currently active release;
5. prepare the rollback path;
6. preserve required data.

After the upgrade, repeat all health and readiness checks required for the node role.

## 16. Rollback

Rollback must return the node to a previously verified and compatible release.

Rollback must not depend on artifacts that were modified after verification.

After restoration:

- verify the version actually running;
- verify services;
- verify health and readiness;
- verify data consistency;
- record the result of the operation.

Rollback is an operational recovery procedure and does not replace analysis of the cause that made restoration necessary.

## 17. Recovery

Recovery procedures must preserve the distinction between software, configuration, data and cryptographic identities.

Recovery must use reliable copies consistent with the node role.

Before returning the node to service verify:

- release integrity;
- configuration;
- ownership and permissions;
- data availability;
- local identity;
- service state;
- health;
- readiness.

## 18. Operational security

Administrative access must follow the principle of least privilege.

Private keys must not be transferred or included in deployment artifacts unless a specific architecture explicitly requires it and a dedicated secure procedure is defined.

Sensitive operations must keep the following separated:

- code;
- release artifacts;
- configuration;
- identities;
- credentials;
- signing material;
- runtime data.

Public procedures must not depend on knowledge of HashBurst's internal infrastructure topology.

## 19. Node decommissioning

Decommissioning must be intentional and verifiable.

Before final removal:

1. stop services;
2. verify that the node no longer performs its assigned role;
3. preserve data required by policy;
4. revoke or disassociate identities where required;
5. remove credentials that are no longer required;
6. handle residual data according to applicable policy;
7. record completion of the procedure.

Removing software does not automatically revoke the node identity.

## 20. Operational checklist

Before considering a deployment complete verify:

- official release identified;
- provenance verified;
- integrity verified;
- artifact retained without modification;
- authorized configuration applied;
- enrollment and identity binding completed where required;
- cryptographic identities maintained under appropriate custody;
- services correctly installed;
- services active;
- health verified;
- readiness verified;
- final version recorded;
- rollback path available where required;
- recovery information available;
- no secrets included in public operational documentation.

This checklist represents operational completion of the deployment, not a reconstruction of the internal history of development gates.
