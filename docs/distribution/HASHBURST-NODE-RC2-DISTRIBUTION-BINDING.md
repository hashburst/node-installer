# HashBurst Node v0.1.0-rc2 distribution binding

This document records the distribution relationship between HashBurst Node
Installer and the HashBurst Node `v0.1.0-rc2` release-candidate line.

## Exact component identity

- Repository: `hashburst/node`
- Tag: `v0.1.0-rc2`
- Source commit: `fb37415d8cbd25b419c4f150de6bb06080ab158e`
- Annotated tag object: `1c39a42be4aa678718666f8655b98dc95b79cf3b`
- Source archive SHA-256:
  `624c35b39e34b938e2cf66d0149788ca89cfeacaf0130020fd66816f155f4655`

The source archive digest refers to the E3-R2C reproducible archive generated
from the exact tagged commit. Post-tag commits from the current `main` branch
are not part of this binding.

## Safety boundary

`v0.1.0-rc2` remains a **release candidate**. This binding does not promote it
to a stable or production runtime and does not enable mainnet operation.

The following invariants are mandatory:

- `mainnet=false`
- `production_apply=false`
- `permanent_apply=false`
- `stable=false`

HashBurst Node Installer `v2.2.0` is a production installation and lifecycle
layer. That status does **not** change the release channel or capabilities of a
component it verifies or distributes.

In particular:

**Node Installer production status does not imply HashBurst Node RC2 production
status.**

## Verification evidence

Final CI on the exact RC2 tagged commit completed successfully:

- `rc2-conformance`: run `40865474777`, conclusion `success`
- `rc2-development-tests`: run `40865474765`, conclusion `success`

The historical RC2 conformance record is preserved verbatim in the Node
repository. Its preliminary-CI wording predates these successful final runs.

## Distribution scope

The binding authorizes verification and identification of the exact RC2
distribution. It does not:

- modify the Node Installer `v2.2.0` release or tag;
- modify or recreate the Node `v0.1.0-rc2` tag;
- include post-tag Node commits;
- change installer runtime activation;
- authorize stable or mainnet promotion;
- change `production_apply` or permanent APPLY behavior.

Any future stable, mainnet or production-capable HashBurst Node release requires
a separate release decision and its own acceptance process.
