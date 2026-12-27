# Installer v2.2.2 · Distribuzione tecnica

La CI produce una candidata senza firma. Solo il commit di `main` verificato sul
firmatario è ammesso alla firma. Il pacchetto contiene il runtime privato a
sette ruoli. HM1 e AI1 restano in attesa. Finalità HVM, federazione TEP,
mining e applicazione automatica in produzione restano esclusi.

## 1. Acquisizione

Usare un checkout pulito del repository ufficiale e la SHA completa approvata
in `COMMIT`. Impostare `RUN` sul run riuscito di «Installer v2.2.2 unsigned
technical distribution» per il push su main e `WORK` su una nuova cartella
privata assoluta, esterna al checkout. Su una postazione con GitHub CLI:

```bash
set -euo pipefail
umask 077
REPO=hashburst/node-installer
test "$(gh run view "$RUN" -R "$REPO" --json headSha,headBranch,conclusion,event --jq '[.headSha,.headBranch,.conclusion,.event] | join(" ")')" = "$COMMIT main success push"
gh run download "$RUN" -R "$REPO" -n "hb-v222-unsigned-$COMMIT" -D "$WORK/ci"
gh release download v2.2.1 -R "$REPO" -p 'HashBurst-v2.2.1-public-bootstrap.tar.gz' -O "$WORK/public.tar.gz"
```

Trasferire solo la cartella ci e public.tar.gz al firmatario. L'archivio
precedente fornisce 28 input pubblici verificati e ricomposti. Entrambi
gli archivi della v2.2.2 richiedono nuove firme.

## 2. Collaudo e firma sul firmatario autorizzato

Su Linux x86_64 con systemd, cgroup v2, Python di sistema 3.10 o successivo,
cryptography e pexpect, usare un checkout separato della SHA approvata.
Come root, impostare `WORK` sulla cartella di lavoro privata (0700), `RETAINED`
sul precedente ambiente isolato e `ISOLATED` sulla relativa ricevuta privata.
Mantenere la chiave Ed25519 solo sul firmatario. I percorsi devono essere assoluti.
Il test crea una unità privata temporanea, verifica riavvio e rollback, la
rimuove in caso di successo e conserva lo stato per la verifica.

```bash
set -euo pipefail
umask 077
git fetch origin main
test "$(git rev-parse origin/main)" = "$COMMIT"
test "$(git rev-parse HEAD)" = "$COMMIT"
bash tools/v222-private-acceptance.sh signer "$COMMIT" "$WORK/ci" "$WORK/public.tar.gz" "$RETAINED" "$ISOLATED"
```

Solo dopo `V222_PRIVATE_ACCEPTANCE=PASS`, impostare `EVIDENCE_DIR` al
percorso stampato e `KEY_FILE` al PEM privato locale già autorizzato.
Conservare la ricevuta e ogni log sul firmatario.

```bash
/usr/bin/python3 -B -m lib.v222_signer sign --commit "$COMMIT" --ci "$WORK/ci" \
  --input "$WORK/public.tar.gz" --evidence "$EVIDENCE_DIR" --key "$KEY_FILE" --out "$WORK/signed"
```

## 3. Verifica indipendente e collaudo sul campo

Copiare solo gli 11 file di `signed/public` sul Mac. In un checkout
indipendente dello stesso commit, con Python 3.10+ e cryptography, impostare
`ASSETS` alla cartella di destinazione. Controllare l'impronta SHA-256 DER
dell'autorità rispetto alla fonte di fiducia indipendente. Eseguire:

```bash
test "$(git rev-parse HEAD)" = "$COMMIT"
python3 -B -m lib.v222_release verify --directory "$ASSETS" --commit "$COMMIT"
```

Richiedere `V222_DUAL_ED25519_VERIFICATION=PASS` prima di pubblicare solo
gli 11 file, vincolando il tag v2.2.2 alla stessa SHA. Nessuno degli script
pubblica automaticamente. Su Linux Lite x86_64 con libhwloc.so.15, ripetere
dal checkout verificato con i file scaricati dalla release e `TARGET` un
percorso assoluto nuovo, controllato da root. Eseguire come root:

```bash
set -euo pipefail
/usr/bin/python3 -B -m lib.v222_release extract --directory "$ASSETS" --commit "$COMMIT" --target "$TARGET"
cd "$TARGET"
bash tools/v222-private-acceptance.sh field "$COMMIT" "$ASSETS"
```

Un errore richiede di conservare la cartella di evidenza e diagnosticare il
primo problema. Non riutilizzare uno staging parziale. Il collaudo privato
non abilita la mainnet o la sostituzione del middleware.
