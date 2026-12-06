# HashBurst — API and Web3 Guide EN

**Document:** C7 — API/Web3 Guide
**Language:** English
**Status:** public documentation
**Scope:** HVM Mainnet and Testnet

## 1. Purpose

This guide describes public API/Web3 access to the HashBurst Virtual Machine (HVM). It documents network profiles, JSON-RPC transports, chain identification, wallet integration, client-side signing, and the boundaries of the public RPC surface.

## 2. Network profiles

| Network | Decimal Chain ID | EVM Chain ID | Asset |
| --- | ---: | --- | --- |
| HVM Mainnet | `4735489` | `0x484201` | HBT |
| HVM Testnet | `4735490` | `0x484202` | tHBT |

Applications and wallets must verify the Chain ID before signing or submitting transactions.

## 3. Public EVM endpoints

Mainnet:

```text
HTTPS JSON-RPC: https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
WSS:            wss://blockchainapi.one/api/hashburst/hvm/mainnet/evm/ws
```

Testnet:

```text
HTTPS JSON-RPC: https://blockchainapi.one/api/hashburst/hvm/testnet/evm
WSS:            wss://blockchainapi.one/api/hashburst/hvm/testnet/evm/ws
```

These EVM endpoints must not be confused with native HVM routes or internal operational endpoints that may also exist.

## 4. JSON-RPC

HTTP requests use JSON-RPC 2.0. Chain-identification example:

```sh
curl -sS -X POST   -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

For Mainnet the expected value is `0x484201`; for Testnet it is `0x484202`.

## 5. net_version

`net_version` exposes the network identifier in decimal form:

```json
{"jsonrpc":"2.0","id":1,"method":"net_version","params":[]}
```

Expected values are `4735489` for Mainnet and `4735490` for Testnet. A mismatch between the requested network and the response must fail closed.

## 6. Supported EVM methods

The EVM gateway implements a controlled surface covering identification, state reads, blocks, transactions, fees, logs, and submission of signed raw transactions. Methods present in the implementation include:

`eth_chainId`, `net_version`, `net_listening`, `web3_clientVersion`, `eth_blockNumber`, `eth_getBalance`, `eth_getTransactionCount`, `eth_getCode`, `eth_getStorageAt`, `eth_call`, `eth_estimateGas`, `eth_getTransactionReceipt`, `eth_getTransactionByHash`, `eth_getBlockByNumber`, `eth_getBlockByHash`, `eth_gasPrice`, `eth_maxPriorityFeePerGas`, `eth_feeHistory`, `eth_getLogs`, `eth_sendRawTransaction`.

Presence in the implementation does not mean every route, deployment, or policy automatically exposes every method. Clients must handle `method not found`, policy restrictions, and other JSON-RPC errors without unsafe fallback.

## 7. Web3 reads

Applications can query height, balance, nonce, code, storage, receipts, transactions, and blocks through allowed EVM methods. Reads must be treated as data belonging to a specific chain and associated with a verified Chain ID.

## 8. Signed transactions

The public surface supports submission of already-signed raw transactions through `eth_sendRawTransaction`.

The public gateway must not be used as a custodian for user keys. Signing occurs in the authorized client wallet or application; the node receives the signed payload.

## 9. MetaMask

For Testnet, the verified EIP-1193 profile uses:

```text
chainId: 0x484202
chainName: HashBurst HVM Testnet
rpcUrl: https://blockchainapi.one/api/hashburst/hvm/testnet/evm
nativeCurrency: Test HBT (tHBT), 18 decimals
```

Integration may use `wallet_addEthereumChain` and then verify `eth_chainId`. For Mainnet, use the published Mainnet parameters and do not automatically reuse the Testnet profile.

## 10. EIP-1193 providers

A browser dApp must treat the wallet provider as the user's authorization boundary. Account changes, chain changes, and signature rejection must be handled explicitly. Do not assume the initial account or chain remains unchanged throughout a session.

## 11. WebSocket

The WSS endpoints provide the WebSocket transport exposed by the EVM gateway. Support for a particular method or subscription must be checked against the actual public surface; WSS availability does not imply compatibility with every Ethereum extension.

## 12. Mainnet and Testnet

Mainnet and Testnet are distinct domains. Do not automatically reuse configuration, transactions, nonces, balance expectations, or signing context across them. Always verify `eth_chainId` before an operation with effects.

## 13. Key handling

Seeds, mnemonics, and private keys remain in the user's wallet or device. Public APIs do not require founder or validator keys and must never receive them. Do not place secrets in URLs, query strings, logs, repositories, or documentation.

## 14. Errors and fail-closed behavior

A client must stop an operation on at least:

```text
CHAIN_ID_MISMATCH
UNSUPPORTED_METHOD
INVALID_SIGNATURE
RPC_ERROR
TRANSPORT_ERROR
UNEXPECTED_NETWORK
```

An error does not authorize switching to an unverified endpoint or another chain.

## 15. Ethereum compatibility

HVM provides an EVM/JSON-RPC surface compatible with implemented and authorized methods. It must not be described as an indiscriminate replica of every Ethereum API, administrative namespace, account-management method, or provider extension.

## 16. Endpoint security

Use HTTPS/WSS for public endpoints. Verify origin, Chain ID, and JSON-RPC response. Applications must not disable TLS verification or turn internal/administrative endpoints into public fallbacks.

## 17. Minimal application flow

Recommended sequence:

1. select Mainnet or Testnet;
2. use the published HTTPS/WSS endpoint;
3. call `eth_chainId`;
4. compare the result with the expected profile;
5. read required state;
6. request signing from the local wallet;
7. submit the signed raw transaction;
8. verify receipt and state on the same chain.

## 18. API/Web3 checklist

Before production verify: correct endpoint, TLS, Chain ID, Mainnet/Testnet separation, required methods actually available, client-side signing, no private-key transmission, fail-closed error handling, and no dependency on non-public administrative namespaces.
