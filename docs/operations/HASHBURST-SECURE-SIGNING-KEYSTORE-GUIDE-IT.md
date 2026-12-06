# HashBurst — Guida alla gestione sicura di signing e keystore

## 1. Scopo

Questa guida definisce il modello pubblico canonico per la gestione sicura delle chiavi crittografiche, dei keystore e delle operazioni di firma nell'ecosistema HashBurst.

L'obiettivo è impedire che materiale segreto venga esposto, copiato in contesti non autorizzati o confuso fra ruoli differenti.

Questa guida stabilisce principi e procedure operative pubbliche; non documenta topologie interne, credenziali, percorsi privati o procedure forensi riservate.

## 2. Modello delle chiavi e separazione dei ruoli

Le chiavi devono essere classificate in base alla funzione e mantenute separate.

Le principali classi sono:

- chiavi founder o di autorità di livello superiore;
- chiavi validator e identità operative dei nodi;
- chiavi di release signing, quando previste;
- chiavi o credenziali di automazione con privilegi limitati;
- chiavi pubbliche e identificatori destinati alla distribuzione.

Una chiave appartenente a un ruolo non deve essere riutilizzata per un altro ruolo soltanto per convenienza operativa.

La separazione dei ruoli riduce l'impatto di una compromissione e rende più chiara l'attribuzione delle operazioni crittografiche.

## 3. Principio di non esportazione

Le chiavi private devono rimanere nel boundary di custodia previsto.

Quando un'operazione può essere completata localmente dal componente autorizzato, la chiave privata non deve essere esportata verso altri host, repository, pipeline CI/CD, sistemi di ticketing, documentazione o strumenti di collaborazione.

L'enrollment, la configurazione o la verifica di un nodo non devono richiedere l'esportazione delle chiavi private founder o validator.

Le procedure devono preferire lo scambio di chiavi pubbliche, fingerprint, challenge firmate o altri elementi verificabili che non rivelino il segreto.

## 4. Generazione sicura

Le chiavi devono essere generate con strumenti crittografici appropriati e con una sorgente di casualità sicura.

La generazione dovrebbe avvenire nel sistema o dispositivo destinato alla custodia della chiave, quando il modello operativo lo consente.

La procedura deve registrare il tipo di chiave, lo scopo, l'identificatore pubblico, la data di creazione e la policy applicabile senza registrare il materiale privato.

Chiavi di test, esempi o placeholder non devono essere promossi automaticamente a chiavi operative.

## 5. Custodia e keystore

Il keystore deve proteggere il materiale privato sia a riposo sia durante l'uso.

La soluzione di custodia può essere un keystore software protetto, un servizio di gestione delle chiavi, un HSM o altro meccanismo approvato dalla policy applicabile.

La scelta deve considerare almeno:

- sensibilità e ruolo della chiave;
- necessità di accesso automatico o manuale;
- possibilità di limitare l'uso della chiave senza esportarla;
- backup e recovery;
- auditabilità;
- rotazione e revoca.

Il keystore non deve essere trattato come un semplice file da distribuire fra sistemi.

## 6. Permessi filesystem e ownership

Quando il materiale crittografico è conservato su filesystem, accesso, ownership e permessi devono seguire il principio del minimo privilegio.

Soltanto l'identità di servizio o l'operatore autorizzato deve poter leggere il materiale privato necessario.

Directory e file sensibili non devono essere resi leggibili globalmente.

Un controllo dei permessi deve essere eseguito prima dell'uso della chiave e dopo operazioni di restore, migrazione o modifica del servizio.

I valori esatti di path, account e modalità possono dipendere dalla piattaforma e devono essere definiti dalla configurazione operativa autorizzata.

## 7. Secret e repository

Nessuna chiave privata, seed phrase, password, token sensibile o contenuto di keystore non protetto deve essere inserito nel repository Git.

Lo stesso divieto si applica a:

- commit e branch;
- issue e pull request;
- fixture e test data;
- file di esempio;
- documentazione;
- artifact di build;
- cache;
- log.

I template di configurazione devono utilizzare placeholder chiaramente non segreti.

La rimozione di un secret da un commit successivo non rende automaticamente sicuro un secret già pubblicato: in caso di esposizione deve essere considerata la rotazione o revoca.

## 8. Secret e CI/CD

Le pipeline CI/CD non devono stampare materiale privato nei log.

Quando una credenziale è necessaria, deve essere fornita attraverso il meccanismo di secret management autorizzato, con scope minimo e durata limitata quando possibile.

Le pipeline devono evitare:

- echo di secret;
- tracing della shell durante l'uso di credenziali;
- upload di keystore negli artifact;
- copia di secret in workspace persistenti non autorizzati;
- condivisione di una stessa credenziale fra ruoli indipendenti.

La capacità di leggere un repository non deve implicare automaticamente la capacità di firmare una release o operare come validator.

## 9. Founder key boundary

Le chiavi founder o di autorità superiore rappresentano un boundary distinto dalle normali operazioni del nodo.

Le procedure ordinarie di installazione, enrollment, health check, upgrade e rollback non devono richiedere l'esportazione della founder private key.

L'uso della founder key, quando previsto da una policy specifica, deve essere esplicito, limitato allo scopo autorizzato e separato dall'automazione ordinaria.

La documentazione pubblica non deve contenere il relativo materiale segreto.

## 10. Validator e node identity boundary

