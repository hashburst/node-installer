# HashBurst — Enterprise Integration API

**Status:** Candidate operational supplement; unpublished capabilities explicitly identified.

## 1. Public contracts

Use the [API/Web3 guide](HASHBURST-API-WEB3-GUIDE-EN.md) for published HVM JSON-RPC endpoints and supported methods. HVM Mainnet (`4735489` / `0x484201`) and Testnet (`4735490` / `0x484202`) are distinct from TEP. Check `eth_chainId` via HTTPS before reads or signing; handle errors without falling back to unverified endpoints.

## 2. Authentication and signing

Use explicit narrowly scoped credentials and client-side signing. Foundation enrollment and migration require independently recognized issuers, approved terms and authorized endpoints; public HVM JSON-RPC is not a Foundation enrollment endpoint or a credential-management API. Never transmit private keys or personal vaults to an enterprise service.

## 3. Integration acceptance

Test the exact published API/version, TLS, chain selection, error responses, bounded retries, replay prevention, permission scope and audit redaction. Submit signed raw HVM transactions only on the chosen chain with explicit authorization. Do not expose administrative provisioning, financial operations or legacy databases by assuming they are public interfaces. See the [architecture guide](HASHBURST-REPOSITORY-ARCHITECTURE-GUIDE-EN.md).
