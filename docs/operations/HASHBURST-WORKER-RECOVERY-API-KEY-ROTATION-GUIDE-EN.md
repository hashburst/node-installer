# HashBurst — Worker Recovery & API-key Rotation

**Status:** Candidate operational supplement; unpublished capabilities explicitly identified.

## 1. What is local-first

HashBurst Identity Keystore holds locally encrypted identity material. Keep the personal vault and the keystore on the user's own device and retain an encrypted external backup. Foundation identity, HVM wallet, TEP identity and scoped worker credentials are distinct. Live rotation is not available in the current public release.

## 2. Guided local preview

In the reviewed WebApp Core local preview only, open Identity, choose Create HashBurst Identity Keystore or Use existing HashBurst Identity Keystore (or Restore personal backup), set the local password, and download the encrypted backup. In Open guided migration, use the reviewed `.hbtransfer` file and its separate private import code; `.hbtransfer` is not a keystore. Keep `.hbvault`, `.hbks`, and the encrypted draft `.hbdraft` outside the browser. The preview is loopback-only for encrypted handoff. Do not import private migration data into the hosted WebApp; no account or credential is activated.

## 3. Authority and credential transition

Resume the same encrypted draft. Compare public issuer pins and the exact approved terms through independent sources; sign the native Foundation challenge locally and verify certificate, migration binding, expiry and replay protection. A newly generated API-key candidate is not an issued credential. Live replacement requires authorized ownership, account/worker binding, validation of the replacement, preserved payout destinations, and an approved revocation/recovery plan. Never revoke the old key merely because a preview passes. Personal IPFS backup requires approved quota/privacy policy and a verified encrypted restore; local CID generation is not publication.
