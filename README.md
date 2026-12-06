# HashBurst Node Installer v2.2.0

HashBurst Node Installer is the production installation and lifecycle layer for
deploying an authorized HashBurst node from published release artifacts.

Version 2.2.0 introduces the production HVM release flow validated through the
Node Installer production acceptance process.

## Production installation model

The installer separates release authority, node-specific configuration,
identity, service activation and lifecycle management.

The production flow provides:

1. acquisition of an authorized published release;
2. cryptographic verification of release artifacts;
3. installation into an immutable local release store;
4. validated import of authorized node-specific runtime configuration;
5. local enrollment and identity binding;
6. system service generation using the authorized runtime configuration;
7. health and readiness verification;
8. verified upgrade and rollback between immutable releases.

The installer does not synthesize network authority data such as node identity,
bootnodes, checkpoints or validator identity.

## Release verification

Published releases must be verified before installation.

At minimum, operators should verify:

- the release version;
- the source commit recorded by the release;
- the release manifest;
- SHA-256 checksums for published artifacts;
- the expected release provenance;
- any release signature supplied with the published distribution.

Do not install an artifact whose digest differs from the value published by the
release authority.

## Runtime configuration

Production runtime configuration is node-specific.

The installer validates the supplied configuration before atomically installing
it. Runtime configuration remains separate from installer metadata and from
release binaries.

## Service readiness

A running process is not by itself considered a ready node.

The installer health flow evaluates authoritative runtime health and network
readiness. Full-state recovery may take substantially longer than process
startup, so production automation must use completion-based readiness rather
than a short fixed startup delay.

## Lifecycle

Installed releases are retained as immutable release directories.

Upgrade and rollback operate between previously verified releases. Rollback
does not bypass release verification and does not alter network authority.

## Security boundaries

The Node Installer does not require export of founder private keys or validator
private keys.

Release verification, node identity, runtime configuration and service
activation are maintained as separate operational trust boundaries.

## Historical releases

Version 2.1.6 is the final release of the preceding Node Installer distribution
line.

Historical documentation and provenance for versions 2.1.2 through 2.1.6 are
preserved under:

[`archive/node-installer/`](archive/node-installer/README.md)

The authoritative complete source trees remain preserved by their corresponding
Git tags.

Version 2.2.0 does not redefine or modify those historical releases.

## Documentation

- [Production acceptance](docs/NODE-INSTALLER-PRODUCTION-ACCEPTANCE.md)
- [v2.2.0 release notes](docs/RELEASE-v2.2.0.md)
- [Engineering nomenclature](docs/ENGINEERING-NOMENCLATURE.md)
- [Installation and verification](docs/INSTALL-v2.2.0.md)
- [Historical Node Installer releases](archive/node-installer/README.md)

## Repository

This repository contains the installer and operational tooling required to
consume authorized HashBurst releases.

Blockchain consensus and runtime development remain separate from installer
release composition and lifecycle management.
