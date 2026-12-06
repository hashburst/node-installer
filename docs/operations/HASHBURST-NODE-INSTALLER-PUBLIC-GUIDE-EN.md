# HashBurst Node Installer — Public Guide EN

**Document:** C6 — Node Installer Public Guide
**Language:** English
**Status:** public operational documentation
**Documented line:** HashBurst Node Installer v2.2.0

## 1. Purpose

This guide describes the public use of **HashBurst Node Installer v2.2.0** to install and manage an HVM runtime from published and verified releases. The model separates release authority, node-specific configuration, public identity, service, and lifecycle.

This guide does not replace network authorization policies and does not provide identities, bootnodes, checkpoints, private keys, or validator authority.

## 2. Version and historical boundary

The documented production line is **v2.2.0**. The Node Installer release source commit is `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`.

The **v2.1.x** line remains historical; `v2.1.6` is the final distribution of the preceding line. The repository `install.sh` still explicitly identifies version `2.1.6` and must not be presented as the v2.2.0 HVM production entry point.

## 3. v2.2.0 operational model

The production flow consists of distinct boundaries:

1. release acquisition and verification;
2. verified staging;
3. promotion into a local immutable release store;
4. authorized HVM configuration;
5. local public-identity binding;
6. service-definition generation;
7. administrative service activation;
8. health/readiness verification;
9. upgrade or rollback only to already verified releases.

Each step must fail closed when an integrity, provenance, configuration, or identity constraint does not match.

## 4. Production commands

The v2.2.0 release exposes these production commands:

- `hb-hvm-release` — HVM release acquisition and verification;
- `hb-hvm-install` — atomic promotion of a verified release;
- `hb-hvm-configure` — deterministic Mainnet/Testnet configuration;
- `hb-hvm-enroll` — binding of already-existing public identities;
- `hb-hvm-service` — service-definition generation;
- `hb-hvm-health` — read-only runtime verification;
- `hb-hvm-lifecycle` — upgrade and rollback between verified releases.

Use `--help` on the installed version's command for the effective CLI contract.

## 5. Prerequisites and platform

Use only environments explicitly supported by the release. Running a Linux installer inside a VM, subsystem, or container does not establish native Windows or macOS support.

The release consumer requires standard tools including `curl`, `sha256sum`, `tar`, `openssl`, `awk`, `grep`, `cmp`, and `mktemp`. Administrative privileges are required only for operations that modify system paths or services.

## 6. Release acquisition and verification

The release must originate from the official HashBurst publication. Before installation, verify version, manifest, provenance, SHA-256 checksums and, when required by the consumed package, the distribution signature.

The `hb-hvm-release` consumer verifies the production HVM package, expected Ed25519 trust anchor, `SHA256SUMS.sig`, `SHA256SUMS`, `SOURCE_COMMIT`, and required artifacts before publishing verified staging.

A mismatch must stop the operation:

```text
INTEGRITY_OK != yes => FAIL_CLOSED
PROVENANCE_OK != yes => FAIL_CLOSED
```

## 7. Verified staging

Conceptual example using an operator-selected path:

```sh
hb-hvm-release --stage-dir /srv/hashburst/staging
```

Staging is published as verified only after all checks complete. Do not manually modify verified files and do not turn unverified staging into installation input.

## 8. Atomic installation

`hb-hvm-install` accepts verified staging and an operator-selected local root:

```sh
hb-hvm-install \
  --verified-stage /srv/hashburst/staging/<RELEASE_TAG> \
  --install-root /srv/hashburst/hvm
```

The command promotes the release under `releases/<TAG>` and manages `current` and `last-known-good` pointers. Release directories are treated as immutable after promotion.

The filesystem installation does not start, restart, or enable services.

## 9. Mainnet and Testnet configuration

`hb-hvm-configure` supports `mainnet` and `testnet` and binds Chain IDs `4735489` and `4735490`, respectively.

Structural example:

