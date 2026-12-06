# HashBurst Deployment & Operations Guide

## Edizione italiana

**Baseline:** HashBurst Node Installer v2.2.0  
**Release source commit:** `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

## 1. Scopo e campo di applicazione

Questa guida definisce il processo operativo canonico per il deployment, l'attivazione, la verifica, la gestione ordinaria, l'aggiornamento, il rollback, il recovery e la dismissione controllata di un nodo HashBurst.

La procedura copre acquisizione e verifica della release, configurazione autorizzata, enrollment locale, identity binding, attivazione dei servizi e controlli di health e readiness.

La guida è intenzionalmente separata dalla cronologia interna dei gate di sviluppo, dalle evidenze forensi e dalle procedure riservate di amministrazione dell'infrastruttura.

## 2. Principi operativi

Ogni deployment HashBurst deve essere riproducibile, verificabile e riconducibile a una release autorizzata.

Le operazioni devono rispettare i seguenti principi:

- provenienza verificabile degli artifact;
- verifica dell'integrità prima dell'attivazione;
- separazione tra artifact immutabili e configurazione locale;
- minimo privilegio;
- custodia locale delle identità crittografiche;
- attivazione esplicita dei servizi;
- verifica di health e readiness;
- possibilità di rollback controllato;
- conservazione delle informazioni necessarie al recovery.

## 3. Prerequisiti

Prima del deployment verificare che il sistema soddisfi i requisiti della release Node Installer utilizzata.

Devono essere disponibili almeno:

- sistema operativo supportato;
- accesso amministrativo autorizzato;
- connettività necessaria al ruolo del nodo;
- spazio disco sufficiente;
- strumenti di verifica dell'integrità;
- configurazione temporale affidabile;
- directory di installazione e runtime con ownership e permessi appropriati.

L'operatore deve conoscere il ruolo previsto per il nodo e utilizzare esclusivamente configurazioni compatibili con tale ruolo.

## 4. Acquisizione della release

La release deve essere acquisita esclusivamente dal canale ufficiale previsto dal progetto HashBurst.

L'operatore deve identificare con precisione:

- versione della release;
- repository di origine;
- commit o riferimento sorgente autorizzato;
- artifact previsto;
- eventuale manifest di integrità o provenienza associato.

Per questa edizione della guida, la baseline operativa è **HashBurst Node Installer v2.2.0**, associata al source commit:

`6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

## 5. Provenienza e integrità

Prima dell'installazione deve essere verificata la corrispondenza tra l'artifact acquisito e la provenienza dichiarata dalla release.

Quando sono pubblicati digest SHA-256, manifest o altri metadati di verifica, questi devono essere controllati prima dell'esecuzione dell'artifact.

Un artifact che non supera la verifica di integrità non deve essere installato o attivato.

La verifica della provenienza non sostituisce la verifica dell'integrità e viceversa: entrambe concorrono alla decisione di autorizzazione del deployment.

## 6. Release store immutabile

Gli artifact verificati dovrebbero essere conservati in un release store locale trattato come immutabile.

Una release già verificata non deve essere modificata in-place.

Aggiornamenti e correzioni devono essere introdotti come nuova release o nuovo artifact verificabile, mantenendo distinguibili la versione precedente e quella successiva.

Questo modello consente rollback deterministici e semplifica le verifiche successive.

## 7. Configurazione autorizzata

La configurazione del nodo deve essere separata dagli artifact della release.

Prima dell'attivazione verificare:

- ruolo del nodo;
- network selezionato;
- parametri di rete;
- endpoint necessari;
- directory dati;
- ownership;
- permessi;
- policy di avvio;
- configurazioni specifiche previste dalla release.

Non utilizzare configurazioni provenienti da ambienti differenti senza una verifica esplicita della loro compatibilità.

## 8. Enrollment e identity binding

L'enrollment associa l'istanza installata alla propria identità operativa secondo il modello previsto dalla release.

L'identity binding deve essere eseguito localmente e senza esportazione delle chiavi private.

Founder keys, validator keys e identità private dei nodi rimangono sotto la custodia prevista dalla rispettiva policy operativa e non devono essere incorporate negli artifact pubblici della release.

La documentazione pubblica può descrivere il processo di enrollment e le relative verifiche senza esporre materiale crittografico riservato.

## 9. Installazione

L'installazione deve utilizzare l'artifact verificato e la configurazione autorizzata.

Prima di modificare un'installazione esistente:

1. identificare la versione attiva;
2. verificare lo stato dei servizi;
3. preservare i dati richiesti dalla strategia di recovery;
4. verificare la disponibilità della release precedente se è previsto rollback;
5. applicare la nuova release secondo la procedura ufficiale.

L'installazione non deve implicitamente autorizzare l'attivazione di servizi non previsti.

## 10. Attivazione dei servizi

Dopo l'installazione, i servizi devono essere attivati in modo esplicito secondo il ruolo del nodo.

Verificare separatamente:

- configurazione caricata;
- servizio enabled quando previsto;
- servizio active;
- assenza di errori immediati di startup;
- disponibilità degli endpoint richiesti.

