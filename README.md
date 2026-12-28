# HashBurst Node Installer v2.2.2

[**Download the signed release**](https://github.com/hashburst/node-installer/releases/tag/v2.2.2) · [English](docs/operations/INSTALLER-v2.2.2-EN.md) · [Italiano](docs/operations/INSTALLER-v2.2.2-IT.md)

Version 2.2.2 provides a private bootstrap for isolated Linux hosts. It improves
HB Files health checks, checks for native `libhwloc.so.15` before staging and
tests recovery after a failed first start. The seven-role test covers restart,
identity continuity and rollback. HM1 and AI1 remain on standby.

The test does not certify connected HVM mainnet or live TEP federation.
Production activation, automatic rollout and mining require separate authorization.

## Download and verify v2.2.2

Download **all 11 release assets** into a new directory. The two archives are

- [HashBurst-Node-Installer-v2.2.2.tar.gz](https://github.com/hashburst/node-installer/releases/download/v2.2.2/HashBurst-Node-Installer-v2.2.2.tar.gz)
- [HashBurst-v2.2.2-public-bootstrap.tar.gz](https://github.com/hashburst/node-installer/releases/download/v2.2.2/HashBurst-v2.2.2-public-bootstrap.tar.gz)

Keep both archives with the two signed payloads, their signatures, the public
key, checksums, manifest, provenance and SBOM. GitHub's generated source archives
are separate from these assets.

Use a clean checkout of [the release commit](https://github.com/hashburst/node-installer/commit/1ac3542ac5d8ab0c6715b6d6c3249afbe9c07d0e),
Python 3.10+ and `cryptography`. Check the signing key's DER SHA-256 fingerprint
against an independently trusted reference. Set `ASSETS` to the absolute path
of the directory containing the 11 files. From the repository root, run

```bash
set -eu
COMMIT=1ac3542ac5d8ab0c6715b6d6c3249afbe9c07d0e
test "$(git rev-parse 'refs/tags/v2.2.2^{commit}')" = "$COMMIT"
test "$(git rev-parse HEAD)" = "$COMMIT"
python3 -B -m lib.v222_release verify --directory "${ASSETS:?Set ASSETS first}" --commit "$COMMIT"
```

Continue only after `V222_DUAL_ED25519_VERIFICATION=PASS`. For the isolated
Linux field test, start at section 3 of the [English guide](docs/operations/INSTALLER-v2.2.2-EN.md)
or [guida italiana](docs/operations/INSTALLER-v2.2.2-IT.md). Preserve existing
installations and state.

## Installation model and lifecycle

The installer separates release authority, node-specific configuration,
identity, service activation and lifecycle management.

For authorized deployments, the lifecycle includes the following steps.

1. acquisition of an authorized published release.
2. cryptographic verification of release artifacts.
3. installation into an immutable local release store.
4. validated import of authorized node-specific runtime configuration.
5. local enrollment and identity binding.
6. system service generation using the authorized runtime configuration.
7. health and readiness verification.
8. verified upgrade and rollback between immutable releases.

The installer does not synthesize network authority data such as node identity,
bootnodes, checkpoints or validator identity.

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

The v2.2.0 [release notes](docs/RELEASE-v2.2.0.md),
[installation guide](docs/INSTALL-v2.2.0.md) and
[production acceptance record](docs/NODE-INSTALLER-PRODUCTION-ACCEPTANCE.md)
describe that earlier release. For the previous private bootstrap, see
[v2.2.1](https://github.com/hashburst/node-installer/releases/tag/v2.2.1).

## Repository

This repository contains the installer and operational tooling required to
consume authorized HashBurst releases.

Blockchain consensus and runtime development remain separate from installer
release composition and lifecycle management.

See the [engineering nomenclature](docs/ENGINEERING-NOMENCLATURE.md) for terminology.
