# HashBurst Node Installer — Guida Pubblica IT

**Documento:** C6 — Node Installer Public Guide
**Lingua:** Italiano
**Stato:** documentazione operativa pubblica
**Linea documentata:** HashBurst Node Installer v2.2.0

## 1. Scopo

Questa guida descrive l'uso pubblico del **HashBurst Node Installer v2.2.0** per installare e gestire un runtime HVM da release pubblicate e verificate. Il modello separa autorità della release, configurazione specifica del nodo, identità pubblica, servizio e ciclo di vita.

La guida non sostituisce le policy di autorizzazione della rete e non fornisce identità, bootnode, checkpoint, chiavi private o autorità validator.

## 2. Versione e confine storico

La linea production documentata è **v2.2.0**. Il commit sorgente della release Node Installer è `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`.

La linea **v2.1.x** resta storica; `v2.1.6` è l'ultima distribuzione della precedente linea. Il file repository `install.sh` identifica ancora esplicitamente la versione `2.1.6` e non deve essere presentato come entry point HVM production v2.2.0.

## 3. Modello operativo v2.2.0

Il flusso production è composto da confini distinti:

1. acquisizione e verifica della release;
2. staging verificato;
3. promozione in uno store locale di release immutabili;
4. configurazione HVM autorizzata;
5. binding dell'identità pubblica locale;
6. generazione della definizione di servizio;
7. attivazione amministrativa del servizio;
8. verifica health/readiness;
9. upgrade o rollback esclusivamente verso release già verificate.

Ogni passaggio deve fallire chiuso quando un vincolo di integrità, provenienza, configurazione o identità non coincide.

## 4. Comandi production

La release v2.2.0 espone i seguenti comandi production:

- `hb-hvm-release` — acquisizione e verifica della release HVM;
- `hb-hvm-install` — promozione atomica della release verificata;
- `hb-hvm-configure` — configurazione deterministica Mainnet/Testnet;
- `hb-hvm-enroll` — binding di identità pubbliche già esistenti;
- `hb-hvm-service` — generazione della definizione di servizio;
- `hb-hvm-health` — verifica read-only del runtime;
- `hb-hvm-lifecycle` — upgrade e rollback tra release verificate.

Usare `--help` sul comando della versione installata per il contratto CLI effettivo.

## 5. Prerequisiti e piattaforma

Usare soltanto ambienti esplicitamente supportati dalla release. L'esecuzione di un installer Linux dentro VM, subsystem o container non implica supporto nativo Windows o macOS.

Il consumer della release richiede strumenti standard tra cui `curl`, `sha256sum`, `tar`, `openssl`, `awk`, `grep`, `cmp` e `mktemp`. I privilegi amministrativi sono richiesti solo per le operazioni che modificano percorsi o servizi di sistema.

## 6. Acquisizione e verifica della release

La release deve provenire dalla pubblicazione ufficiale HashBurst. Prima dell'installazione verificare versione, manifest, provenienza, checksum SHA-256 e, quando prevista dal pacchetto consumato, la firma della distribuzione.

Il consumer `hb-hvm-release` verifica il pacchetto HVM production, il trust anchor Ed25519 previsto, `SHA256SUMS.sig`, `SHA256SUMS`, `SOURCE_COMMIT` e gli artifact obbligatori prima di pubblicare lo staging verificato.

Un mismatch deve interrompere l'operazione:

```text
INTEGRITY_OK != yes => FAIL_CLOSED
PROVENANCE_OK != yes => FAIL_CLOSED
```

## 7. Staging verificato

Esempio concettuale con un percorso scelto dall'operatore:

```sh
hb-hvm-release --stage-dir /srv/hashburst/staging
```

Lo staging è pubblicato come verificato solo dopo il completamento dei controlli. Non modificare manualmente i file verificati e non trasformare uno staging non verificato in input di installazione.

## 8. Installazione atomica

`hb-hvm-install` accetta uno staging verificato e un root locale scelto dall'operatore:

```sh
hb-hvm-install \
  --verified-stage /srv/hashburst/staging/<RELEASE_TAG> \
  --install-root /srv/hashburst/hvm
```

Il comando promuove la release sotto `releases/<TAG>` e gestisce i puntatori `current` e `last-known-good`. Le directory di release sono trattate come immutabili dopo la promozione.

L'installazione filesystem non avvia, riavvia o abilita servizi.

## 9. Configurazione Mainnet e Testnet

`hb-hvm-configure` supporta `mainnet` e `testnet` e associa rispettivamente i Chain ID `4735489` e `4735490`.

Esempio strutturale:

```sh
hb-hvm-configure \
  --install-root /srv/hashburst/hvm \
  --config-root /etc/hashburst-hvm \
  --runtime-config-source /path/to/authorized-node-config.json \
  --network mainnet
```

