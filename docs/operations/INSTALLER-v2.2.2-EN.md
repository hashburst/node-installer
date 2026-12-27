# Installer v2.2.2 · Technical distribution

CI produces an unsigned candidate. Only the reviewed main commit matched on
the signer is eligible for signing. The package provides seven private roles.
HM1 and AI1 remain on standby. HVM finality, TEP federation, mining and
automatic production changes remain outside this release.

## 1. Acquisition

Use a clean checkout of the official repository. Set COMMIT to the approved
full SHA, RUN to the successful “Installer v2.2.2 unsigned technical distribution”
push run on main and WORK to a fresh absolute private directory outside the
checkout. On a workstation with GitHub CLI, run the following commands.

```bash
set -euo pipefail
umask 077
REPO=hashburst/node-installer
test "$(gh run view "$RUN" -R "$REPO" --json headSha,headBranch,conclusion,event --jq '[.headSha,.headBranch,.conclusion,.event] | join(" ")')" = "$COMMIT main success push"
gh run download "$RUN" -R "$REPO" -n "hb-v222-unsigned-$COMMIT" -D "$WORK/ci"
gh release download v2.2.1 -R "$REPO" -p 'HashBurst-v2.2.1-public-bootstrap.tar.gz' -O "$WORK/public.tar.gz"
```

Transfer only the ci directory and public.tar.gz to the signer. The prior
archive supplies 28 verified public inputs for repacking. Both v2.2.2
archives require fresh signatures.

## 2. Acceptance and signing on the authorized host

Use a separate checkout at the approved SHA on Linux x86_64 with systemd,
cgroup v2, system Python 3.10+, cryptography and pexpect. As root, set
WORK to the private work directory (0700), RETAINED to the previous isolated
environment and ISOLATED to its private receipt. Keep the Ed25519 key on
the signer. Use absolute paths. Acceptance creates a temporary private unit,
checks restart and rollback, removes the unit on success and retains state.

```bash
set -euo pipefail
umask 077
git fetch origin main
test "$(git rev-parse origin/main)" = "$COMMIT"
test "$(git rev-parse HEAD)" = "$COMMIT"
bash tools/v222-private-acceptance.sh signer "$COMMIT" "$WORK/ci" "$WORK/public.tar.gz" "$RETAINED" "$ISOLATED"
```

After V222_PRIVATE_ACCEPTANCE=PASS, set EVIDENCE_DIR to the reported directory
and KEY_FILE to the existing authorized local private PEM. Retain the receipt
and all logs on the signer.

```bash
/usr/bin/python3 -B -m lib.v222_signer sign --commit "$COMMIT" --ci "$WORK/ci" \
  --input "$WORK/public.tar.gz" --evidence "$EVIDENCE_DIR" --key "$KEY_FILE" --out "$WORK/signed"
```

## 3. Independent verification and field acceptance

Transfer only the 11 files in signed/public to the Mac. Use an independent
checkout of the same commit, Python 3.10+ and cryptography. Set ASSETS to the
destination directory. Check the authority's DER SHA-256 fingerprint against
an independent trusted reference, then run the following commands.

```bash
test "$(git rev-parse HEAD)" = "$COMMIT"
python3 -B -m lib.v222_release verify --directory "$ASSETS" --commit "$COMMIT"
```

Require V222_DUAL_ED25519_VERIFICATION=PASS before publishing only the
11 files with tag v2.2.2 bound to the same SHA. Publication is manual.
On Linux Lite x86_64 with libhwloc.so.15, use the verified checkout with
assets downloaded from the published release. Set TARGET to a fresh absolute
path under root control and run the following commands as root.

```bash
set -euo pipefail
/usr/bin/python3 -B -m lib.v222_release extract --directory "$ASSETS" --commit "$COMMIT" --target "$TARGET"
cd "$TARGET"
bash tools/v222-private-acceptance.sh field "$COMMIT" "$ASSETS"
```

On failure, retain the evidence directory and diagnose the first error.
Do not reuse partial staging. Private acceptance does not activate mainnet
or replace middleware.