```sh
hb-hvm-configure \
  --install-root /srv/hashburst/hvm \
  --config-root /etc/hashburst-hvm \
  --runtime-config-source /path/to/authorized-node-config.json \
  --network mainnet
```

Runtime configuration is node-specific and must originate from the appropriate authority. Do not copy another node's configuration.

## 10. Data the installer does not invent

The Node Installer must not synthesize network-authority data. In particular it does not invent:

- `node_id`;
- `peer_id`;
- bootnodes;
- genesis/checkpoints;
- validator identity;
- consensus keys;
- operational private keys.

When such data is required, it must come from the authorized configuration or custody path.

## 11. Local enrollment

`hb-hvm-enroll` binds **already-existing public identities** to the configuration. It does not generate or export private keys, perform validator enrollment, contact a control plane, or submit blockchain transactions.

Conceptual form:

```sh
hb-hvm-enroll \
  --network mainnet \
  --config-root /etc/hashburst-hvm \
  --identity-root /var/lib/hashburst-hvm/identity \
  --node-id <PUBLIC_NODE_ID> \
  --peer-id <PUBLIC_PEER_ID> \
  --tep-public-key <PUBLIC_TEP_KEY>
```

Do not place secrets in shell history, documentation, or logs.

## 12. System service

`hb-hvm-service` generates a service definition only after verifying the binding among release, configuration, and identity.

Unit generation is distinct from activation: the command must not be interpreted as proof that the service is already enabled, started, or healthy. The administrator applies the definition according to the supported platform procedures.

## 13. Health and readiness

An `active` process does not automatically mean a ready node.

`hb-hvm-health` is a read-only verifier that compares release, runtime digest, Chain ID, configuration, identity, service, and runtime telemetry. Readiness also requires coherent peer state and chain progress.

Full state recovery can take substantially longer than process startup. Automation must therefore wait for a verified completion condition rather than an arbitrary fixed delay.

## 14. Upgrade

Before an upgrade, the target release must already be installed and verified.

Pattern:

```sh
hb-hvm-lifecycle upgrade \
  --install-root /srv/hashburst/hvm \
  --target-release <VERIFIED_RELEASE_TAG> \
  --identity-root /var/lib/hashburst-hvm/identity
```

The lifecycle manager atomically updates release pointers and preserves identity and anti-replay state. It does not automatically restart the service.

## 15. Rollback

Rollback selects only an already verified release. Without an explicit target it may use `last-known-good` when available.

```sh
hb-hvm-lifecycle rollback \
  --install-root /srv/hashburst/hvm \
  --identity-root /var/lib/hashburst-hvm/identity
```

Rollback does not authorize unverified artifacts, alter network authority, or replace identity or anti-replay state.

## 16. Security and key custody

Node installation does not require export of the founder private key or validator private keys.

Keep these boundaries separate:

- release verification;
- authorized configuration;
- node identity;
- private keys;
- service activation;
- health/readiness.

Never publish seeds, mnemonics, private keys, keystore passwords, or signing material in repositories, CI logs, artifacts, or documentation.

## 17. Fail-closed troubleshooting

On error, identify the failed boundary before repeating the operation.

```text
DIGEST_MISMATCH          => STOP
SOURCE_COMMIT_MISMATCH   => STOP
UNVERIFIED_RELEASE       => STOP
CHAIN_ID_MISMATCH        => STOP
IDENTITY_MISMATCH        => STOP
RUNTIME_NOT_READY        => DO_NOT_DECLARE_READY
```

Do not repair a mismatch by manually replacing checksums, identity bindings, or configuration with unauthorized values.

## 18. Operational checklist

Before declaring an installation complete:

- official release identified;
- integrity and provenance verified;
- staging verified;
- release promoted into the immutable store;
- node-specific configuration validated;
- public identity bound without exporting private keys;
- service generated and activated according to the platform;
- Chain ID verified;
- health/readiness completed;
- peer state and chain progress coherent;
- rollback path to a verified release available.

For verification/provenance and secure key custody, refer to C3 and C4 respectively; for public Mainnet/Testnet profiles, refer to C5.
