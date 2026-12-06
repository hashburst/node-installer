# HashBurst — Official Mainnet & Testnet Guide

**Document:** C5 — Official Mainnet & Testnet Guide
**Language:** English
**Status:** public operational documentation
**Scope:** HashBurst HVM Mainnet and HashBurst HVM Testnet

## 1. Purpose

This guide describes the public profiles of HashBurst HVM Mainnet and Testnet, their Chain IDs, public EVM/JSON-RPC endpoints, compatible wallet configuration, minimum checks before operating, and the security boundaries between the two networks.

The guide is intended for users, developers, and integrators. It does not document validator topology, management addresses, internal paths, deployment procedures, or operational evidence material.

## 2. Official network profiles

| Parameter | Mainnet | Testnet |
| --- | --- | --- |
| Network name | HashBurst HVM Mainnet | HashBurst HVM Testnet |
| Decimal Chain ID | `4735489` | `4735490` |
| Hexadecimal EVM Chain ID | `0x484201` | `0x484202` |
| Native asset | HBT | Test HBT (`tHBT`) |
| EVM decimals | `18` | `18` |
| Purpose | production network | development, integration, and testing |

Mainnet and Testnet are distinct domains. Funds, nonces, state, and results obtained on Testnet must not be interpreted as Mainnet assets or state.

## 3. Network status

HashBurst HVM Mainnet is the production network. The project's latest canonical state records the production network as active.

HashBurst HVM Testnet remains a separate network for development, integration, wallet/Web3 testing, and application verification before Mainnet use.

Historical repository documents may describe Mainnet as not yet active. Those references represent the state at the time they were written and do not supersede the more recent final production acceptance.

## 4. Public EVM endpoints

### Mainnet

HTTPS JSON-RPC:

```text
https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

WebSocket:

```text
wss://blockchainapi.one/api/hashburst/hvm/mainnet/evm/ws
```

### Testnet

HTTPS JSON-RPC:

```text
https://blockchainapi.one/api/hashburst/hvm/testnet/evm
```

WebSocket:

```text
wss://blockchainapi.one/api/hashburst/hvm/testnet/evm/ws
```

Use only published HTTPS/WSS endpoints and always verify the returned Chain ID before signing or submitting a transaction.

## 5. Chain ID verification

The minimum check for an EVM endpoint is `eth_chainId`.

Mainnet:

```bash
curl -fsS -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

The `result` field must be:

```text
0x484201
```

Testnet:

```bash
curl -fsS -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/testnet/evm
```

The `result` field must be:

```text
0x484202
```

If the Chain ID does not match, stop the operation.

## 6. Verification with net_version

When exposed by the endpoint, `net_version` provides the Chain ID in decimal form.

Expected values:

```text
Mainnet: 4735489
Testnet: 4735490
```

`eth_chainId` remains the primary EVM check. A client must reject a network other than the selected network.

## 7. EVM wallet configuration

For a wallet that supports adding EVM networks, configure the selected profile with the network name, Chain ID, and RPC URL shown in this guide.

### Mainnet

