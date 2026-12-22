# R4 canonical HVM / TEP mainnet interfaces

HVM v1.0.1-mainnet source: 95c1317d5095221b1f0609dac54484c129f513e3.
TEP v1.0.0-mainnet source: e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52.

HVM mainnet executable: hvm-network/cmd/hashburst-mainnet, -config PATH.
This requires chain 4735489, an approved non-genesis checkpoint, dedicated
key/data paths, P2P port 31317, and loopback HTTP 127.0.0.1:18019.
The genuine GET /health endpoint provides chain, identity, config pin,
chain finality, peer count, and reactor freshness. Verifying this endpoint is
NOT proof of NIP2 signing, versioned upgrade, or lifecycle rollback.

TEP v1.0.0-mainnet includes production protocol/genesis/federation/finality
primitives but the published bundle's executable peer is TESTNET. Legacy
tep.hb_tep_runtime_v220 is a preserved transport adapter, not a canonical
mainnet host. There is no pinned official host systemd mainnet entrypoint.
The source checks deliberately emit a TEP host HOLD until such runtime is
implemented, signed, and genuinely started/stopped/rolled back.

Source-interface PASS markers are NOT operational Full Node acceptance and
DO NOT satisfy distribution/V221-FULLNODE-TECHNICAL-ACCEPTANCE.json.
One-Pass Release remains unauthorized.
