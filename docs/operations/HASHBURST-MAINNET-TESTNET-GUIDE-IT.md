# HashBurst — Guida ufficiale Mainnet & Testnet

**Documento:** C5 — Official Mainnet & Testnet Guide
**Lingua:** Italiano
**Stato:** documentazione operativa pubblica
**Ambito:** HashBurst HVM Mainnet e HashBurst HVM Testnet

## 1. Scopo

Questa guida descrive i profili pubblici di HashBurst HVM Mainnet e Testnet, i relativi Chain ID, gli endpoint EVM/JSON-RPC pubblici, la configurazione dei wallet compatibili, le verifiche minime prima di operare e i confini di sicurezza tra le due reti.

La guida è destinata a utenti, sviluppatori e integratori. Non documenta topologia dei validator, indirizzi di gestione, percorsi interni, procedure di deployment o materiale di evidenza operativa.

## 2. Profili ufficiali delle reti

| Parametro | Mainnet | Testnet |
| --- | --- | --- |
| Nome rete | HashBurst HVM Mainnet | HashBurst HVM Testnet |
| Chain ID decimale | `4735489` | `4735490` |
| Chain ID EVM esadecimale | `0x484201` | `0x484202` |
| Asset nativo | HBT | Test HBT (`tHBT`) |
| Decimali EVM | `18` | `18` |
| Finalità | rete di produzione | sviluppo, integrazione e collaudo |

Mainnet e Testnet sono domini distinti. Fondi, nonce, stato e risultati ottenuti su Testnet non devono essere interpretati come asset o stato Mainnet.

## 3. Stato delle reti

HashBurst HVM Mainnet è la rete di produzione. Lo stato canonico più recente del progetto registra la produzione come attiva.

HashBurst HVM Testnet rimane una rete separata destinata a sviluppo, integrazione, prove wallet/Web3 e verifica delle applicazioni prima dell'uso su Mainnet.

Documenti storici del repository possono descrivere Mainnet come non ancora attiva: tali riferimenti rappresentano lo stato al momento della loro redazione e non sostituiscono l'accettazione finale di produzione più recente.

## 4. Endpoint EVM pubblici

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

Usare esclusivamente endpoint HTTPS/WSS pubblicati e verificare sempre il Chain ID restituito prima di firmare o inviare una transazione.

## 5. Verifica del Chain ID

Il controllo minimo di un endpoint EVM è `eth_chainId`.

Mainnet:

```bash
curl -fsS -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/mainnet/evm
```

Il campo `result` deve essere:

```text
0x484201
```

Testnet:

```bash
curl -fsS -H 'Content-Type: application/json'   --data '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'   https://blockchainapi.one/api/hashburst/hvm/testnet/evm
```

Il campo `result` deve essere:

```text
0x484202
```

Se il Chain ID non coincide, interrompere l'operazione.

## 6. Verifica con net_version

Quando esposto dall'endpoint, `net_version` fornisce il Chain ID in forma decimale.

Valori attesi:

```text
Mainnet: 4735489
Testnet: 4735490
```

`eth_chainId` rimane il controllo EVM principale. Un client deve rifiutare una rete diversa da quella selezionata.

## 7. Configurazione wallet EVM

Per un wallet compatibile con l'aggiunta di reti EVM, configurare il profilo selezionato con nome rete, Chain ID e URL RPC indicati in questa guida.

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

Dopo l'aggiunta della rete, verificare nuovamente `eth_chainId`.

## 8. MetaMask e provider EIP-1193

Le applicazioni browser possono richiedere l'aggiunta o il cambio rete tramite un provider compatibile EIP-1193, ad esempio usando `wallet_addEthereumChain` e `wallet_switchEthereumChain`.

L'applicazione deve verificare il Chain ID prima di abilitare operazioni che richiedono firma. Non deve presumere che il wallet sia rimasto sulla rete precedentemente selezionata.

L'approvazione nel wallet resta sotto il controllo dell'utente.

## 9. HBT e tHBT

HBT è l'asset nativo utilizzato sulla Mainnet HashBurst HVM.

`tHBT` identifica l'asset di test utilizzato nel profilo EVM Testnet. I fondi Testnet non rappresentano HBT Mainnet e non devono essere contabilizzati o presentati come asset di produzione.

Un'applicazione deve mostrare chiaramente la rete corrente quando visualizza saldo, fee o richiesta di firma.

## 10. Account e custodia delle chiavi

