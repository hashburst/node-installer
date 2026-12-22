# HashBurst — API di integrazione enterprise

**Stato:** Supplemento operativo candidato; funzionalità non pubblicate indicate esplicitamente.

## 1. Contratti pubblici

Usare la [guida API/Web3](HASHBURST-API-WEB3-GUIDE-IT.md) per endpoint HVM JSON-RPC pubblicati e metodi supportati. HVM Mainnet (`4735489` / `0x484201`) e Testnet (`4735490` / `0x484202`) sono distinte da TEP. Verificare `eth_chainId` via HTTPS prima di letture o firma; gestire gli errori senza ripiegare su endpoint non verificati.

## 2. Autenticazione e firma

Usare credenziali esplicite a perimetro limitato e firma lato client. Enrollment e migrazione Foundation richiedono issuer riconosciuti indipendentemente, termini approvati ed endpoint autorizzati; JSON-RPC pubblico HVM non è un endpoint di enrollment Foundation né un'API di gestione credenziali. Non trasmettere chiavi private o archivi personali a servizi enterprise.

## 3. Acceptance di integrazione

Testare API/versione pubblicata esatta, TLS, scelta chain, risposte d'errore, retry limitati, anti-replay, scope dei permessi e oscuramento dati di audit. Inviare transazioni HVM raw firmate soltanto sulla chain scelta e con autorizzazione esplicita. Non esporre provisioning amministrativo, operazioni economiche o database legacy presumendo che siano interfacce pubbliche. Consultare la [guida architettura](HASHBURST-REPOSITORY-ARCHITECTURE-GUIDE-IT.md).
