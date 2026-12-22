# HashBurst — Installazione Full Node

**Stato:** Supplemento operativo candidato; funzionalità non pubblicate indicate esplicitamente.

## 1. Requisiti e confine della release

Verificare piattaforma supportata, dipendenze, storage, sincronizzazione oraria, rete e ruolo autorizzato. Per HVM v2.2.0 seguire la [guida pubblica dell'Installer](HASHBURST-NODE-INSTALLER-PUBLIC-GUIDE-IT.md). Non eseguire il percorso live storico di install.sh come se fosse il nuovo bootstrap Full Node.

## 2. Composizione candidata

La candidata v2.2.1 preserva HVM, HB-Files e aggregator e usa un artifact lock per Node, TEP, AI1 e WebApp. In un ambiente supportato e isolato, i sorgenti revisionati espongono `./install.sh --stage-v221 --cache "$CACHE" --fetch` e `./install.sh --prepare-v221 --cache "$CACHE" --target "$NEW_TARGET"` (target nuovo, directory padre esistente). Preparano file inattivi, non un'installazione produttiva. L'interfaccia ufficiale `--bootstrap-v221` e il pacchetto finale firmato dovranno essere verificati rispetto alla release pubblicata prima di qualsiasi deployment reale; non assemblare manualmente pacchetti scollegati.

## 3. Acceptance e ripristino

Soltanto release firmata, backup/ripristino verificato, identità e configurazione servizi autorizzate permettono il bootstrap previsto. Controllare versioni/digest installati, disponibilità servizi, API, ledger/rete, storage, identità e stato persistente. Preservare l'ultima release valida e le evidenze di recupero. Mining e destinazioni economiche richiedono autorizzazione separata; l'applicazione automatica in produzione resta disabilitata.
