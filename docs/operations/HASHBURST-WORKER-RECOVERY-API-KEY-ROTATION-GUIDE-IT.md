# HashBurst — Recupero worker e rotazione API-key

**Stato:** Supplemento operativo candidato; funzionalità non pubblicate indicate esplicitamente.

## 1. Identità e dati locali

HashBurst Identity Keystore conserva materiale d'identità cifrato localmente. Custodire archivio personale e keystore sul proprio dispositivo e mantenere una copia cifrata esterna. Identità Foundation, wallet HVM, identità TEP e credenziali worker circoscritte sono distinti. La rotazione live non è disponibile nella release pubblica corrente.

## 2. Anteprima locale guidata

Soltanto nell'anteprima locale revisionata di WebApp Core, aprire Identità, scegliere Crea HashBurst Identity Keystore oppure Usa HashBurst Identity Keystore esistente (o Ripristina backup personale), impostare la password locale e scaricare il backup cifrato. In Apri migrazione guidata usare il file `.hbtransfer` verificato e il suo codice di importazione privato separato; `.hbtransfer` non è un keystore. Conservare `.hbvault`, `.hbks` e la bozza cifrata `.hbdraft` fuori dal browser. Il trasferimento cifrato dell'anteprima è limitato a loopback. Non importare dati privati di migrazione nella WebApp pubblica; nessun account o credenziale viene attivato.

## 3. Autorità e transizione credenziali

Riprendere la stessa bozza cifrata. Confrontare tramite fonti indipendenti chiavi pubbliche degli issuer e termini approvati esatti; firmare localmente la challenge Foundation nativa e verificare certificato, binding di migrazione, scadenza e anti-replay. Una nuova API-key candidata non è una credenziale emessa. La sostituzione live richiede titolarità autorizzata, binding account/worker, verifica della sostituzione, destinazioni di payout preservate e piano approvato di revoca/recupero. Non revocare la chiave precedente perché passa un'anteprima. Il backup personale IPFS richiede quote/privacy approvate e ripristino cifrato verificato; generare un CID locale non equivale a pubblicare.
