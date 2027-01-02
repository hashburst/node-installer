# v2.2.4 candidate

Keep the signed v2.2.3 release available until publication. Use a clean main checkout with full history.
Use the same pinned public bootstrap, observer CI zip and personal distribution as v2.2.3.
Check out hashburst/tep at the full TEP commit in lib/v224_release.py.
Provide that checkout as TEP. The source archive includes the Python runtime and requirements-rc1.txt.
Install the pinned dependencies in the isolated runtime environment.

```sh
COMMIT=$(git rev-parse HEAD)
python3 -B -m unittest tests.test_v224 tests.test_tep_epoch tests.test_r7c5_presence
for action in build check-unsigned; do
  python3 -B -m lib.v224_release "$action" --commit "$COMMIT" --input "$INPUT" \
    --observer-zip "$OBSERVER" --personal-dist "$DIST" --tep "$TEP" --directory "$OUT" || exit 1
done
sha256sum "$OUT/release-payload.json"
```

On the designated signing host use lib.v224_signer with the same commit, input, observer-zip,
personal-dist and tep arguments, plus --candidate, --out and --approved-payload-sha256.
Review both signatures and the independent rebuild with the verify action before publication.

The APP owner calls lib.v224_directory.supervise with a verified open federated ledger,
existing identity, signer callback, endpoint supplier and shutdown event. Keep UDP 47777,
local TCP 47778 and RPC 48029 separate. Reserve loopback 48009 for the reader.
Proxy only /api/hashburst/tep/registry. Keep /v1/tep/registry local.
Stop and reattach with independently verified new epoch pins after a certified handover.
A peer departure never lowers the current threshold. A new validator does not need all historical peers online.

The host must supply its local ledger, authenticated APP and current G4 profile in
/etc/hashburst-v224/site.json. Verify storage, aggregator, HVM and the signed local directory
before explicit activation. Never start a second HVM process against an existing data directory.
No mining configuration, accounts, API credentials or wallet material are included.
This build does not attest production finality or host installation.
