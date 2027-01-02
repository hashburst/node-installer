# HashBurst Node Installer v2.2.3

**Production release** · [Release and downloads](https://github.com/hashburst/node-installer/releases/tag/v2.2.3) · [Operations guide / Guida operativa](docs/operations/INSTALLER-v2.2.3-PRODUCTIVE.md) · [Terminology](docs/ENGINEERING-NOMENCLATURE.md)

Version 2.2.3 enables production activation on a provisioned Linux host.
Its manifest, provenance and both signed payloads set `distribution_scope=PRODUCTIVE`,
`productive=true`, `production_activation=true` and `production_activation_authorized=true`.
The operator starts the services explicitly with `bin/hb-v223-productive activate`.

| Profile | What starts | Site requirements |
|---|---|---|
| `observer` | HVM mainnet observer and local Web3 interface | Admitted observer identity, ledger, bootnodes and reviewed site configuration |
| `full-node` | The same two services, with additional checks before and after startup | Observer prerequisites, a live HB-TEP ledger reader with peer admission, HB Files, private IPFS and storage aggregation |

The installer includes the TEP observer software, the local stakeholder transfer
interface and a versioned RainbowMiner provider catalog. Supply third-party miner
archives separately. Activation leaves mining, AI automation, credential rotation
and payouts under separate operator control. Neither profile grants validator rights.

## Source integration after v2.2.3

The optional G4 site schema and epoch reader require a new reviewed build.
The signed v2.2.3 archive remains unchanged. See [certified epochs](docs/operations/TEP-EPOCH.md).
Two APP peers can communicate directly. Forwarding traffic grants no votes.
The ledger requires a quorum of the certified validator set.

## Download and verify v2.2.3

Download **all 11 release assets** into a new directory. Keep both archives
with the manifest, provenance, SBOM, checksums, authority public key, two
payloads and their detached Ed25519 signatures. Exclude the two source archives
that GitHub generates automatically.

- [HashBurst-Node-Installer-v2.2.3.tar.gz](https://github.com/hashburst/node-installer/releases/download/v2.2.3/HashBurst-Node-Installer-v2.2.3.tar.gz)
- [HashBurst-v2.2.3-components.tar.gz](https://github.com/hashburst/node-installer/releases/download/v2.2.3/HashBurst-v2.2.3-components.tar.gz)

Use a trusted, clean checkout of the [release commit](https://github.com/hashburst/node-installer/commit/0a5587346ea01c4a636a6d48a0e72d5735ac4de2)
with Python 3.10+ and `cryptography`. Confirm the commit, authority fingerprint
and SHA-256 of `release-payload.json` through an independent trusted channel.
Set `SIGNED` to the absolute path of the 11 files and `APPROVED_PAYLOAD_SHA256`
to the independently approved digest. From the repository root, run

~~~bash
set -eu
COMMIT=0a5587346ea01c4a636a6d48a0e72d5735ac4de2
test "$(git rev-parse 'refs/tags/v2.2.3^{commit}')" = "$COMMIT"
test "$(git rev-parse HEAD)" = "$COMMIT"
test -z "$(git status --porcelain)"
test "$APPROVED_PAYLOAD_SHA256" = e607dcdc4313841b129e7f44fbbb62cdf421aefd9d8ff5fe737808f71dc5b571
PRIVATE_STAGE="$(mktemp -d)"
python3 -I -B bin/hb-v223-productive stage --commit "$COMMIT" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256" \
  --directory "$SIGNED" --stage-parent "$PRIVATE_STAGE"
~~~

Staging verifies both signatures and the inventory, then writes a private
generation and a `staged.json` receipt. Services remain unchanged.

## Activate a provisioned host

Follow the [production guide](docs/operations/INSTALLER-v2.2.3-PRODUCTIVE.md#explicit-production-activation-on-a-new-host)
to prepare the service account, dedicated observer state and key, `hvm.json`
and `site.json`. Preserve any existing ingress. For `full-node`, confirm that
the TEP reader returns fresh ledger-backed membership for this site. Set
`SITE_SHA256` to the independently approved digest of the site configuration.
From the trusted checkout on the target, run

~~~bash
sudo /usr/bin/python3 -I -B bin/hb-v223-productive activate \
  --directory "$SIGNED" --commit "$COMMIT" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256" --site-sha256 "$SITE_SHA256"
~~~

After a successful exit, check `/opt/hashburst-v223-$COMMIT/activated.json`
for the expected profile, services and observed height. Use fresh health
checks for ongoing operation. Preserve the ledger and inspect both dedicated
units before retrying an interrupted activation.

## Historical releases

For the isolated v2.2.2 bootstrap, see the [signed release](https://github.com/hashburst/node-installer/releases/tag/v2.2.2)
and guides in [English](docs/operations/INSTALLER-v2.2.2-EN.md) and [Italian](docs/operations/INSTALLER-v2.2.2-IT.md).
The [v2.2.1 release](https://github.com/hashburst/node-installer/releases/tag/v2.2.1),
v2.2.0 [release notes](docs/RELEASE-v2.2.0.md), [installation guide](docs/INSTALL-v2.2.0.md)
and [acceptance record](docs/NODE-INSTALLER-PRODUCTION-ACCEPTANCE.md) remain available.
The [archive](archive/node-installer/README.md) covers v2.1.2 through v2.1.6.
Each release retains its own source tag, verification procedure and operating scope.
