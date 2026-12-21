# HashBurst --- Official Documentation Index

**Language:** English **Status:** public documentation **Documentation
baseline:** Phase C --- C2--C8

## 1. Purpose

This index is the entry point to HashBurst's canonical public
operational documentation. The guides below cover deployment and
operations, release verification, secure signing and keystore handling,
Mainnet/Testnet profiles, Node Installer, API/Web3, and repository
architecture.

Public documentation is separated from internal gate history, forensic
evidence, private infrastructure topology, and restricted administrative
procedures.

## 2. Official guides

  ---------------------------------------------------------------------------------------------------------------------------------------------------------------
  Phase             Document          Italiano                                                      English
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

## 3. Canonical network parameters

  Network                   Decimal Chain ID EVM Chain ID   Asset
  ----------------------- ------------------ -------------- -------
  HashBurst HVM Mainnet            `4735489` `0x484201`     HBT
  HashBurst HVM Testnet            `4735490` `0x484202`     tHBT

Public endpoints, wallet profiles, and Mainnet/Testnet separation rules
are defined in C5 and C7. Clients and wallets must verify the Chain ID
before signing or submitting transactions.

## 4. Node Installer baseline

Operational guides C2, C3, C4, and C6 are aligned with the public
HashBurst Node Installer **v2.2.0** line. Release verification must
distinguish integrity, provenance, and authorization; a signature must
not be claimed as present or valid unless it has actually been verified.

## 5. Security boundaries

Private keys, seeds, mnemonics, founder keys, validator keys,
credentials, and signing material do not belong in public documentation.
Web3 operations keep user keys client-side and submit only signed
payloads to the public surface through authorized methods.

Public documentation does not require private fleet addresses,
control-runner paths, evidence directories, or infrastructure-gate
details.

## 6. Documentation authority

For each component, current documentation, release artifacts, and
canonical code for the relevant line take precedence. README files,
snapshots, scripts, and legacy references may be retained for history or
compatibility but must not automatically be interpreted as current
production state.

Boundaries among `blockchain`, `blockchain-hvm-framework`, `node`,
`node-installer`, `tep`, `mining-accelerator`, and web/client
applications are defined in C8.

## 7. HVM and TEP separation

The public HashBurst/HVM blockchain and the TEP Ledger are distinct
domains. An application may integrate both, but it must preserve the
separation of their ledgers, identities, responsibilities, and trust
boundaries.

## 8. Publication rule

Before a guide is published or updated, verify at least: IT/EN parity,
internal links, network parameters, applicable version/release, absence
of secrets and private infrastructure references, architectural-boundary
consistency, and `git diff --check`.

This index does not replace the specialized guides; it links them and
defines their public documentation perimeter.

## 9. Candidate operational supplements

These guides supplement the C2–C8 baseline. Unpublished capabilities are not authorized for production.

- Quick Start: [IT](HASHBURST-QUICK-START-GUIDE-IT.md) / [EN](HASHBURST-QUICK-START-GUIDE-EN.md)
- Full Node Installation: [IT](HASHBURST-FULL-NODE-INSTALLATION-GUIDE-IT.md) / [EN](HASHBURST-FULL-NODE-INSTALLATION-GUIDE-EN.md)
- Existing Node Upgrade: [IT](HASHBURST-EXISTING-NODE-UPGRADE-GUIDE-IT.md) / [EN](HASHBURST-EXISTING-NODE-UPGRADE-GUIDE-EN.md)
- Worker Recovery & API-key Rotation: [IT](HASHBURST-WORKER-RECOVERY-API-KEY-ROTATION-GUIDE-IT.md) / [EN](HASHBURST-WORKER-RECOVERY-API-KEY-ROTATION-GUIDE-EN.md)
- Mining & Payout Configuration: [IT](HASHBURST-MINING-PAYOUT-CONFIGURATION-GUIDE-IT.md) / [EN](HASHBURST-MINING-PAYOUT-CONFIGURATION-GUIDE-EN.md)
- Enterprise Integration API: [IT](HASHBURST-ENTERPRISE-INTEGRATION-API-GUIDE-IT.md) / [EN](HASHBURST-ENTERPRISE-INTEGRATION-API-GUIDE-EN.md)
