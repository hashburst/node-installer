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