Ogni validator o nodo deve utilizzare l'identità prevista dalla configurazione autorizzata.

Le chiavi private validator o di identità non devono essere copiate fra nodi per semplificare il deployment.

L'identità pubblica può essere registrata, confrontata o utilizzata per verifiche di enrollment; il materiale privato deve rimanere nel proprio boundary di custodia.

Un restore non deve produrre accidentalmente due nodi operativi con la stessa identità privata quando la policy richiede identità univoche.

## 11. Release signing

Il release signing, quando adottato, deve utilizzare una chiave dedicata e distinta dalle chiavi founder, validator e node identity.

La firma deve riferirsi a un oggetto chiaramente identificato, per esempio un tag, un manifest o un artifact con digest determinato.

La policy deve specificare:

- quale oggetto viene firmato;
- quale identità o chiave è autorizzata a firmare;
- come viene distribuita la chiave pubblica o il trust anchor;
- come viene verificata la firma;
- come vengono gestite rotazione e revoca.

Una firma valida dimostra soltanto le proprietà definite dal relativo schema di firma e dalla policy; non sostituisce automaticamente ogni altra verifica di release.

## 12. Release v2.2.0 e assenza di firma

HashBurst Node Installer `v2.2.0` deve essere trattato secondo la provenienza effettivamente verificata.

Il tag annotato `v2.2.0` punta al source commit:

`6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`

Il tag verificato non contiene una firma crittografica.

Di conseguenza questa guida non retroattribuisce una firma a v2.2.0 e non descrive quella release come release firmata.

Le future policy di signing possono rafforzare le release successive senza modificare retroattivamente le proprietà storiche di v2.2.0.

## 13. Verifica delle firme

Quando una firma è prevista, la verifica deve identificare almeno:

- oggetto firmato;
- digest o contenuto verificato;
- firma;
- chiave pubblica o identità attesa;
- policy di autorizzazione;
- risultato della verifica.

La sola presenza di un file di firma non è sufficiente.

Il verificatore deve stabilire che la firma sia crittograficamente valida e che il firmatario sia autorizzato per quello specifico oggetto.

Quando la policy richiede una firma:

    SIGNATURE_REQUIRED=yes
    SIGNATURE_VALID!=yes
    => FAIL_CLOSED

## 14. Backup e recovery

Il backup delle chiavi deve essere coerente con la sensibilità del relativo ruolo.

Un backup deve proteggere confidenzialità, integrità e disponibilità del materiale senza creare copie incontrollate.

La procedura di recovery deve essere testabile senza pubblicare il segreto e deve definire chi è autorizzato ad attivarla.

Il restore deve preservare ownership, permessi, policy di accesso e associazione fra chiave e identità.

Il successo del restore del file non implica automaticamente che l'identità operativa sia pronta all'uso: devono essere completati i controlli previsti dalla policy.

## 15. Rotazione e revoca

Una chiave deve poter essere ruotata quando scade la policy, cambia il ruolo, viene sostituito il sistema di custodia o esiste un sospetto di compromissione.

La rotazione deve distinguere chiaramente vecchia e nuova identità e deve aggiornare i trust anchor o i riferimenti pubblici applicabili.

Una chiave compromessa non deve essere semplicemente copiata in un nuovo keystore.

Quando è disponibile un meccanismo di revoca, esso deve essere utilizzato secondo la policy.

I sistemi devono evitare di accettare indefinitamente una chiave revocata o sostituita.

## 16. Incident response

Una possibile esposizione di materiale privato deve essere trattata come evento di sicurezza.

Le azioni devono includere, secondo il ruolo e la policy applicabile:

1. interrompere l'ulteriore diffusione;
2. identificare la chiave e il relativo ambito;
3. determinare dove il materiale può essere stato copiato;
4. sospendere o revocare l'uso quando necessario;
5. generare una nuova chiave in un boundary sicuro;
6. aggiornare trust e autorizzazioni;
7. verificare i sistemi dipendenti;
8. conservare evidenza non segreta dell'incidente e della remediation.

Un secret esposto non deve essere considerato nuovamente sicuro soltanto perché il file pubblico è stato cancellato.

## 17. Audit e registrazione

L'audit deve registrare eventi e metadati utili senza registrare il materiale privato.

Possono essere registrati:

- identificatore della chiave;
- fingerprint pubblico;
- ruolo;
- operazione richiesta;
- oggetto firmato;
- digest;
- risultato;
- timestamp;
- identità autorizzata che ha richiesto l'operazione, quando applicabile.

I log devono evitare secret, password, seed phrase, contenuti del keystore e chiavi private.

L'accesso ai log deve seguire la relativa classificazione di sicurezza.

## 18. Checklist operativa

Prima di utilizzare una chiave o un keystore verificare che:

- il ruolo della chiave sia definito;
- la chiave sia separata dagli altri ruoli crittografici;
- il materiale privato rimanga nel boundary autorizzato;
- ownership e permessi siano corretti;
- repository, log e artifact non contengano secret;
- l'automazione utilizzi privilegi minimi;
- backup e recovery siano definiti;
- rotazione e revoca siano possibili;
- eventuali firme siano verificate contro l'identità autorizzata;
- l'assenza di firma non venga rappresentata come firma valida;
- audit e incident response non richiedano la divulgazione del segreto.

Se un requisito obbligatorio di custodia, autorizzazione o verifica non può essere stabilito, l'operazione deve terminare in stato fail-closed.
