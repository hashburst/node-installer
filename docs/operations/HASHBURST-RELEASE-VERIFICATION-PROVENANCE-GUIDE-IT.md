# HashBurst — Guida alla verifica e alla provenienza delle release

## 1. Scopo

Questa guida definisce il processo pubblico canonico per identificare, verificare e autorizzare una release HashBurst prima dell'installazione, dell'aggiornamento o del rollback.

La verifica della release deve essere completata prima che il relativo software venga considerato idoneo all'esecuzione.

Questa guida descrive il modello operativo pubblico e non costituisce una cronologia dei processi interni di sviluppo, test o deployment.

## 2. Modello di fiducia

La verifica di una release HashBurst distingue tre proprietà indipendenti:

- **integrità**: i contenuti ottenuti corrispondono ai digest attesi;
- **provenienza**: i contenuti possono essere ricondotti alla release e alla sorgente dichiarate;
- **autorizzazione**: quella specifica release è approvata per l'uso previsto.

La presenza di una sola proprietà non dimostra automaticamente le altre.

Una release è utilizzabile soltanto quando tutte le proprietà richieste dalla policy applicabile sono state verificate.

## 3. Identificazione della release

Ogni verifica deve iniziare identificando in modo non ambiguo:

- repository ufficiale;
- versione della release;
- tag della release, se presente;
- commit sorgente associato;
- set di artifact pubblicati;
- manifest e dati di provenienza applicabili;
- checksum o altri meccanismi di integrità pubblicati.

Per HashBurst Node Installer v2.2.0 il repository canonico è `hashburst/node-installer`.

## 4. Tag e source commit

Il tag identifica una release nel repository, mentre il source commit identifica esattamente lo stato del codice a cui la release è associata.

Per HashBurst Node Installer v2.2.0:

- release: `v2.2.0`;
- tag: `v2.2.0`;
- source commit: `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`.

Il tag annotato deve essere risolto fino al commit sottostante prima di confrontarlo con il source commit atteso.

Il nome del tag, da solo, non costituisce una prova sufficiente di provenienza o autorizzazione.

## 5. Artifact della release

Gli artifact devono essere acquisiti esclusivamente dalla distribuzione ufficiale prevista per la release.

Per v2.2.0 la distribuzione pubblica include materiale di verifica come:

- `RELEASE-MANIFEST-v2.2.0.txt`;
- `RELEASE-PROVENANCE-v2.2.0.txt`;
- `SHA256SUMS-v2.2.0.txt`;
- `RELEASE-ASSETS-SHA256-v2.2.0.txt`, quando fornito nella GitHub Release.

Gli artifact ottenuti da mirror non verificati, host non correlati o canali non autorizzati non devono essere installati.

## 6. Manifest

Il manifest descrive il contenuto previsto della release e fornisce un riferimento per determinare quali componenti appartengano al relativo set operativo.

Per v2.2.0 il manifest pubblico è `RELEASE-MANIFEST-v2.2.0.txt`.

L'operatore deve verificare che i file necessari all'operazione siano coerenti con il manifest applicabile.

La presenza di un file nel manifest non sostituisce la verifica crittografica della sua integrità.

## 7. SHA-256 e checksum

SHA-256 viene utilizzato per confrontare il contenuto acquisito con il digest pubblicato.

Quando è disponibile un checksum set compatibile, la verifica può essere eseguita, per esempio, con:

```sh
sha256sum -c SHA256SUMS-v2.2.0.txt
```

Ogni artifact richiesto deve produrre il risultato atteso.

Un digest differente deve essere trattato come errore di verifica e non come avvertimento ignorabile.

## 8. Verifica dell'integrità

`INTEGRITY_OK` significa che il contenuto verificato corrisponde esattamente al digest atteso per quello specifico oggetto.

L'integrità non dimostra, da sola:

- chi abbia pubblicato l'oggetto;
- da quale commit derivi;
- che l'oggetto sia autorizzato per produzione;
- che un artifact con lo stesso nome proveniente da un'altra sorgente sia equivalente.

Un checksum valido è quindi necessario quando previsto, ma non costituisce da solo una decisione completa di trust.

## 9. Verifica della provenienza

`PROVENANCE_OK` significa che la relazione fra repository, versione, tag, source commit e artifact è stata verificata secondo i metadati pubblicati e la policy applicabile.

La provenienza deve essere verificata utilizzando identificatori immutabili quando disponibili, in particolare commit SHA e digest crittografici.

Non si deve inferire la provenienza soltanto da nome del file, directory, numero di versione, branch o presenza dell'artifact su un sistema non ufficiale.

## 10. Verifica dell'autorizzazione

`AUTHORIZATION_OK` significa che la release verificata è autorizzata per lo specifico uso operativo.

L'autorizzazione è distinta sia dall'integrità sia dalla provenienza.

