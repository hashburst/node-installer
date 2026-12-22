# v2.2.1 official signed runtime composition

Node v0.2.2 and HashburstMiner HM1 Linux x86_64 are now separately published with official detached Ed25519 signatures, verified by the operator against the exact released public downloads. The active v2.2.1 composition binds these exact public release archives and does not authorize service activation, credential rotation, mining or payout changes.

## Node v0.2.2

- Source main SHA: `2a92da168bd64a274aa5fe0bdd34c351d441c424`.
- CI: `50921802747`, artifact `17489711773`.
- Official release: https://github.com/hashburst/node/releases/tag/v0.2.2
- Archive SHA256: `1d2a382b8ddaedd18cdd0455dfc10e8ce2fa22ded7aead3a364431e41306c836`.
- The versioned verifier checks the original pinned HashBurst Ed25519 public key, source commit, detached signature and every release sidecar digest. `automatic_production_apply=false`.

## HM1 Linux x86_64

- Accepted source: `7a2f0b30b80aa301b2e40d214e11fc90926d57be`.
- CI workflow source: `cb134e2284fa5a649ff3686ebaeab074fb85a2bc`; run `50928429999`.
- Official release: https://github.com/hashburst/HashburstMiner/releases/tag/hm1-foundation-7a2f0b3
- Archive SHA256: `4e30e0aa56c442e8dee171c0e84ec8aaf0e52c30752ea858ccb3c00d32de577c`.
- CI ZIP SHA256: `70b5efef488421bff7d748b412dfa38fd1880b24e1a3d210a563a72edbb776c1`.
- The independent HM1 verifier checks the pinned release public key, provenance fields, signed asset inventory, ELF architecture, manifest, and each archived component. The binary was exercised only in isolated loopback CI. Productive mining is not asserted.

## Installation boundary

The stage and prepare consumers must verify both releases and all remaining locked artifacts before generating a private, inactive composition. The optional bootstrap `--install-node-runtime` installs the Node executable into a private transactional generation, verifies CLI startup, preserves separate persistent state and can revert selection. It **does not** install or activate every host service, start a TEP peer, configure wallet operations or start the miner. Full Node service wiring and nonproductive lifecycle acceptance remain separate technical release gates, independent of stakeholder enrollment and governance.

Never substitute an unsigned candidate, an unpinned signature, or an account proof for published release provenance. No write to the legacy middleware, no automatic production apply, no deployment to .151 until the integrated bootstrap acceptance succeeds.
