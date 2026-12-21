# HashBurst --- Indice della Documentazione Ufficiale

**Lingua:** Italiano **Stato:** documentazione pubblica **Baseline
documentale:** Phase C --- C2--C8

## 1. Scopo

Questo indice è il punto di ingresso alla documentazione operativa
pubblica e canonica di HashBurst. Le guide elencate di seguito
descrivono deployment e operations, verifica delle release, gestione
sicura di signing e keystore, profili Mainnet/Testnet, Node Installer,
API/Web3 e architettura dei repository.

La documentazione pubblica è separata dalla cronologia interna dei gate,
dalle evidenze forensi, dalla topologia privata dell'infrastruttura e
dalle procedure amministrative riservate.

## 2. Guide ufficiali

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------
  Fase              Documento         Italiano                                                      English
  ----------------- ----------------- ------------------------------------------------------------- -------------------------------------------------------------
  C2                Deployment &      [IT](HASHBURST-DEPLOYMENT-OPERATIONS-GUIDE-IT.md)             [EN](HASHBURST-DEPLOYMENT-OPERATIONS-GUIDE-EN.md)
                    Operations Guide

  C3                Release           [IT](HASHBURST-RELEASE-VERIFICATION-PROVENANCE-GUIDE-IT.md)   [EN](HASHBURST-RELEASE-VERIFICATION-PROVENANCE-GUIDE-EN.md)
                    Verification &
                    Provenance Guide

  C4                Secure Signing &  [IT](HASHBURST-SECURE-SIGNING-KEYSTORE-GUIDE-IT.md)           [EN](HASHBURST-SECURE-SIGNING-KEYSTORE-GUIDE-EN.md)
                    Keystore Guide

  C5                Mainnet & Testnet [IT](HASHBURST-MAINNET-TESTNET-GUIDE-IT.md)                   [EN](HASHBURST-MAINNET-TESTNET-GUIDE-EN.md)
                    Guide

  C6                Node Installer    [IT](HASHBURST-NODE-INSTALLER-PUBLIC-GUIDE-IT.md)             [EN](HASHBURST-NODE-INSTALLER-PUBLIC-GUIDE-EN.md)
                    Public Guide

  C7                API/Web3 Guide    [IT](HASHBURST-API-WEB3-GUIDE-IT.md)                          [EN](HASHBURST-API-WEB3-GUIDE-EN.md)

  C8                Repository        [IT](HASHBURST-REPOSITORY-ARCHITECTURE-GUIDE-IT.md)           [EN](HASHBURST-REPOSITORY-ARCHITECTURE-GUIDE-EN.md)
                    Architecture
                    Guide
  ---------------------------------------------------------------------------------------------------------------------------------------------------------------

## 3. Parametri di rete canonici

  Rete                      Chain ID decimale EVM Chain ID   Asset
  ----------------------- ------------------- -------------- -------
  HashBurst HVM Mainnet             `4735489` `0x484201`     HBT
  HashBurst HVM Testnet             `4735490` `0x484202`     tHBT

Gli endpoint pubblici, i profili wallet e le regole di separazione
Mainnet/Testnet sono definiti nelle guide C5 e C7. Client e wallet
devono verificare il Chain ID prima di firmare o inviare transazioni.

## 4. Baseline Node Installer

Le guide operative C2, C3, C4 e C6 sono allineate alla linea pubblica
HashBurst Node Installer **v2.2.0**. La verifica di una release deve
distinguere integrità, provenienza e autorizzazione; una firma non deve
essere dichiarata valida o presente se non è effettivamente verificata.

## 5. Confini di sicurezza

Le chiavi private, seed, mnemonic, founder key, validator key,
credenziali e materiale di signing non appartengono alla documentazione
pubblica. Le operazioni Web3 mantengono le chiavi dell'utente lato
client e inviano alla superficie pubblica soltanto payload firmati
secondo i metodi autorizzati.

La documentazione pubblica non richiede indirizzi della flotta privata,
percorsi del control runner, evidence directory o dettagli dei gate
infrastrutturali.

## 6. Autorità documentale

Per ogni componente prevalgono la documentazione corrente, gli artifact
di release e il codice canonico della relativa linea. README, snapshot,
script e riferimenti legacy possono essere conservati per storia o
compatibilità ma non devono essere interpretati automaticamente come
stato production corrente.

I confini tra `blockchain`, `blockchain-hvm-framework`, `node`,
`node-installer`, `tep`, `mining-accelerator` e applicazioni web/client
sono definiti nella guida C8.

## 7. Separazione HVM e TEP

La blockchain pubblica HashBurst/HVM e il TEP Ledger sono domini
distinti. Un'applicazione può integrarli entrambi, ma deve preservare la
separazione dei rispettivi ledger, identità, responsabilità e trust
boundary.

## 8. Regola di pubblicazione

Prima della pubblicazione o dell'aggiornamento di una guida devono
essere verificati almeno: parità IT/EN, link interni, parametri di rete,
versione/release applicabile, assenza di segreti e riferimenti
infrastrutturali privati, coerenza dei confini architetturali e
controllo `git diff --check`.

Questo indice non sostituisce le guide specialistiche: le collega e ne
definisce il perimetro pubblico.

## 9. Supplementi operativi candidati

Queste guide integrano la baseline C2–C8. Le funzionalità non ancora pubblicate non sono autorizzate per la produzione.

- Avvio rapido: [IT](HASHBURST-QUICK-START-GUIDE-IT.md) / [EN](HASHBURST-QUICK-START-GUIDE-EN.md)
- Installazione Full Node: [IT](HASHBURST-FULL-NODE-INSTALLATION-GUIDE-IT.md) / [EN](HASHBURST-FULL-NODE-INSTALLATION-GUIDE-EN.md)
- Aggiornamento nodo esistente: [IT](HASHBURST-EXISTING-NODE-UPGRADE-GUIDE-IT.md) / [EN](HASHBURST-EXISTING-NODE-UPGRADE-GUIDE-EN.md)
- Recupero worker e rotazione API-key: [IT](HASHBURST-WORKER-RECOVERY-API-KEY-ROTATION-GUIDE-IT.md) / [EN](HASHBURST-WORKER-RECOVERY-API-KEY-ROTATION-GUIDE-EN.md)
- Configurazione mining e payout: [IT](HASHBURST-MINING-PAYOUT-CONFIGURATION-GUIDE-IT.md) / [EN](HASHBURST-MINING-PAYOUT-CONFIGURATION-GUIDE-EN.md)
- API di integrazione enterprise: [IT](HASHBURST-ENTERPRISE-INTEGRATION-API-GUIDE-IT.md) / [EN](HASHBURST-ENTERPRISE-INTEGRATION-API-GUIDE-EN.md)