Gli account utente devono rimanere sotto il controllo del relativo titolare. Una chiave privata, seed phrase o keystore non deve essere inviata a un endpoint RPC né inserita in documentazione, repository, issue, pull request o log.

Le chiavi founder, validator/node identity e release-signing appartengono a domini operativi differenti e non devono essere utilizzate come normali wallet applicativi.

La gestione delle chiavi segue il documento C4 Secure Signing & Keystore Handling Guide.

## 11. Testnet prima della Mainnet

Per nuove integrazioni, eseguire prima su Testnet almeno:

1. verifica del Chain ID;
2. connessione wallet;
3. lettura del saldo;
4. stima delle fee/gas quando applicabile;
5. firma di una transazione di prova;
6. verifica della receipt;
7. gestione di errore, timeout e rete errata.

Il successo su Testnet riduce il rischio di integrazione ma non garantisce automaticamente il comportamento economico o operativo su Mainnet.

## 12. Transazioni e firma

Prima di chiedere una firma, un'applicazione deve mostrare almeno rete, account, destinatario, valore e dati rilevanti dell'operazione.

Immediatamente prima della firma deve essere ricontrollato il Chain ID. In caso di mismatch:

```text
EXPECTED_CHAIN != OBSERVED_CHAIN
=> FAIL_CLOSED
```

Non chiedere all'utente di reinviare alla cieca una transazione dopo timeout: verificare prima hash, receipt, nonce e stato osservabile.

## 13. JSON-RPC e compatibilità Web3

Gli endpoint EVM espongono un insieme controllato di metodi compatibili con l'integrazione Web3. Tra i metodi fondamentali documentabili figurano `eth_chainId`, `net_version`, `web3_clientVersion`, `eth_blockNumber` e metodi EVM autorizzati dal gateway pubblico.

La presenza di compatibilità EVM non implica che ogni metodo Ethereum, namespace amministrativo o metodo di gestione account sia pubblicamente disponibile.

Un client deve gestire correttamente `method not found`, errori RPC, rate limiting e timeout.

## 14. WebSocket

Gli endpoint WSS permettono alle applicazioni compatibili di usare le funzionalità WebSocket pubblicate dal gateway.

La disponibilità di WSS non autorizza il client a presumere il supporto di ogni tipo di subscription. Il software deve negoziare le funzionalità richieste e gestire disconnessione, timeout e riconnessione senza duplicare operazioni con effetti economici.

Usare `wss://`, non WebSocket non cifrato, per i servizi pubblici.

## 15. Sicurezza degli endpoint

Un endpoint RPC è un'interfaccia di rete, non un keystore.

Non inviare mai:

- private key;
- seed phrase;
- password del wallet;
- file keystore con credenziali;
- token o secret non necessari alla specifica API.

Le transazioni devono essere firmate dal wallet o dal componente autorizzato dell'utente e poi trasmesse secondo le funzionalità pubbliche supportate.

## 16. Separazione Mainnet/Testnet

Applicazioni e automazioni devono trattare Mainnet e Testnet come ambienti separati.

È raccomandato separare almeno:

- configurazioni;
- Chain ID atteso;
- cache;
- database applicativi quando contengono stato dipendente dalla rete;
- metriche e log;
- fondi di test e fondi di produzione.

Non copiare assunzioni economiche dalla Testnet alla Mainnet.

## 17. Troubleshooting fail-closed

Se una connessione non funziona:

1. verificare HTTPS/TLS;
2. chiamare `eth_chainId`;
3. confrontare il risultato con il profilo atteso;
4. verificare che il wallet mostri la stessa rete;
5. controllare l'errore JSON-RPC;
6. evitare retry automatici di transazioni non idempotenti finché lo stato precedente non è noto.

Non aggirare un mismatch del Chain ID modificando localmente il valore atteso.

## 18. Checklist operativa

Prima di usare HashBurst HVM con un wallet o un'applicazione:

- [ ] ho scelto esplicitamente Mainnet o Testnet;
- [ ] uso l'endpoint HTTPS/WSS del profilo corretto;
- [ ] `eth_chainId` restituisce il valore atteso;
- [ ] il wallet mostra la rete corretta;
- [ ] non sto esportando chiavi private o seed phrase;
- [ ] su una nuova integrazione ho eseguito prima i test su Testnet;
- [ ] prima di una firma ricontrollo rete, account, destinatario e valore;
- [ ] in caso di mismatch o stato ambiguo applico fail-closed.

Questa guida documenta l'interfaccia pubblica delle reti e non sostituisce le procedure interne di gestione dei validator o di release.
