# HashBurst — Secure Signing and Keystore Handling Guide

## 1. Purpose

This guide defines the canonical public model for secure handling of cryptographic keys, keystores and signing operations in the HashBurst ecosystem.

Its purpose is to prevent secret material from being exposed, copied into unauthorized contexts or confused across different roles.

This guide establishes public operational principles and procedures; it does not document internal topology, credentials, private paths or restricted forensic procedures.

## 2. Key model and role separation

Keys must be classified according to their function and kept separate.

The primary classes include:

- founder or higher-authority keys;
- validator keys and operational node identities;
- release-signing keys, when applicable;
- automation keys or credentials with limited privileges;
- public keys and identifiers intended for distribution.

A key assigned to one role must not be reused for another role merely for operational convenience.

Role separation reduces the impact of compromise and makes attribution of cryptographic operations clearer.

## 3. Non-export principle

Private keys must remain within their intended custody boundary.

When an operation can be completed locally by the authorized component, the private key must not be exported to other hosts, repositories, CI/CD pipelines, ticketing systems, documentation or collaboration tools.

Node enrollment, configuration or verification must not require export of founder or validator private keys.

Procedures should prefer exchanging public keys, fingerprints, signed challenges or other verifiable elements that do not disclose the secret.

## 4. Secure generation

Keys must be generated using appropriate cryptographic tools and a secure source of randomness.

Generation should occur on the system or device intended to hold the key whenever the operational model permits.

The procedure should record key type, purpose, public identifier, creation date and applicable policy without recording private material.

Test keys, examples or placeholders must not be promoted automatically to operational keys.

## 5. Custody and keystores

A keystore must protect private material both at rest and during use.

The custody solution may be a protected software keystore, key-management service, HSM or another mechanism approved by the applicable policy.

The choice should consider at least:

- sensitivity and role of the key;
- need for automated or manual access;
- ability to restrict use without exporting the key;
- backup and recovery;
- auditability;
- rotation and revocation.

A keystore must not be treated as an ordinary file to distribute among systems.

## 6. Filesystem permissions and ownership

When cryptographic material is stored on a filesystem, access, ownership and permissions must follow least privilege.

Only the authorized service identity or operator should be able to read required private material.

Sensitive directories and files must not be globally readable.

Permissions should be checked before key use and after restore, migration or service changes.

Exact paths, accounts and modes may depend on the platform and must be defined by authorized operational configuration.

## 7. Secrets and repositories

No private key, seed phrase, password, sensitive token or unprotected keystore content may be committed to a Git repository.

The same prohibition applies to:

- commits and branches;
- issues and pull requests;
- fixtures and test data;
- example files;
- documentation;
- build artifacts;
- caches;
- logs.

Configuration templates must use clearly non-secret placeholders.

Removing a secret in a later commit does not automatically make an already published secret safe; exposure should trigger consideration of rotation or revocation.

## 8. Secrets and CI/CD

CI/CD pipelines must not print private material into logs.

When a credential is required, it must be supplied through the authorized secret-management mechanism with minimum scope and limited lifetime when possible.

Pipelines must avoid:

- echoing secrets;
- shell tracing while credentials are in use;
- uploading keystores as artifacts;
- copying secrets into unauthorized persistent workspaces;
- sharing one credential across independent roles.

The ability to read a repository must not automatically imply the ability to sign a release or operate as a validator.

## 9. Founder key boundary

Founder or higher-authority keys represent a boundary distinct from ordinary node operations.

Routine installation, enrollment, health checks, upgrade and rollback must not require export of the founder private key.

Use of a founder key, when required by a specific policy, must be explicit, limited to the authorized purpose and separated from ordinary automation.

Public documentation must not contain the associated secret material.

## 10. Validator and node identity boundary

Each validator or node must use the identity defined by authorized configuration.

Validator or identity private keys must not be copied between nodes merely to simplify deployment.

The public identity may be recorded, compared or used for enrollment verification; private material must remain within its custody boundary.

A restore must not accidentally create two operational nodes with the same private identity when policy requires unique identities.

## 11. Release signing

When release signing is adopted, it must use a dedicated key separate from founder, validator and node-identity keys.

The signature must refer to a clearly identified object, such as a tag, manifest or artifact with a defined digest.

Policy must specify:

- which object is signed;
- which identity or key is authorized to sign;
- how the public key or trust anchor is distributed;
- how the signature is verified;
- how rotation and revocation are handled.

A valid signature establishes only the properties defined by its signature scheme and policy; it does not automatically replace every other release verification.

## 12. Release v2.2.0 and absence of a signature

HashBurst Node Installer `v2.2.0` must be treated according to its actually verified provenance.

The annotated `v2.2.0` tag points to source commit:

`6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

The verified tag does not contain a cryptographic signature.

This guide therefore does not retroactively attribute a signature to v2.2.0 and does not describe that release as signed.

Future signing policies may strengthen later releases without retroactively changing the historical properties of v2.2.0.

## 13. Signature verification

When a signature is applicable, verification must identify at least:

- signed object;
- verified digest or content;
- signature;
- expected public key or identity;
- authorization policy;
- verification result.

The mere presence of a signature file is insufficient.

The verifier must establish both that the signature is cryptographically valid and that the signer is authorized for the specific object.

When policy requires a signature:

    SIGNATURE_REQUIRED=yes
    SIGNATURE_VALID!=yes
    => FAIL_CLOSED

## 14. Backup and recovery

Key backup must be appropriate to the sensitivity of the associated role.

A backup must protect confidentiality, integrity and availability without creating uncontrolled copies.

The recovery procedure must be testable without publishing the secret and must define who is authorized to activate it.

Restore must preserve ownership, permissions, access policy and the association between key and identity.

Successfully restoring a file does not automatically mean that the operational identity is ready for use; policy-required checks must also complete.

## 15. Rotation and revocation

A key must be rotatable when policy expires, a role changes, the custody system is replaced or compromise is suspected.

Rotation must clearly distinguish old and new identities and update applicable trust anchors or public references.

A compromised key must not simply be copied into a new keystore.

When a revocation mechanism is available, it must be used according to policy.

Systems should avoid accepting a revoked or superseded key indefinitely.

## 16. Incident response

Possible exposure of private material must be treated as a security event.

Actions should include, according to role and applicable policy:

1. stop further dissemination;
2. identify the key and its scope;
3. determine where material may have been copied;
4. suspend or revoke use when necessary;
5. generate a new key within a secure boundary;
6. update trust and authorization;
7. verify dependent systems;
8. retain non-secret evidence of the incident and remediation.

An exposed secret must not be considered safe again merely because a public file was deleted.

## 17. Audit and records

Audit should record useful events and metadata without recording private material.

Records may include:

- key identifier;
- public fingerprint;
- role;
- requested operation;
- signed object;
- digest;
- result;
- timestamp;
- authorized identity requesting the operation, when applicable.

Logs must avoid secrets, passwords, seed phrases, keystore contents and private keys.

Access to logs must follow their security classification.

## 18. Operational checklist

Before using a key or keystore, verify that:

- the key role is defined;
- the key is separated from other cryptographic roles;
- private material remains within the authorized boundary;
- ownership and permissions are correct;
- repositories, logs and artifacts contain no secrets;
- automation uses minimum privileges;
- backup and recovery are defined;
- rotation and revocation are possible;
- applicable signatures are verified against the authorized identity;
- absence of a signature is not represented as a valid signature;
- audit and incident response do not require disclosure of the secret.

If a mandatory custody, authorization or verification requirement cannot be established, the operation must terminate fail-closed.
