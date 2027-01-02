# G4 full-node integration

Source integration only. The signed v2.2.3 archive does not include this adapter.
The release builder pins its exact source changes. Do not edit the existing tag,
reuse previous signatures or relax its source checks. Package the reviewed
runtime and adapter in a separately verified release before deployment.

The existing v1 site profile still rejects the shared historical test network.
An independently pinned hb-production-site-g4-v2 full-node site adds
tep_signing_key, epoch_anchor, epoch_version, epoch_height and
epoch_evidence_sha256. These identify the local public Ed25519 key and the
verified epoch origin. Do not take these pins from an HTTP response. Review
and provision new pins when switching generations. Never provide private keys.

Use lib.tep_epoch.attach with the reopened federated ledger, an exclusive
reader directory for that epoch, verified registry payloads and an existing APP
identity. A supervisor must refresh the view against authenticated peers,
serve it on loopback and detach the responder and close its state on shutdown.
Never expose /v1/tep/registry externally. Publish only the redacted summary at
/api/hashburst/tep/registry. An empty transition block cannot populate the
registry. Require a later finalized directory, a valid local signature and a
confirmed remote member. The local signature attests possession, not inbound
reachability. Monitor external reachability separately.

The observer, Web3, private storage and aggregation checks remain mandatory.
No automatic activation, mining, account migration, wallet changes or payouts.
