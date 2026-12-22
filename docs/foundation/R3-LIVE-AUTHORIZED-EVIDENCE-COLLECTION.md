# R3-Live — Authorized source collection

Decision: HOLD until real source, independent authority and custody evidence
have been reviewed. The signed Node v0.2.1 lock is unchanged; v0.2.2 stays
unsigned/HOLD, with automatic production apply disabled. This procedure never
starts a miner, writes a production database, requests a payout or changes
a destination.

## Reconciled historical source (not a live attestation)

The previously recovered `download_list.php` v9 source (13 December 2026)
was associated with the existing middleware under
`/opt/docker_app/api/files/download_list.php` on the historical .151 host.
That historical path is not a permission grant, and the current source
availability, host state and database ownership have not been verified.
Use an explicitly authorized isolated verified backup, or an explicitly
authorized read-only DB session. Do not execute this procedure on .151 as
part of Full Node bootstrap; the latter remains gated.

The PHP reads `users`, `licenses_users`, `licenses`, grouping by signature
and API key, identifying HPC licenses with `LIKE 'HPC%'` and node licenses
with `NOT LIKE 'HPC%'`. Wallet metadata comes from the configured
`LEDGER_WALLETS_PATH` (default `/var/www/ledger/wallets` inside the API
container), selected by the registration signature. Verify the actual
configured source with its operator, rather than assuming this default.
The HTTP export is POST-only and on success updates
`api_download_tokens.last_used_at` via `mark_token_used`. Do **not** call
the endpoint as a read-only evidence source. A valid registration/entitlement
alone does not establish a pool account, worker, payout owner or wallet custody.

## Minimal private source capture

The authorized data operator may use a consistent verified backup, or a DB
transaction with read-only privileges and consistent snapshot semantics
appropriate to the actual DB engine. Confirm that wallet metadata belongs
to that same capture; if not, HOLD. Do not copy entire tables, token tables
or unrelated records. For the one existing registration, use the following
parameterized SELECT (review the actual database schema before running);
bind the existing registration values privately using the DB driver rather
than interpolating or logging them:

```sql
SELECT u.id AS user_id, u.signature, u.apikey,
       MAX(CASE WHEN l.code LIKE 'HPC%' THEN 1 ELSE 0 END) AS hpc,
       MAX(CASE WHEN l.code NOT LIKE 'HPC%' THEN 1 ELSE 0 END) AS node
FROM users u
LEFT JOIN licenses_users lu ON lu.fk_user = u.id
LEFT JOIN licenses l ON l.id = lu.fk_license
WHERE u.signature = :signature OR u.apikey = :apikey
GROUP BY u.id, u.signature, u.apikey
```

The left joins and user-ID grouping are deliberately stricter than the
original export: do not discard unlicensed duplicate accounts or collapse
multiple users sharing credentials. Keep **all** rows returned by both
independent predicates; one exact match is required. Review source
collation/encoding and any unexpected duplicates; no normalization.
Convert DB-native integer flags/ID to JSON integer values only.
Export in an owner-only (0700) operator evidence directory, files 0600:
- Existing `registration.json`, as documented in R3-R4 readiness.
- `r3-source-rows.json`: JSON array of precisely the selected fields.
- `r3-source-wallet-references.json`: exact non-custodial reference map
  from the selected wallet metadata, explicitly reviewed by the operator
  to confirm that it contains no secret material. Do not copy a wallet
  keystore, seed, private key or password. The importer supports uppercase
  BTC/BCH/DOGE/LTC/XMR/DASH/ETC/RVN/HBT mappings to a nonempty single-token
  reference or an ordered, nonempty list of up to 64 such references per
  coin. Both representations must be kept exactly as observed, including
  repeated entries, array order and string versus list type. Never flatten,
  deduplicate or change payout destinations. Lexical refusal of common secret
  encodings is not cryptographic address validation or proof of ownership.
  Other schemas require review, not conversion or silent exclusion. If the
  original is not supported, HOLD; do not make a substitute fixture.
- `r3-source-receipt.json`: exact JSON object, schema
  `hashburst-r3-source-capture-v1`, source_kind `verified_backup` or
  `authorized_readonly_db`, private capture_id, consistent_capture
  and wallet_references_reviewed set true **only after actual operator
  review**, rows_sha256 and wallet_sha256 of the exact respective files.
  Keep source, capture time, authorized operator, scope and backup/DB
  provenance in the private source register keyed by capture_id. The
  receipt confirms byte binding and the operator's assertions; it is
  not a signed independent attestation.

```sh
bin/hb-v221-r3-live-collect --root "$EVIDENCE"
```

The importer has no DB credentials or network client and refuses an
existing snapshot.json, symlinks, non-private permissions, ambiguous
or mismatched registrations and incomplete captures. It writes one
private legacy-contract snapshot.json without logging identifiers or
credentials. The existing signed binding must still verify against the
exact registration, license order, worker configuration and unchanged
payout commitments. It returns production_operation_decision=HOLD even when source shape is
accepted, with technical_release_decision=NOT_EVALUATED. Private source
collection does not gate technical software distribution.
Do not place real files or receipts in Git, CI artifacts or chat.

## Missing independent production evidence

1. **Worker and pool:** obtain the existing authoritative CryptoMining
   mapping/issuer and the independently recognized verifier for each
   configured pool from the authorized account operator. Compare the
   actual worker/subaccount ownership and existing non-custodial payout
   destinations using authorized read-only provider records. Do not
   create a pool or issuer key to stand in for the existing authority.
2. **TEP:** retrieve the enrolled identity's public keys and actual native
   certificate from the existing node, and the controller/network pins and
   current registration/non-revocation status from the authorized controller.
   Historical lab-only enrollment envelopes are not production evidence.
3. **HBT:** use the existing Node environment's reward address and independent
   approved local wallet signer. Require possession proof of the existing
   address on the explicit no-transfer challenge. No private-key export,
   transaction, migration, address change or new wallet.

When those references are independently confirmed, execute issue, requests,
and verify with the already existing private authorization verifier, per
[R3-R4 readiness](R3-R4-AUTHORIZATION-RELEASE-READINESS.md). Review actual
evidence and productive operation conditions; the private verifier's HOLD
is not automatically promoted by a successful signature check. Technical
distribution is independently evaluated without requiring these inputs.

No live authority, membership, custody, payout or mining claim is made by
source preparation or its synthetic CI tests. No acceptance-complete marker
may be emitted on this basis.
