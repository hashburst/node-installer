# R2B.2: WebApp Core v2.0.0 isolated runtime binding

The official browser bundle is consumed byte-for-byte, not rebuilt or replaced.
The composition pins source e3998718adcb936d1c76d2e030d977fbcd3ab36b and the
release archive SHA-256 92aef639c52cfda40466c10a9d3a5503fd69b6ed5555147ea482f1322669f0da.
Release metadata describes an unsigned annotated tag: this is digest-bound
provenance, not an independent release signature.

The adapter exposes only verified bounded regular static files under /web3/
via an explicit loopback preview. No archive extraction, writable runtime,
production reverse proxy, public listener, systemd change or wallet migration
is performed. Missing assets, malformed entry points, traversal, symlinks,
duplicate entries and mismatched archive bytes are refused. The preview
deliberately blocks external connections through CSP; the browser acceptance
also runs in a loopback-only network namespace with a disposable browser
context and no wallet imports. The preview origin is different from the public
origin and must not be used to migrate or import a production wallet.

Stage with the existing hb-v221-stage --fetch; verify with
bin/hb-v221-webapp-preview --cache CACHE --verify-only or explicitly run
the local preview with --cache CACHE. Terminate it with Ctrl-C: no installation
or selection persists. The existing inactive bootstrap and legacy runtime
paths are not modified.

The real browser acceptance loads the official compiled JS, verifies that the
React navigation renders after local database initialization, selects Mainnet
and Testnet, checks both chain IDs and preserves the stable v2.2.0 installer
reference, then reloads. It does not assert live RPC availability, wallet
ownership, transaction settlement, production deployment, or complete R2B.2
acceptance. Production website changes remain HOLD until the signed installer
and public release gates are satisfied.