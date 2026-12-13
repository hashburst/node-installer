# Node Installer v2.2.1 - Composition Reconciliation
v2.2.1 is a composition patch over v2.2.0; it is not a new Full Node architecture.
It preserves HVM v1.0.1-mainnet, HB-Files, storage aggregator, replication safety and historical E5/E8/F5 acceptance records.
It reconciles Node v0.2.0, TEP v1.0.0-mainnet, AI1 v0.1.4 and WebApp Core v2.0.0.
Repository inspection confirms HBT wallet bootstrap, TEP identity provisioning and AI1/cpuminer orchestration, but not a canonical complete CryptoMining-account/API-key/multi-coin-payout workflow. v2.2.1 must not pretend that workflow already exists: it is a new fail-closed extension. Secrets remain distinct from public worker identifiers and payout ownership remains non-custodial.
No private key, pool credential or API secret may enter public logs, receipts, provenance or fixtures.
