# HashBurst — Release Verification and Provenance Guide

## 1. Purpose

This guide defines the canonical public process for identifying, verifying and authorizing a HashBurst release before installation, upgrade or rollback.

Release verification must be completed before the associated software is considered eligible for execution.

This guide describes the public operational model and is not a chronology of internal development, testing or deployment processes.

## 2. Trust model

HashBurst release verification distinguishes three independent properties:

- **integrity**: obtained content matches the expected digests;
- **provenance**: content can be traced to the declared release and source;
- **authorization**: that specific release is approved for the intended use.

The presence of one property does not automatically establish either of the others.

A release may be used only when all properties required by the applicable policy have been verified.

## 3. Release identification

Every verification must begin by identifying unambiguously:

- official repository;
- release version;
- release tag, when present;
- associated source commit;
- published artifact set;
- applicable manifest and provenance data;
- published checksums or other integrity mechanisms.

For HashBurst Node Installer v2.2.0 the canonical repository is `hashburst/node-installer`.

## 4. Tag and source commit

A tag identifies a release in the repository, while the source commit identifies the exact code state associated with that release.

For HashBurst Node Installer v2.2.0:

- release: `v2.2.0`;
- tag: `v2.2.0`;
- source commit: `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`.

The annotated tag must be resolved to its underlying commit before comparison with the expected source commit.

The tag name alone is not sufficient proof of provenance or authorization.

## 5. Release artifacts

Artifacts must be obtained only from the official distribution channel defined for the release.

For v2.2.0 the public distribution includes verification material such as:

- `RELEASE-MANIFEST-v2.2.0.txt`;
- `RELEASE-PROVENANCE-v2.2.0.txt`;
- `SHA256SUMS-v2.2.0.txt`;
- `RELEASE-ASSETS-SHA256-v2.2.0.txt`, when supplied with the GitHub Release.

Artifacts obtained from unverified mirrors, unrelated hosts or unauthorized channels must not be installed.

## 6. Manifest

The manifest describes the expected release contents and provides a reference for determining which components belong to the relevant operational set.

For v2.2.0 the public manifest is `RELEASE-MANIFEST-v2.2.0.txt`.

Operators must verify that the files required for the operation are consistent with the applicable manifest.

The presence of a file in the manifest does not replace cryptographic integrity verification.

## 7. SHA-256 and checksums

SHA-256 is used to compare obtained content with its published digest.

When a compatible checksum set is available, verification may be performed, for example, with:

```sh
sha256sum -c SHA256SUMS-v2.2.0.txt
```

Every required artifact must produce the expected result.

A differing digest must be treated as a verification failure, not as an ignorable warning.

## 8. Integrity verification

`INTEGRITY_OK` means that verified content exactly matches the expected digest for that specific object.

Integrity alone does not establish who published the object, which commit it derives from, whether it is authorized for production, or whether an artifact with the same name obtained elsewhere is equivalent.

A valid checksum is therefore necessary when required, but is not by itself a complete trust decision.

## 9. Provenance verification

`PROVENANCE_OK` means that the relationship among repository, version, tag, source commit and artifacts has been verified according to published metadata and applicable policy.

Provenance should use immutable identifiers whenever available, particularly commit SHAs and cryptographic digests.

Provenance must not be inferred solely from a file name, directory name, version number, branch name or the presence of an artifact on a non-official system.

## 10. Authorization verification

`AUTHORIZATION_OK` means that the verified release is authorized for the specific operational use.

Authorization is distinct from both integrity and provenance.

An artifact may be intact and have correct provenance while still not being authorized for a particular environment, role or operational time.

Likewise, an authorization statement does not permit a failed integrity or provenance verification to be ignored.

## 11. Signatures and absence of a signature

A cryptographic signature should be treated as a verifiable property only when the release actually publishes a signature and policy defines the expected verification key or identity.

The annotated HashBurst Node Installer `v2.2.0` tag points to the expected source commit, but the verified tag does not contain a cryptographic signature.

This guide therefore does not describe v2.2.0 as a signed release.

The absence of a signature must not be artificially converted into a positive verification result.

If a future release requires a signature:

```text
SIGNATURE_REQUIRED=yes
SIGNATURE_VALID!=yes
=> FAIL_CLOSED
```

## 12. Repository snapshot and published release asset

A file present in the current repository branch and an asset published with a GitHub Release are distinct objects and may represent different stages of the publication lifecycle.

They must not be treated as equivalent merely because they have the same file name.

In particular, a provenance file retained in a repository snapshot may represent a state before final publication, while the release asset may contain metadata finalized later.

Verification must therefore identify the exact object being checked and the digest applicable to that object.

## 13. Canonical verification procedure

Before installation, upgrade or rollback:

1. identify the official repository and release;
2. identify the applicable tag;
3. resolve the tag to the source commit;
4. compare the source commit with the expected value;
5. obtain artifacts from the official channel;
6. obtain the applicable manifest, provenance record and checksums;
7. verify SHA-256 for all required artifacts;
8. verify manifest consistency;
9. verify release provenance;
10. verify authorization for the intended use;
11. verify signatures only when they are applicable;
12. retain the verification result;
13. make only verified content available for installation.

## 14. Fail-closed verification

The canonical decision is:

```text
INSTALL_ALLOWED =
    INTEGRITY_OK
    AND PROVENANCE_OK
    AND AUTHORIZATION_OK
```

Any required property that is false, unknown or unverifiable must prevent installation.

Fail-closed conditions include a mismatching digest, unexpected source commit, a tag that does not resolve to the expected source, a missing artifact, inconsistent manifest, ambiguous provenance, missing authorization, or a required signature that is missing or invalid.

Partial verification must not be promoted to complete verification.

## 15. Immutable retention

After verification, an approved release should be retained in a location identified immutably by version and/or digest.

The operational lifecycle must be able to determine exactly which release is installed and which release is selected for upgrade or rollback.

A previously verified release must not be silently replaced with different content while retaining the same local identifier.

## 16. Provenance during upgrade and rollback

Upgrade and rollback must preserve the same verification boundary applied to initial installation.

Rollback does not authorize arbitrary or unverified copies of an earlier release.

The rollback destination must be a previously verified release retained in an identifiable form.

Moving between versions must not implicitly alter network authority, node identity or protected cryptographic material.

## 17. Verification record and audit

For each verification it is appropriate to retain at least the version, repository, tag, source commit, artifact identifiers, verified digests, manifest result, provenance result, authorization result, signature result when applicable, and verification date and context.

The record should make it possible to reconstruct which object was verified without retaining credentials, private keys or other secrets.

## 18. Operational checklist

Before using a release, verify that:

- repository and version are the expected ones;
- the tag resolves to the expected source commit;
- artifacts originate from the official channel;
- manifest and provenance record are applicable;
- all required digests match;
- repository snapshots and release assets are not confused;
- signatures are verified only when actually present and required;
- `INTEGRITY_OK=yes`;
- `PROVENANCE_OK=yes`;
- `AUTHORIZATION_OK=yes`;
- the result is recorded;
- only the verified release is made available to the operational lifecycle.

If any mandatory requirement cannot be established, the procedure must terminate fail-closed.
