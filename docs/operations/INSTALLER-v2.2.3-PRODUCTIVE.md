# Productive distribution candidate v2.2.3

The new builder sets `distribution_scope=PRODUCTIVE` in the manifest, provenance and both detached-signature payloads. Version 2.2.2 remains independently verifiable with its historical private-host policy. Do not edit the existing tag, change its manifests, replay its signatures or invoke a private bootstrap as a production installer.

Use the new explicit entry point. The legacy shell installer is preserved. These operations only prepare and verify a release. They never install a system unit, write host identities, enable mining or grant authority to activate a production node.

Run from a clean full-history checkout of the reviewed candidate with Python 3.10+ and cryptography. Verify the commit through the release review. INPUT is the exact official HashBurst-v2.2.2-public-bootstrap.tar.gz. OUT must be new and outside the checkout.

```bash
python3 -I -B bin/hb-v223-productive profile
python3 -I -B bin/hb-v223-productive build --commit "$COMMIT" --input "$INPUT" --directory "$OUT"
python3 -I -B bin/hb-v223-productive check-unsigned --commit "$COMMIT" --input "$INPUT" --directory "$OUT"
```

The components archive contains only pinned software cache files, the HVM executable and frozen protocol. The upstream input is verified before filtering. Host identities, enrollment data, checkpoint state, the historical G7 evidence and database files are excluded from the deployable component set. Tests inside the source archive remain fixtures. The existing TEP observer is checkpoint-only. It cannot provide ledger discovery by itself.

An unsigned reproducible candidate cannot pass `verify`. Two new detached Ed25519 signatures by the approved release authority and its trusted public key are required. The verifier regenerates all candidate bytes from the commit and input, checks the exact file set, public-key fingerprint and both signatures. This builder has no access to the release private key.

```bash
python3 -I -B bin/hb-v223-productive verify --commit "$COMMIT" --input "$INPUT" --directory "$SIGNED"
```

Activation remains a separate operation. Before productive rollout, validate an approved live TEP directory and peer admission, connected HVM progress, service coexistence, rollback and a full restore on a clone of the target middleware. Bind the release to the approved live discovery runtime once available. The current component lock carries no host activation permission. No credentials, payment settings or developer-host evidence belong in the distribution.

## Host staging after signature and independent review

Use a previously trusted copy of the verifier. On the release host run the full rebuild verification described above first. Obtain the approved source commit and SHA-256 of the verified release payload through a separate trusted channel. Do not accept a digest supplied by the same download as the sole approval. The target needs the eleven public assets and a dedicated empty staging parent with mode 0700 owned by the operator.

```bash
python3 -I -B bin/hb-v223-productive stage --commit "$COMMIT" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256" \
  --directory "$SIGNED" --stage-parent "$PRIVATE_STAGE"
```

Staging checks both detached signatures against the pinned authority, the payload linkage, scope, commit, lock, checksums and inventory. The target uses the exact verified software archive held in memory. Every component is installed as private non-executable data in a new commit-specific child. The procedure checks every file after writing and writes `staged.json` last. Discard any interrupted staging directory without a completion record after reviewing that exact path. An existing child is never overwritten. The CLI has no activation action. Existing runtimes, identities, Docker volumes, ledger state and system services are outside this operation.

## Independent host checks before staging

The two optional Linux checks use transient systemd services with a dynamic user, private network, private temporary directory and a time limit. Run from a reviewed, administrator-owned checkout on a host with systemd. Supply absolute paths free of symbolic links. These actions require local administrative access to create the transient services. A passing result says nothing about ledger enrollment, federation membership or permission to activate a service.

```bash
/usr/bin/python3 -I -B bin/hb-v223-productive probe-tep --input "$TEP_CHECKOUT"
/usr/bin/python3 -I -B bin/hb-v223-productive probe-native --input "$LIBHWLOC_FILE" --directory "$HM1_PUBLIC_CACHE"
```

The first check builds a hash-pinned test archive from a separate hashburst/tep checkout at `e6dfbc5be1360d61cb42ad800989928b1afe315e`. Fifteen synthetic tests exercise enrollment changes, proof of presence, revocation and relay failures using loopback and local sockets. No live peer list is read or published. The second check verifies the signed HM1 Linux release cache and the specific libhwloc15 2.7.0-2ubuntu1 library for Ubuntu Jammy amd64. It checks private library resolution before executing only `--version`. It never starts mining. The temporary input directories live under /run and /opt respectively. Existing services and the distribution lock remain unchanged.
