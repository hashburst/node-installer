# Productive distribution candidate v2.2.3

The builder sets `distribution_scope=PRODUCTIVE`, `productive=true`, `production_activation=true` and `production_activation_authorized=true` in the manifest, provenance and both detached-signature payloads. These are configuration settings. Only an explicit operator start can create an activation receipt. Version 2.2.2 remains independently verifiable with its historical private-host policy. Do not edit the existing tag, change its manifests, replay its signatures or invoke a private bootstrap as a production installer.

Use the new explicit entry point. The legacy shell installer is preserved. The build and verification operations never start a system unit, write host identities or enable mining. The activate command described below is the production entry point.

Run from a clean full-history checkout of the reviewed candidate with Python 3.10+ and cryptography. Verify the commit through the release review. INPUT is the exact official HashBurst-v2.2.2-public-bootstrap.tar.gz. OBSERVER_ZIP is the verified observer CI artifact specified below. OUT must be new and outside the checkout.

### Local stakeholder migration / Migrazione locale

Build the WebApp separately in a clean checkout of
[WebApp Core](https://github.com/hashburst/HashBurst-Blockchain-WebApp-Core/commit/a3defef431bac318daba368293739b6b3881f6c5)
with Node.js 24 and the committed npm lock. Keep PERSONAL_DIST set in the
installer shell. The runtime lock covers each file, size and digest. The
existing signed WebApp v2.0.0 remains intact.

Preparare il componente WebApp in una copia pulita del commit indicato,
con Node.js 24 e il file di blocco npm del repository. Eseguire i comandi
dalla directory dell'Installer impostando WEBAPP sulla copia separata.

~~~bash
test "$(git -C "$WEBAPP" rev-parse HEAD)" = a3defef431bac318daba368293739b6b3881f6c5 &&
  (cd "$WEBAPP" && npm ci --ignore-scripts --no-audit --no-fund && npm run build) &&
  export PERSONAL_DIST="$(cd "$WEBAPP/dist" && pwd -P)"
~~~

For an offline preview use the following command, also supported with
the absolute path to app/personal-web3 from a verified staged generation.
Open the displayed loopback URL and stop with Ctrl+C. Keep the same
trusted browser profile and origin. Use a separate profile per holder.

Per l'anteprima locale usare il comando seguente. Si può anche indicare
il percorso assoluto di app/personal-web3 nella copia verificata. Aprire
l'indirizzo locale stampato dal comando. Usare un profilo del browser
separato per ciascun titolare e mantenere la stessa origine. Uscire con Ctrl+C.

~~~bash
python3 -I -B bin/hb-v223-productive personal-preview --personal-dist "$PERSONAL_DIST"
~~~

The technician confirms the holder through the existing direct contact.
Send one encrypted .hbtransfer per holder and its code through a separate
channel. The holder creates or restores the personal keystore, backs it up
locally, reviews public wallet references and saves a private migration
request. Never load a registry, legacy secrets or wallet private keys.
Only approved issuer responses can complete the local proof preview.
Live issuance, revocation and payout changes are outside this command.

Il tecnico identifica il titolare tramite il contatto diretto esistente.
Consegnare un solo .hbtransfer cifrato per persona e il codice su un
canale separato. Il titolare crea o recupera il keystore, ne salva la
copia locale, controlla i riferimenti pubblici dei wallet e conserva
la richiesta privata. Non importare registri, vecchie credenziali o
chiavi private dei wallet. Le prove richiedono risposte degli emittenti
autorizzati. Emissione e revoca delle credenziali operative e modifiche
ai pagamenti restano fuori dall'anteprima.

### Reproducible build / Build riproducibile

```bash
python3 -I -B bin/hb-v223-productive profile
python3 -I -B bin/hb-v223-productive build --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --personal-dist "$PERSONAL_DIST" --directory "$OUT"
python3 -I -B bin/hb-v223-productive check-unsigned --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --personal-dist "$PERSONAL_DIST" --directory "$OUT"
```

The components archive contains pinned software cache files, the HVM executable, frozen protocol and a separate local Web3 migration preview. The upstream input is verified before filtering. Host identities, enrollment data, checkpoint state, the historical G7 evidence and database files are excluded from the deployable component set. Tests inside the source archive remain fixtures. The build replaces the historical checkpoint-only observer after validating the upstream input. It checks every retained component against a second lock.

An unsigned reproducible candidate cannot pass `verify`. Two new detached Ed25519 signatures by the approved release authority and its trusted public key are required. The verifier regenerates all candidate bytes from the commit and input, checks the exact file set, public-key fingerprint and both signatures. This builder has no access to the release private key.

```bash
python3 -I -B bin/hb-v223-productive verify --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" --personal-dist "$PERSONAL_DIST" --directory "$SIGNED"
```

Activation remains a separate operation. Before productive rollout, validate an approved live TEP directory and peer admission, HVM connectivity and a reviewed minimum finalized height, service coexistence, rollback and an encrypted, read-back verified export of the retained stakeholder records and their wallet references. The observer CI artifact supplies code. An independently approved network, checkpoint, bindings and peer presence proofs must come from the live deployment. The current component lock carries no host activation permission. No credentials, payment settings or developer-host evidence belong in the distribution.

## Host staging after signature and independent review

Use a previously trusted copy of the verifier. On the release host run the full rebuild verification described above first. Obtain the approved source commit and SHA-256 of the verified release payload through a separate trusted channel. Do not accept a digest supplied by the same download as the sole approval. The target needs the eleven public assets and a dedicated empty staging parent with mode 0700 owned by the operator.

```bash
python3 -I -B bin/hb-v223-productive stage --commit "$COMMIT" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256" \
  --directory "$SIGNED" --stage-parent "$PRIVATE_STAGE"
```

Staging checks both detached signatures against the pinned authority, the payload linkage, scope, commit, lock, checksums and inventory. The target uses the exact verified software archive held in memory. Every component is installed as private non-executable data in a new commit-specific child. The procedure checks every file after writing and writes `staged.json` last. Discard any interrupted staging directory without a completion record after reviewing that exact path. An existing child is never overwritten. Use activate separately for a provisioned host. Existing runtimes, identities, Docker volumes, ledger state and system services are outside this operation.

## Independent host checks before staging

The two optional Linux checks use transient systemd services with a dynamic user, private network, private temporary directory and a time limit. Run from a reviewed, administrator-owned checkout on a host with systemd. Supply absolute paths free of symbolic links. These actions require local administrative access to create the transient services. A passing result says nothing about ledger enrollment, federation membership or permission to activate a service.

```bash
/usr/bin/python3 -I -B bin/hb-v223-productive probe-tep --input "$TEP_CHECKOUT"
/usr/bin/python3 -I -B bin/hb-v223-productive probe-native --input "$LIBHWLOC_FILE" --directory "$HM1_PUBLIC_CACHE"
```

The first check builds a hash-pinned test archive from a separate hashburst/tep checkout at `e6dfbc5be1360d61cb42ad800989928b1afe315e`. Fifteen synthetic tests exercise enrollment changes, proof of presence, revocation and relay failures using loopback and local sockets. No live peer list is read or published. The second check verifies the signed HM1 Linux release cache and the specific libhwloc15 2.7.0-2ubuntu1 library for Ubuntu Jammy amd64. It checks private library resolution before executing only `--version`. It never starts mining. The temporary input directories live under /run and /opt respectively. Existing services and the distribution lock remain unchanged.

## TEP and provider bootstrap

The runtime lock pins [TEP source](https://github.com/hashburst/tep/commit/9c137399bca64e5a6327a67d4a52780c915e1e20),
GitHub artifact 18229758266 (the original ZIP), its inner bundle, and the complete
resulting software inventory. The original signed observer release and this CI
candidate have distinct digests despite sharing a filename. Preserve the ZIP
with the build inputs. Never replace a release asset in place.

The two v2.2.3 signature payloads bind the runtime lock. It is included in both
archives. The Linux operator supplies the provider cache separately to avoid
republishing third-party binaries. Get the exact archives in the lock from their
upstream release URLs, subject to their own terms, or use the existing offline
cache. Keep the two Ubuntu ABIs distinct. The base selection contains
RainbowMiner, cpuminer-opt, XMRig and Nanominer. With `--extra` it also includes
lolMiner, SRBMiner-Multi, GMiner, Rigel and BzMiner. Selection does not establish
device compatibility.

```bash
python3 -I -B bin/hb-v223-productive check-providers --platform jammy-x64 --provider-cache "$CACHE" --extra
python3 -I -B bin/hb-v223-productive bootstrap --commit "$COMMIT" --directory "$SIGNED" \
  --approved-payload-sha256 "$REVIEWED_PAYLOAD_SHA256" --stage-parent "$NEW_PRIVATE_PARENT" \
  --platform jammy-x64 --provider-cache "$CACHE" --extra
```

Use a dedicated empty directory owned by the operator with mode 0700. Bootstrap
validates both signatures, copies the selected archives inside the private
generation, checks the copies and writes the receipt last. An error removes
only the newly created generation. The operation never follows an existing
selection, extracts miner executables, starts a service or writes credentials.
Worker binding, retained data verification and site-specific
health checks are separate from this offline bootstrap.

## Guida operativa

Verificare il profilo Linux e conservare lo ZIP originale dell'osservatore
insieme al bootstrap pubblico v2.2.2. Il comando `check-providers` controlla
la cache senza avviare programmi. Il comando `bootstrap` richiede la
distribuzione firmata e l'impronta del payload approvata separatamente.
Scegliere `noble-x64` su Ubuntu 24.04 e `jammy-x64` su 22.04. Per Linux Lite
verificare la base Ubuntu. Il profilo PRODUCTIVE identifica la distribuzione.
La ricevuta di preparazione lascia disattivati i servizi e il mining.


## Release signing on the authority host

Use a clean detached main checkout with the exact source SHA reviewed by
the release operator. Use an independent digest of release-payload.json.
Keep the unsigned candidate, inputs and new output outside the checkout.
The signer requires the established Ed25519 authority and an output path
under a private root directory. It compares all eight unsigned inputs with
a fresh build and checks both signatures and the eleven-asset inventory.

~~~bash
/usr/bin/python3 -I -B -c 'import sys; sys.path.insert(0,"."); from lib.v223_signer import main; main()' \
  --commit "$COMMIT" --input "$INPUT" --observer-zip "$OBSERVER_ZIP" \
  --personal-dist "$PERSONAL_DIST" --candidate "$OUT" --out "$SIGNED" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256"
~~~

Verify the public directory independently on a different machine. Do not
publish an earlier candidate, a test key, private input, or a claim that the
full-node profile passed without a matching on-host receipt.

## Explicit production activation on a new host

Run the following command only on the intended Linux systemd host. The
operator uses a trusted checkout of this exact release. Activation performs
its own signature checks and private staging. It leaves existing generations
and services alone. Two new dedicated units run the native HVM observer
and the loopback Web3 app. The command never assigns validator keys,
starts miners, changes a wallet or applies a controller proposal.

Provision a dedicated unprivileged hashburst-v223 user with the admitted
observer ledger in /var/lib/hashburst-hvm-mainnet-ingress (0700) and a
distinct /etc/hashburst-hvm-mainnet-ingress/p2p.key (0600), both owned by
that user. The signed HVM binary enforces the observer state and key
namespaces. A symlink or a key inside the ledger directory is invalid.
The key directory must be traversable by the service user, owned by root
or that user, and protected against writes by others. If an ingress is
already installed, preserve it and its state. Do not change its ownership
or stop a service to satisfy the checks. The root-owned,
non-writable-by-others /etc/hashburst-v223/hvm.json must be readable by the
service user and bind that identity, observer role, the exact frozen protocol,
real approved bootnodes, local RPC 18019 and P2P port 31317. Use the existing
HVM configuration process. No validator or example identity is provisioned.

Supply a root-owned /etc/hashburst-v223/site.json reviewed by the operator.
It contains schema "hb-production-site-v1", profile "full-node",
release_sha256 (the exact release-payload.json digest), config_sha256
(the exact hvm.json digest), min_finalized_height (an integer from a
trusted recent reference), tep_network and tep_address (each 64 lowercase
hexadecimal characters). The last two values identify the approved TEP
network and local address. Approve the site file digest separately.
For an HVM-only installation use profile "observer" and omit both TEP
fields. That profile cannot certify a full-node installation.

The full-node profile needs an independently admitted local TEP reader
on 48009, HB Files with private IPFS on 8091 and its aggregator on 8094.
The installer checks these independently managed services before and after
startup. The reader validates ledger proofs upstream. Its client checks
network, checkpoint, freshness, local and remote membership. Static lists
and the known test profiles cannot substitute for the live service. The
older signed Node control CLI and AI1 remain read-only. Their signed
policies require separate releases before automatic production changes.

~~~bash
sudo /usr/bin/python3 -I -B bin/hb-v223-productive activate \
  --directory "$SIGNED" --commit "$COMMIT" \
  --approved-payload-sha256 "$APPROVED_PAYLOAD_SHA256" --site-sha256 "$SITE_SHA256"
~~~

Read /opt/hashburst-v223-$COMMIT/activated.json only after a successful exit.
It records the observed height, profile, source and two started services.
It is a record of that start. Current health requires a fresh observation.
Handled startup errors stop and remove only the newly installed units.
After a machine crash or an incomplete rollback inspect the two dedicated
units and the exact generation before retrying. Do not delete the ledger.

## Firma e attivazione in produzione

Il profilo firmato abilita produzione e attivazione. La firma usa i due
payload del commit approvato su main e la chiave Ed25519 già custodita
sul server di firma. Verificare gli undici file su una macchina indipendente.
Il comando activate è esplicito e richiede il file site.json della macchina
di destinazione e la sua impronta approvata. Non utilizzare dati di laboratorio.

Il binario HVM richiede il ledger dell'osservatore in
`/var/lib/hashburst-hvm-mainnet-ingress` (0700) e la sua chiave locale in
`/etc/hashburst-hvm-mainnet-ingress/p2p.key` (0600). Entrambi devono
appartenere all'utente dedicato `hashburst-v223`. La directory della chiave
deve essere accessibile a tale utente e protetta da scritture di terzi.
I campi `data_dir` e `p2p_key_file` in `/etc/hashburst-v223/hvm.json`
devono riportare questi percorsi esatti. Il servizio deve poter leggere
la configurazione. Il file di approvazione rimane `/etc/hashburst-v223/site.json`.
Conservare eventuali ingress preesistenti con i loro dati e permessi.
Non impiegare collegamenti simbolici o chiavi di validator.

Il comando installa due nuove unità per l'osservatore HVM e la WebApp
locale. Per full-node devono già essere operativi il lettore TEP autorizzato,
HB Files, IPFS privato e l'aggregatore. Il profilo observer avvia solo HVM
e Web3. La ricevuta activated.json documenta l'avvio effettivo del profilo
indicato. Se un controllo fallisce durante l'avvio, il comando tenta il
ripristino delle sole unità appena create. Eventuali interruzioni della
macchina richiedono un controllo locale. Le identità, i pagamenti, la
rotazione e l'abilitazione del mining restano operazioni indipendenti.