L'avvio del processo non costituisce da solo prova di readiness.

## 11. Health e readiness

La verifica post-deployment deve distinguere tra health del processo e readiness operativa.

I controlli possono includere, secondo il ruolo:

- stato del servizio;
- endpoint di health;
- endpoint di readiness;
- connettività di rete;
- sincronizzazione;
- disponibilità delle API previste;
- stato dei peer;
- avanzamento della chain quando applicabile.

Un nodo deve essere considerato operativo soltanto quando i controlli previsti per il suo ruolo risultano soddisfatti.

## 12. Verifica post-deployment

Dopo l'attivazione registrare almeno:

- versione installata;
- riferimento della release;
- risultato della verifica di integrità;
- configurazione o profilo operativo utilizzato;
- stato finale dei servizi;
- risultato dei controlli di health e readiness;
- timestamp dell'operazione.

Non è necessario includere nei report pubblici credenziali, chiavi private o altri segreti.

## 13. Operazioni ordinarie

La gestione ordinaria deve privilegiare operazioni osservabili e reversibili.

Le attività tipiche comprendono:

- verifica dello stato dei servizi;
- verifica dello spazio disco;
- controllo della sincronizzazione;
- controllo della connettività;
- consultazione dei log;
- verifica degli endpoint;
- rotazione dei log quando prevista;
- controllo delle versioni installate.

Le modifiche manuali agli artifact della release devono essere evitate.

## 14. Logging e osservabilità

I log devono consentire la diagnosi operativa senza diventare un canale di esposizione di segreti.

Evitare di registrare:

- chiavi private;
- credenziali;
- token di autenticazione;
- materiale di signing;
- informazioni riservate non necessarie alla diagnosi.

La retention deve essere proporzionata alle esigenze operative e alle policy applicabili.

## 15. Aggiornamento

Ogni aggiornamento deve essere trattato come transizione tra due release identificabili.

Prima dell'upgrade:

1. verificare la nuova release;
2. controllarne provenienza e integrità;
3. verificare i prerequisiti;
4. identificare la release attualmente attiva;
5. preparare il percorso di rollback;
6. preservare i dati necessari.

Dopo l'upgrade ripetere integralmente i controlli di health e readiness previsti.

## 16. Rollback

Il rollback deve riportare il nodo a una release precedentemente verificata e compatibile.

Il rollback non deve dipendere da artifact modificati dopo la loro verifica.

Dopo il ripristino:

- verificare la versione effettivamente attiva;
- verificare i servizi;
- verificare health e readiness;
- verificare la consistenza dei dati;
- registrare il risultato dell'operazione.

Il rollback è una procedura operativa di recovery e non sostituisce l'analisi della causa che ha reso necessario il ripristino.

## 17. Recovery

Le procedure di recovery devono preservare la distinzione tra software, configurazione, dati e identità crittografiche.

Il recovery deve utilizzare copie affidabili e coerenti con il ruolo del nodo.

Prima di rimettere il nodo in servizio verificare:

- integrità della release;
- configurazione;
- ownership e permessi;
- disponibilità dei dati;
- identità locale;
- stato dei servizi;
- health;
- readiness.

## 18. Sicurezza operativa

L'accesso amministrativo deve seguire il principio del minimo privilegio.

Le chiavi private non devono essere trasferite o incluse negli artifact di deployment salvo quando una specifica architettura lo richieda esplicitamente e sia prevista una procedura sicura dedicata.

Le operazioni sensibili devono mantenere separati:

- codice;
- release artifact;
- configurazione;
- identità;
- credenziali;
- materiale di signing;
- dati runtime.

Le procedure pubbliche non devono dipendere dalla conoscenza della topologia interna dell'infrastruttura HashBurst.

## 19. Dismissione del nodo

La dismissione deve essere intenzionale e verificabile.

Prima della rimozione definitiva:

1. arrestare i servizi;
2. verificare che il nodo non svolga più il ruolo assegnato;
3. preservare i dati richiesti dalle policy;
4. revocare o disassociare le identità quando previsto;
5. rimuovere credenziali non più necessarie;
6. gestire i dati residui secondo la policy applicabile;
7. registrare la conclusione della procedura.

La rimozione del software non implica automaticamente la revoca dell'identità del nodo.

## 20. Checklist operativa

Prima di considerare completato un deployment verificare:

- release ufficiale identificata;
- provenienza verificata;
- integrità verificata;
- artifact conservato senza modifiche;
- configurazione autorizzata;
- enrollment e identity binding completati quando previsti;
- identità crittografiche mantenute sotto corretta custodia;
- servizi correttamente installati;
- servizi attivi;
- health verificato;
- readiness verificata;
- versione finale registrata;
- percorso di rollback disponibile quando richiesto;
- informazioni di recovery disponibili;
- nessun segreto incluso nella documentazione operativa pubblica.

Questa checklist rappresenta il completamento operativo del deployment, non una ricostruzione della cronologia interna dei gate di sviluppo.
