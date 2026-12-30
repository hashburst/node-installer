# Productive distribution candidate v2.2.3

The new builder sets `distribution_scope=PRODUCTIVE` in the manifest, provenance and both detached-signature payloads. Version 2.2.2 remains independently verifiable with its historical private-host policy. Do not edit the existing tag, change its manifests, replay its signatures or invoke a private bootstrap as a production installer.

Use the new explicit entry point. The legacy shell installer is preserved. These operations only prepare and verify a release. They never install a system unit, write host identities, enable mining or grant authority to activate a production node.

Run from a clean full-history checkout of the reviewed candidate with Python 3.10+ and cryptography. Verify the commit through the release review. INPUT is the exact official HashBurst-v2.2.2-public-bootstrap.tar.gz. OBSERVER_ZIP is the verified observer CI artifact specified below. OUT must be new and outside the checkout.

```bash
python3 -I -B bin/hb-v223-productive profile
python3 -I -B bin/hb-v223-productive build --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --directory "$OUT"
python3 -I -B bin/hb-v223-productive check-unsigned --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --directory "$OUT"
```

The components archive contains only pinned software cache files, the HVM executable and frozen protocol. The upstream input is verified before filtering. Host identities, enrollment data, checkpoint state, the historical G7 evidence and database files are excluded from the deployable component set. Tests inside the source archive remain fixtures. The build replaces the historical checkpoint-only observer after validating the upstream input. It checks every retained component against a second lock.

An unsigned reproducible candidate cannot pass `verify`. Two new detached Ed25519 signatures by the approved release authority and its trusted public key are required. The verifier regenerates all candidate bytes from the commit and input, checks the exact file set, public-key fingerprint and both signatures. This builder has no access to the release private key.

```bash
python3 -I -B bin/hb-v223-productive verify --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --directory "$SIGNED"
```

Activation remains a separate operation. Before productive rollout, validate an approved live TEP directory and peer admission, connected HVM progress, service coexistence, rollback and a full restore on a clone of the target middleware. The observer CI artifact supplies code. An independently approved network, checkpoint, bindings and peer presence proofs must come from the live deployment. The current component lock carries no host activation permission. No credentials, payment settings or developer-host evidence belong in the distribution.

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

## TEP and provider bootstrap

The runtime lock pins [TEP source](https://github.com/hashburst/tep/commit/9c137399bca64e5a6327a67d4a52780c915e1e20),
GitHub artifact 18229758266 (the original ZIP), its inner bundle, and the complete
resulting software inventory. The original signed observer release and this CI
candidate have distinct digests despite sharing a filename. Preserve the ZIP
with the build inputs. Never replace a release asset in place.

The two v2.2.3 signature payloads bind the runtime lock. It is included in both
archives. The Linux operator supplies the provider cache separately to avoid
republishing third-party binaries. Get the exact archives in the lock from their
upstream release URLs, subject to their own terms, or use the existing offline
cache. Keep the two Ubuntu ABIs distinct. The base selection contains
RainbowMiner, cpuminer-opt, XMRig and Nanominer. With `--extra` it also includes
lolMiner, SRBMiner-Multi, GMiner, Rigel and BzMiner. Selection does not establish
device compatibility.

```bash
python3 -I -B bin/hb-v223-productive check-providers --platform jammy-x64 --provider-cache "$CACHE" --extra
python3 -I -B bin/hb-v223-productive bootstrap --commit "$COMMIT" --directory "$SIGNED" \
  --approved-payload-sha256 "$REVIEWED_PAYLOAD_SHA256" --stage-parent "$NEW_PRIVATE_PARENT" \
  --platform jammy-x64 --provider-cache "$CACHE" --extra
```

Use a dedicated empty directory owned by the operator with mode 0700. Bootstrap
validates both signatures, copies the selected archives inside the private
generation, checks the copies and writes the receipt last. An error removes
only the newly created generation. The operation never follows an existing
selection, extracts miner executables, starts a service or writes credentials.
A signed activation policy, worker binding, clone restoration and site-specific
health checks are separate from this offline bootstrap.

## Guida operativa

Verificare il profilo Linux e conservare lo ZIP originale dell'osservatore
insieme al bootstrap pubblico v2.2.2. Il comando `check-providers` controlla
la cache senza avviare programmi. Il comando `bootstrap` richiede la
distribuzione firmata e l'impronta del payload approvata separatamente.
Scegliere `noble-x64` su Ubuntu 24.04 e `jammy-x64` su 22.04. Per Linux Lite
verificare la base Ubuntu. Il profilo PRODUCTIVE identifica la distribuzione.
La ricevuta di preparazione lascia disattivati i servizi e il mining.
