# HashBurst Node Installer v2.2.0 — Installation and Verification

## Distribution

Obtain v2.2.0 from the official `hashburst/node-installer` GitHub release.
Do not install archives obtained from unrelated hosts or unverified mirrors.

## Verify the release

Download the release artifacts together with the published manifest, provenance and SHA-256 checksum file.

Verify the checksum set with:

```sh
sha256sum -c SHA256SUMS-v2.2.0.txt
```

Every required artifact must report `OK`. Stop if any digest differs.

Review `RELEASE-PROVENANCE-v2.2.0.txt` and confirm that the repository, version and release commit agree with the official GitHub release.

## Install the verified release

Use the installation entry point supplied by the verified release package.
Release verification and runtime-configuration validation must not be bypassed.

## Supply authorized node configuration

Production runtime configuration is node-specific and must originate from the appropriate configuration authority.

Do not invent or copy another node's identity, bootnodes, checkpoint authority, validator identity or private keys.

## Activate and verify the service

Activate the generated service only after configuration validation succeeds.

Process startup alone does not establish node readiness. Use the Node Installer health flow and wait for authoritative healthy state, including completion of any required state recovery.

Production automation should therefore use completion-based readiness rather than a short fixed startup delay.

## Upgrade and rollback

Lifecycle operations must select previously verified immutable releases.
Rollback must not bypass release verification or modify network authority.

## Security boundary

Node installation does not require export of founder private keys or validator private keys.

## Platform support

Only environments explicitly documented by a release should be described as natively supported.
Using the Linux installer through a virtual machine, compatibility subsystem or container does not establish native Windows or macOS support.
