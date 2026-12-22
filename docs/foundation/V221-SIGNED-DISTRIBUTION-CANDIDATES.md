# v2.2.1 signed runtime composition

The active artifact lock remains unchanged until the successor releases are independently verified and publicly available.

- Node v0.2.2: final unsigned package from main commit `2a92da168bd64a274aa5fe0bdd34c351d441c424`, build run `50921802747`, artifact `17489711773`; archive SHA256 `1d2a382b8ddaedd18cdd0455dfc10e8ce2fa22ded7aead3a364431e41306c836`. The final package explicitly permits technical distribution after signature verification; automatic production apply is false.
- HM1: Linux x86_64 package built on Ubuntu 22.04 from accepted source commit `7a2f0b30b80aa301b2e40d214e11fc90926d57be` in run `50928429999`. The CI executes the packaged binary in an isolated loopback namespace. The candidate record does not establish a published signed release.

The stage and prepare consumers accept only the version-appropriate Node signature contract. The optional HM1 consumer requires a signed release entry, trusted Ed25519 key, exact package and sidecar digests, source/workflow binding, manifest and executable architecture. The current lock does not yet include HM1. Do not treat an unsigned candidate as an active lock entry.

The opt-in bootstrap flag `--install-node-runtime` installs the official Node executable into a private generation and checks CLI startup before committing the generation pointer. Persistent Node state is separate; a failed install leaves the prior selection intact. Rollback changes the selected generation only and refuses an incomplete exploration transaction. This is not a host service deployment, a complete Full Node bootstrap, or a new production acceptance.

Production enrollment, worker ownership, economic operations and governance remain separate from software distribution. No production service is started by this operation.