Un artifact può essere integro e avere provenienza corretta ma non essere autorizzato per un determinato ambiente, ruolo o momento operativo.

Analogamente, una dichiarazione di autorizzazione non consente di ignorare una verifica di integrità o provenienza fallita.

## 11. Firme e assenza di firma

Una firma crittografica deve essere considerata una proprietà verificabile soltanto quando la release pubblica effettivamente una firma e la policy definisce la chiave o l'identità di verifica attesa.

Il tag annotato `v2.2.0` di HashBurst Node Installer punta al source commit previsto, ma il tag verificato non contiene una firma crittografica.

Di conseguenza questa guida non descrive v2.2.0 come release firmata.

L'assenza di una firma non deve essere trasformata artificialmente in una verifica positiva.

Se una futura release richiede una firma:

```text
SIGNATURE_REQUIRED=yes
SIGNATURE_VALID!=yes
=> FAIL_CLOSED
```

## 12. Repository snapshot e published release asset

Un file presente nel branch corrente del repository e un asset pubblicato in una GitHub Release sono oggetti distinti e possono appartenere a momenti diversi del ciclo di pubblicazione.

Non devono essere considerati equivalenti soltanto perché hanno lo stesso nome.

In particolare, un file di provenienza conservato in uno snapshot del repository può rappresentare uno stato precedente alla pubblicazione finale, mentre l'asset della release può contenere metadati finalizzati successivamente.

La verifica deve quindi identificare l'oggetto esatto che viene controllato e il digest applicabile a quell'oggetto.

## 13. Procedura canonica di verifica

Prima di installare, aggiornare o eseguire rollback:

1. identificare repository e release ufficiali;
2. identificare il tag applicabile;
3. risolvere il tag fino al source commit;
4. confrontare il source commit con quello atteso;
5. acquisire gli artifact dal canale ufficiale;
6. acquisire manifest, provenance record e checksum applicabili;
7. verificare SHA-256 degli artifact richiesti;
8. verificare la coerenza del manifest;
9. verificare la provenienza della release;
10. verificare l'autorizzazione per l'uso previsto;
11. verificare eventuali firme soltanto quando previste;
12. conservare il risultato della verifica;
13. rendere disponibile all'installazione soltanto il contenuto verificato.

## 14. Fail-closed verification

La decisione canonica è:

```text
INSTALL_ALLOWED =
    INTEGRITY_OK
    AND PROVENANCE_OK
    AND AUTHORIZATION_OK
```

Qualunque proprietà richiesta che sia falsa, sconosciuta o non verificabile deve impedire l'installazione.

Sono condizioni fail-closed, fra le altre: digest non corrispondente, source commit inatteso, tag non risolvibile alla sorgente prevista, artifact mancante, manifest incoerente, provenienza ambigua, autorizzazione assente o firma richiesta ma assente/non valida.

Una verifica parziale non deve essere promossa a verifica completa.

## 15. Conservazione immutabile

Dopo la verifica, la release approvata dovrebbe essere conservata in una posizione identificata in modo immutabile dalla versione e/o dal digest.

Il lifecycle operativo deve poter determinare esattamente quale release è installata e quale release viene selezionata per upgrade o rollback.

Una release già verificata non deve essere sostituita silenziosamente da contenuti differenti mantenendo lo stesso identificatore locale.

## 16. Provenienza durante upgrade e rollback

Upgrade e rollback devono preservare il medesimo boundary di verifica applicato all'installazione iniziale.

Il rollback non autorizza l'uso di copie arbitrarie o non verificate di una release precedente.

La destinazione del rollback deve essere una release precedentemente verificata e conservata in modo identificabile.

Il passaggio fra versioni non deve modificare implicitamente l'autorità di rete, l'identità del nodo o il materiale crittografico protetto.

## 17. Verification record e audit

Per ogni verifica è opportuno conservare almeno versione, repository, tag, source commit, identificatori degli artifact, digest verificati, risultato del manifest, provenienza, autorizzazione, eventuale firma, data e contesto della verifica.

Il record deve consentire di ricostruire quale oggetto sia stato verificato senza richiedere la conservazione di credenziali, chiavi private o altri segreti.

## 18. Checklist operativa

Prima dell'uso di una release verificare che:

- repository e versione siano quelli attesi;
- il tag risolva al source commit previsto;
- gli artifact provengano dal canale ufficiale;
- manifest e provenance record siano quelli applicabili;
- tutti i digest richiesti corrispondano;
- snapshot del repository e release asset non siano confusi;
- eventuali firme siano verificate soltanto se realmente presenti e richieste;
- `INTEGRITY_OK=yes`;
- `PROVENANCE_OK=yes`;
- `AUTHORIZATION_OK=yes`;
- il risultato sia registrato;
- soltanto la release verificata sia resa disponibile al lifecycle operativo.

Se uno di questi requisiti obbligatori non può essere stabilito, la procedura deve terminare in stato fail-closed.