```text
Network name: HashBurst HVM Mainnet
Chain ID: 4735489
Chain ID (hex): 0x484201
Currency symbol: HBT
RPC URL: https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

### Testnet

```text
Network name: HashBurst HVM Testnet
Chain ID: 4735490
Chain ID (hex): 0x484202
Currency symbol: tHBT
RPC URL: https://blockchainapi.one/api/hashburst/hvm/testnet/evm
```

After adding the network, verify `eth_chainId` again.

## 8. MetaMask and EIP-1193 providers

Browser applications may request network addition or switching through an EIP-1193-compatible provider, for example with `wallet_addEthereumChain` and `wallet_switchEthereumChain`.

The application must verify the Chain ID before enabling operations that require a signature. It must not assume that the wallet remained on the previously selected network.

Wallet approval remains under the user's control.

## 9. HBT and tHBT

HBT is the native asset used on HashBurst HVM Mainnet.

`tHBT` identifies the test asset used in the Testnet EVM profile. Testnet funds do not represent Mainnet HBT and must not be accounted for or presented as production assets.

An application should clearly display the current network when showing balances, fees, or signature requests.

## 10. Accounts and key custody

User accounts must remain under the control of their respective owner. A private key, seed phrase, or keystore must not be sent to an RPC endpoint or placed in documentation, repositories, issues, pull requests, or logs.

Founder keys, validator/node identities, and release-signing keys belong to different operational domains and must not be used as ordinary application wallets.

Key handling follows the C4 Secure Signing & Keystore Handling Guide.

## 11. Testnet before Mainnet

For new integrations, first perform at least the following on Testnet:

1. Chain ID verification;
2. wallet connection;
3. balance reading;
4. fee/gas estimation when applicable;
5. signing a test transaction;
6. receipt verification;
7. error, timeout, and wrong-network handling.

Success on Testnet reduces integration risk but does not automatically guarantee economic or operational behavior on Mainnet.

## 12. Transactions and signing

Before requesting a signature, an application should display at least the network, account, recipient, value, and relevant operation data.

Immediately before signing, the Chain ID must be checked again. On mismatch:

```text
EXPECTED_CHAIN != OBSERVED_CHAIN
=> FAIL_CLOSED
```

Do not ask the user to blindly resubmit a transaction after a timeout. First verify its hash, receipt, nonce, and observable state.

## 13. JSON-RPC and Web3 compatibility

The EVM endpoints expose a controlled set of methods compatible with Web3 integration. Documentable fundamental methods include `eth_chainId`, `net_version`, `web3_clientVersion`, `eth_blockNumber`, and EVM methods authorized by the public gateway.

EVM compatibility does not imply that every Ethereum method, administrative namespace, or account-management method is publicly available.

A client must correctly handle `method not found`, RPC errors, rate limiting, and timeouts.

## 14. WebSocket

The WSS endpoints allow compatible applications to use WebSocket functionality published by the gateway.

WSS availability does not authorize a client to assume support for every subscription type. Software must negotiate the required functionality and handle disconnection, timeout, and reconnection without duplicating operations with economic effects.

Use `wss://`, not unencrypted WebSocket, for public services.

## 15. Endpoint security

An RPC endpoint is a network interface, not a keystore.

Never send:

- private keys;
- seed phrases;
- wallet passwords;
- keystore files with credentials;
- tokens or secrets not required by the specific API.

Transactions should be signed by the user's wallet or authorized component and then transmitted using supported public functionality.

## 16. Mainnet/Testnet separation

Applications and automation must treat Mainnet and Testnet as separate environments.

At minimum, it is recommended to separate:

- configuration;
- expected Chain ID;
- caches;
- application databases when they contain network-dependent state;
- metrics and logs;
- test funds and production funds.

Do not copy economic assumptions from Testnet to Mainnet.

## 17. Fail-closed troubleshooting

If a connection does not work:

1. verify HTTPS/TLS;
2. call `eth_chainId`;
3. compare the result with the expected profile;
4. verify that the wallet displays the same network;
5. inspect the JSON-RPC error;
6. avoid automatic retries of non-idempotent transactions until the previous state is known.

Do not bypass a Chain ID mismatch by changing the locally expected value.

## 18. Operational checklist

Before using HashBurst HVM with a wallet or application:

- [ ] I explicitly selected Mainnet or Testnet;
- [ ] I am using the HTTPS/WSS endpoint for the correct profile;
- [ ] `eth_chainId` returns the expected value;
- [ ] the wallet displays the correct network;
- [ ] I am not exporting private keys or seed phrases;
- [ ] for a new integration I tested on Testnet first;
- [ ] before signing I recheck network, account, recipient, and value;
- [ ] on mismatch or ambiguous state I fail closed.

This guide documents the public network interface and does not replace internal validator-management or release procedures.
