# HashBurst Component Release Manifest

This is the public component-release binding for HashBurst Node Installer v2.2.0.
It records independently versioned components accepted by Phase E.

| Component | Release | Source commit | Status |
|---|---|---|---|
| Blockchain | `v1.0.1-mainnet` | `95c1317d5095221b1f0609dac54484c129f513e3` | RELEASED |
| TEP | `v1.0.0-mainnet` | `e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52` | RELEASED |
| WebApp Core | `v2.0.0` | `e3998718adcb936d1c76d2e030d977fbcd3ab36b` | RELEASED |
| HVM Framework | `v2.0.0` | `be367beba45b14c8eae6da0dd1f5d0d0e5fa569b` | RELEASED |
| Node | `v0.1.0-rc2` | `fb37415d8cbd25b419c4f150de6bb06080ab158e` | RC |

## Release boundaries

This manifest is a binding and inventory record. It does not replace each
component repository's release authority, provenance, checksums, SBOMs,
signatures, or release notes.

HashBurst Node `v0.1.0-rc2` remains a release candidate. This binding does not
promote it to stable or mainnet and does not enable production application:
`mainnet=false`, `production_apply=false`, `permanent_apply=false`,
`stable=false`.

HVM Framework `v2.0.0` does not change the independent private frontend
subcomponent version `0.1.0`. Unsigned annotated tags remain explicitly
recorded as unsigned. No founder or validator private key is part of this
manifest.
