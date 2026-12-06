# HashBurst — Guida API e Web3 IT

**Documento:** C7 — API/Web3 Guide
**Lingua:** Italiano
**Stato:** documentazione pubblica
**Ambito:** HVM Mainnet e Testnet

## 1. Scopo

Questa guida descrive l'accesso pubblico API/Web3 alla HashBurst Virtual Machine (HVM). Documenta profili di rete, trasporti JSON-RPC, identificazione della chain, integrazione wallet, firma client-side e confini della superficie RPC pubblica.

## 2. Profili di rete

| Rete | Chain ID decimale | Chain ID EVM | Asset |
| --- | ---: | --- | --- |
| HVM Mainnet | `4735489` | `0x484201` | HBT |
| HVM Testnet | `4735490` | `0x484202` | tHBT |

Applicazioni e wallet devono verificare il Chain ID prima di firmare o inviare transazioni.

## 3. Endpoint EVM pubblici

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

Questi endpoint EVM non devono essere confusi con eventuali route native HVM o endpoint operativi interni.

## 4. JSON-RPC

Le richieste HTTP seguono JSON-RPC 2.0. Esempio di identificazione della chain:

```sh
curl -sS -X POST   -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

Per Mainnet il valore atteso è `0x484201`; per Testnet `0x484202`.

## 5. net_version

`net_version` espone l'identificatore di rete in forma decimale:

```json
{"jsonrpc":"2.0","id":1,"method":"net_version","params":[]}
```

Valori attesi: `4735489` Mainnet e `4735490` Testnet. Un mismatch tra rete richiesta e risposta deve essere trattato come errore fail-closed.

## 6. Metodi EVM supportati

La gateway EVM implementa una superficie controllata che comprende metodi di identificazione, lettura stato, blocchi, transazioni, fee, log e invio di transazioni raw firmate. Tra i metodi presenti nell'implementazione:

`eth_chainId`, `net_version`, `net_listening`, `web3_clientVersion`, `eth_blockNumber`, `eth_getBalance`, `eth_getTransactionCount`, `eth_getCode`, `eth_getStorageAt`, `eth_call`, `eth_estimateGas`, `eth_getTransactionReceipt`, `eth_getTransactionByHash`, `eth_getBlockByNumber`, `eth_getBlockByHash`, `eth_gasPrice`, `eth_maxPriorityFeePerGas`, `eth_feeHistory`, `eth_getLogs`, `eth_sendRawTransaction`.

La presenza nell'implementazione non implica che ogni route, deployment o policy esponga automaticamente ogni metodo. Il client deve gestire `method not found`, policy restriction e altri errori JSON-RPC senza fallback insicuri.

## 7. Letture Web3

Le applicazioni possono interrogare altezza, saldo, nonce, codice, storage, receipt, transazioni e blocchi tramite i metodi EVM consentiti. Le letture devono essere considerate dati di una specifica chain e associate al Chain ID verificato.

## 8. Transazioni firmate

La superficie pubblica supporta l'invio di transazioni raw già firmate tramite `eth_sendRawTransaction`.

Il gateway pubblico non deve essere usato come custode delle chiavi dell'utente. La firma avviene nel wallet o nell'applicazione client autorizzata; il nodo riceve il payload firmato.

## 9. MetaMask

Per Testnet il profilo EIP-1193 verificato usa:

```text
chainId: 0x484202
chainName: HashBurst HVM Testnet
rpcUrl: https://blockchainapi.one/api/hashburst/hvm/testnet/evm
nativeCurrency: Test HBT (tHBT), 18 decimals
```

L'integrazione può usare `wallet_addEthereumChain` e successivamente verificare `eth_chainId`. Per Mainnet usare i parametri Mainnet pubblicati e non riutilizzare automaticamente il profilo Testnet.

## 10. Provider EIP-1193

Una dApp browser deve trattare il provider wallet come confine di autorizzazione dell'utente. Cambio account, cambio chain e rifiuto della firma devono essere gestiti esplicitamente. Non assumere che l'account o la chain iniziali restino invariati durante la sessione.

## 11. WebSocket

Gli endpoint WSS permettono il trasporto WebSocket previsto dalla gateway EVM. Il supporto di uno specifico metodo o subscription deve essere verificato rispetto alla superficie effettivamente esposta; la disponibilità WSS non equivale a compatibilità completa con ogni estensione Ethereum.

## 12. Mainnet e Testnet

Mainnet e Testnet sono domini distinti. Non riutilizzare automaticamente configurazioni, transazioni, nonce, aspettative di saldo o contesto di firma tra le due reti. Verificare sempre `eth_chainId` prima di un'operazione con effetti.

## 13. Gestione delle chiavi

Seed, mnemonic e private key restano nel wallet o nel dispositivo dell'utente. Le API pubbliche non richiedono founder key o validator key e non devono riceverle. Non inserire segreti in URL, query string, log, repository o documentazione.

## 14. Errori e fail-closed

Un client deve fermare l'operazione quando incontra almeno:

```text
CHAIN_ID_MISMATCH
UNSUPPORTED_METHOD
INVALID_SIGNATURE
RPC_ERROR
TRANSPORT_ERROR
UNEXPECTED_NETWORK
```

Un errore non autorizza il passaggio a endpoint non verificati o a una chain differente.

## 15. Compatibilità Ethereum

HVM offre una superficie EVM/JSON-RPC compatibile con i metodi implementati e autorizzati. Non va descritta come replica indiscriminata di ogni API Ethereum, namespace amministrativo, metodo account-management o estensione di provider.

## 16. Sicurezza endpoint

Usare HTTPS/WSS per endpoint pubblici. Verificare origine, Chain ID e risposta JSON-RPC. Le applicazioni non devono disabilitare la verifica TLS né trasformare endpoint interni o di amministrazione in fallback pubblici.

## 17. Esempio applicativo minimo

Sequenza raccomandata:

1. selezionare Mainnet o Testnet;
2. usare l'endpoint HTTPS/WSS pubblicato;
3. chiamare `eth_chainId`;
4. confrontare il risultato con il profilo atteso;
5. leggere lo stato necessario;
6. richiedere la firma al wallet locale;
7. inviare la transazione raw firmata;
8. verificare receipt e stato sulla stessa chain.

## 18. Checklist API/Web3

Prima della produzione verificare: endpoint corretto, TLS, Chain ID, separazione Mainnet/Testnet, metodi necessari realmente disponibili, firma client-side, nessuna chiave privata trasmessa, gestione errori fail-closed e nessuna dipendenza da namespace amministrativi non pubblici.
