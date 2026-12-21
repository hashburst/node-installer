# HashBurst — Aggiornamento nodo esistente

**Stato:** Supplemento operativo candidato; funzionalità non pubblicate indicate esplicitamente.

## 1. Verifiche preliminari

Registrare release in esecuzione, identità, rete, journal persistente e configurazione servizi. Verificare capacità e ripristino cifrato collaudato. Consultare la [guida operativa](HASHBURST-DEPLOYMENT-OPERATIONS-GUIDE-IT.md) e verificare il nuovo artefatto ufficiale prima di modificare lo stato.

## 2. Aggiornamento

Usare la procedura lifecycle della versione, non un installer copiato da altre release. Su HVM v2.2.0 la guida pubblica documenta `hb-hvm-lifecycle upgrade`; verificare `--help` e fornire target verificato, root d'installazione e root dell'identità esistente. Preparare prima dell'attivazione, separare runtime e stato e verificare identità, riferimenti wallet, journal anti-replay e salute dopo la modifica.

## 3. Rollback e condizioni di arresto

Se integrità, disponibilità, identità o stato cambiano in modo inatteso, arrestare l'attivazione e usare il rollback ufficiale compatibile. Su v2.2.0 consultare `hb-hvm-lifecycle rollback`. Verificare lo stato ripristinato, versione e salute dei servizi; non ricreare né sovrascrivere identità. Non aggirare firma o autorizzazioni per ottenere un esito positivo.
