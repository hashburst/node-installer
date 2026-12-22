# HashBurst — Configurazione mining e payout

**Stato:** Supplemento operativo candidato; funzionalità non pubblicate indicate esplicitamente.

## 1. Confine worker e pool

Usare un worker univoco autorizzato e il mapping pool/subaccount esistente verificato. Preservare destinazioni di payout e riferimenti wallet (incluse liste ordinate di più wallet). Non divulgare API-key, segreti del pool, seed o materiale di binding nei log o nel controllo versione. La titolarità è dimostrata dalle evidenze autorizzate del provider, non da inventari o fixture locali.

## 2. Runtime e raccomandazioni AI

Il runtime HM1 Foundation può autenticare la telemetria e applicare una transazione di configurazione firmata e autorizzata con acknowledgement e rollback; la raccomandazione shadow AI1 è soltanto consultiva. Preservare la compatibilità RainbowMiner ove richiesta e mantenere disabilitata l'applicazione automatica in produzione. L'acceptance reale isolata non dimostra mining produttivo, share o payout.

## 3. Autorizzazione e verifica

Prima di un canary produttivo verificare host, perimetro, worker, account, pool, algoritmo, autorizzazione del provider e destinazioni di payout non-custodial invariate. Rifiutare intent scaduti, ripetuti o non autorizzati. Verificare salute, acknowledgement autenticato e recupero. Nessun trasferimento fondi o cambio payout fa parte di un test installer; in assenza di autorizzazione fermarsi.
