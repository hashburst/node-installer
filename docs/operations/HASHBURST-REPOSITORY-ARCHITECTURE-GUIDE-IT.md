# HashBurst — Guida all'Architettura dei Repository IT

**Documento:** C8 — Repository Architecture Guide
**Lingua:** Italiano
**Stato:** documentazione pubblica

## 1. Scopo

Questa guida definisce i confini dei principali repository HashBurst. Il repository appropriato si sceglie in base alla responsabilità del componente, non alla semplice presenza storica di codice simile.

## 2. Principio di autorità

La documentazione corrente, i release artifact e il codice canonico della specifica linea prevalgono su README, script o snapshot storici. Un riferimento conservato per compatibilità o provenienza non trasferisce automaticamente l'autorità al repository che lo contiene.

## 3. hashburst/blockchain

`hashburst/blockchain` è il repository pubblico della blockchain e contiene la linea HVM, ledger, consenso, networking blockchain, JSON-RPC/EVM e materiale di protocollo/deployment della chain.

È la sorgente primaria per il comportamento della chain e della gateway HVM attuale, ma contiene anche documentazione storica: lo stato corrente va ricavato dagli artifact canonici più recenti, non da snapshot obsoleti.

## 4. hashburst/blockchain-hvm-framework

`hashburst/blockchain-hvm-framework` contiene il framework HVM, implementazioni e servizi applicativi/SDK di riferimento, componenti DeFi/scalability e interfacce web/backend del framework.

Non sostituisce il repository `blockchain` come autorità della chain production né il Node Installer come percorso di installazione production.

## 5. hashburst/node

`hashburst/node` è il repository canonico del runtime HashBurst Node. Gestisce identità persistente, enrollment integration, control plane firmato, anti-replay, capability, integrazione MiningControlProvider/AI1 e confini verso TEP, P2P/Federation e Sovereignty.

L'esecuzione arbitraria di shell e l'esportazione delle chiavi private non fanno parte del contratto di controllo.

## 6. hashburst/node-installer

`hashburst/node-installer` è il layer production di installazione e lifecycle. Consuma release pubblicate/verificate, configura il runtime autorizzato, lega identità pubbliche, genera servizi, verifica readiness e gestisce upgrade/rollback tra release verificate.

Non inventa autorità di rete, identità validator, bootnode o chiavi private.

## 7. hashburst/tep

`hashburst/tep` è il repository canonico della famiglia di protocolli e runtime TEP. Comprende identità/indirizzamento TEP, ledger TEP, TEP Proof of History, encoding deterministico, discovery, routing, federation e meccanismi di recovery.

Il **TEP Ledger è separato dalla blockchain pubblica HashBurst/HVM**. La separazione deve essere mantenuta nelle integrazioni applicative.

## 8. hashburst/mining-accelerator

`hashburst/mining-accelerator` è il repository canonico dell'ottimizzazione mining AI1. AI1 osserva, predice, decide e produce proposte firmate; l'autorizzazione e l'applicazione appartengono al control plane del Node e al provider locale.

TEP, Federation, wallet e controllo arbitrario del miner restano fuori dall'Accelerator.

## 9. HashBurst-Blockchain-WebApp-Core

`hashburst/HashBurst-Blockchain-WebApp-Core` è un'applicazione web/client che integra blockchain, wallet locale, IPFS e funzioni di interfaccia. È un consumer dei servizi HashBurst, non l'autorità del protocollo HVM, del TEP o del processo di installazione.

Configurazioni o riferimenti di versione presenti nel WebApp devono essere verificati contro le sorgenti canoniche prima di essere trattati come stato corrente.

## 10. Separazione HVM e TEP

HVM e TEP hanno ledger e responsabilità differenti. HVM gestisce la blockchain pubblica e la superficie EVM/Web3; TEP gestisce il proprio protocollo di trasporto, identità, addressing, ledger e resilienza.

Un'applicazione può integrarli entrambi senza fondere i rispettivi domini di fiducia.

## 11. Separazione Node e Installer

Il Node definisce runtime e contratto di controllo. Il Node Installer distribuisce e gestisce lifecycle di release autorizzate. Una modifica del runtime appartiene al repository Node; una modifica del processo di installazione/lifecycle appartiene al Node Installer.

## 12. Separazione Node e Mining Accelerator

AI1 produce analisi e proposte. Il Node verifica il contesto di controllo e decide se un'azione consentita possa procedere. Questo mantiene separati ottimizzazione, autorizzazione e applicazione.

## 13. Framework e produzione

Il framework HVM fornisce componenti, SDK, reference implementation e servizi applicativi. Le caratteristiche presenti nel framework non devono essere automaticamente dichiarate abilitate sulla chain production senza riscontro nel repository/profilo production canonico.

## 14. Applicazioni Web3

Le applicazioni Web3 consumano endpoint pubblici e mantengono le chiavi dell'utente lato client. Non devono importare founder key, validator key o segreti operativi dai repository infrastrutturali.

Le API pubbliche HVM sono documentate nella guida C7.

## 15. Versioning indipendente

Blockchain/HVM, TEP, Node, Node Installer e Mining Accelerator possono avere linee di versione differenti. La coincidenza numerica di versioni non deve essere assunta e una release di un repository non aggiorna implicitamente gli altri.

## 16. Codice storico e legacy

Directory legacy, tag, snapshot, script precedenti e documentazione archiviata possono essere conservati per provenienza, interoperabilità o audit. Devono rimanere distinguibili dal percorso canonico corrente.

Un file storico non è automaticamente una procedura production.

## 17. Regola di routing delle modifiche

Prima di aprire una modifica:

- protocollo/chain/EVM → `blockchain`;
- framework/SDK/reference HVM → `blockchain-hvm-framework`;
- runtime/control plane Node → `node`;
- installazione/lifecycle → `node-installer`;
- protocollo/runtime TEP → `tep`;
- AI1 mining optimization → `mining-accelerator`;
- esperienza web/client → repository applicativo pertinente.

Le modifiche cross-repository devono dichiarare esplicitamente dipendenze e compatibilità.

## 18. Checklist architetturale

Prima di pubblicare o integrare una funzione verificare: repository autorevole, versione effettiva, confine HVM/TEP, confine Node/Installer, confine Node/AI1, stato current-vs-legacy, assenza di segreti, compatibilità esplicita e documentazione aggiornata nella sede corretta.