La configurazione runtime è specifica del nodo e deve provenire dall'autorità appropriata. Non copiare la configurazione di un altro nodo.

## 10. Dati che l'installer non inventa

Il Node Installer non deve sintetizzare dati di autorità della rete. In particolare non inventa:

- `node_id`;
- `peer_id`;
- bootnode;
- genesis/checkpoint;
- identità validator;
- chiavi consensus;
- chiavi private operative.

Se tali dati sono richiesti, devono arrivare dal percorso di configurazione o custodia autorizzato.

## 11. Enrollment locale

`hb-hvm-enroll` lega alla configurazione identità **pubbliche già esistenti**. Non genera o esporta chiavi private, non esegue validator enrollment, non contatta un control plane e non invia transazioni blockchain.

Schema concettuale:

```sh
hb-hvm-enroll \
  --network mainnet \
  --config-root /etc/hashburst-hvm \
  --identity-root /var/lib/hashburst-hvm/identity \
  --node-id <PUBLIC_NODE_ID> \
  --peer-id <PUBLIC_PEER_ID> \
  --tep-public-key <PUBLIC_TEP_KEY>
```

Non inserire segreti nella shell history, nei documenti o nei log.

## 12. Servizio di sistema

`hb-hvm-service` genera una definizione di servizio solo dopo aver verificato il binding tra release, configurazione e identità.

La generazione dell'unità è distinta dall'attivazione: il comando non deve essere interpretato come prova che il servizio sia già enabled, started o healthy. L'amministratore applica la definizione secondo le procedure della piattaforma supportata.

## 13. Health e readiness

Un processo `active` non equivale automaticamente a un nodo pronto.

`hb-hvm-health` è un verificatore read-only che confronta release, digest runtime, Chain ID, configurazione, identità, servizio e telemetria runtime. La readiness richiede inoltre stato peer e progresso della chain coerenti.

La recovery completa dello stato può richiedere più tempo dell'avvio del processo. Le automazioni devono quindi attendere una condizione di completamento verificata, non un ritardo fisso arbitrario.

## 14. Upgrade

Prima di un upgrade, la release target deve essere già installata e verificata.

Schema:

```sh
hb-hvm-lifecycle upgrade \
  --install-root /srv/hashburst/hvm \
  --target-release <VERIFIED_RELEASE_TAG> \
  --identity-root /var/lib/hashburst-hvm/identity
```

Il lifecycle manager aggiorna atomicamente i puntatori di release e preserva identità e stato anti-replay. Non effettua automaticamente restart del servizio.

## 15. Rollback

Il rollback seleziona esclusivamente una release già verificata. In assenza di un target esplicito può usare `last-known-good`, quando disponibile.

```sh
hb-hvm-lifecycle rollback \
  --install-root /srv/hashburst/hvm \
  --identity-root /var/lib/hashburst-hvm/identity
```

Il rollback non autorizza l'uso di artifact non verificati, non modifica l'autorità di rete e non deve sostituire identità o stato anti-replay.

## 16. Sicurezza e custodia delle chiavi

L'installazione di un nodo non richiede l'esportazione della founder private key né delle validator private keys.

Mantenere separati:

- verifica della release;
- configurazione autorizzata;
- identità del nodo;
- chiavi private;
- attivazione del servizio;
- health/readiness.

Non pubblicare seed, mnemonic, private key, keystore password o materiale di signing nei repository, nei log CI, negli artifact o nella documentazione.

## 17. Troubleshooting fail-closed

In caso di errore, identificare il confine che ha fallito prima di ripetere l'operazione.

```text
DIGEST_MISMATCH          => STOP
SOURCE_COMMIT_MISMATCH   => STOP
UNVERIFIED_RELEASE       => STOP
CHAIN_ID_MISMATCH        => STOP
IDENTITY_MISMATCH        => STOP
RUNTIME_NOT_READY        => DO_NOT_DECLARE_READY
```

Non correggere un mismatch sostituendo manualmente checksum, identity binding o configurazione con valori non autorizzati.

## 18. Checklist operativa

Prima di dichiarare completata un'installazione:

- release ufficiale identificata;
- integrità e provenienza verificate;
- staging verificato;
- release promossa nello store immutabile;
- configurazione specifica del nodo validata;
- identità pubblica legata senza esportare chiavi private;
- servizio generato e attivato secondo la piattaforma;
- Chain ID verificato;
- health/readiness completati;
- peer state e progresso chain coerenti;
- procedura di rollback verso release verificata disponibile.

Per i dettagli di verifica/provenienza e custodia sicura delle chiavi fare riferimento rispettivamente alle guide C3 e C4; per i profili pubblici Mainnet/Testnet alla guida C5.
