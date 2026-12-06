# HashBurst — Repository Architecture Guide EN

**Document:** C8 — Repository Architecture Guide
**Language:** English
**Status:** public documentation

## 1. Purpose

This guide defines the boundaries of the principal HashBurst repositories. The appropriate repository is selected by component responsibility, not merely by the historical presence of similar code.

## 2. Authority principle

Current documentation, release artifacts, and canonical code for the relevant line take precedence over historical README files, scripts, or snapshots. A reference retained for compatibility or provenance does not automatically transfer authority to the repository containing it.

## 3. hashburst/blockchain

`hashburst/blockchain` is the public blockchain repository and contains the HVM line, ledger, consensus, blockchain networking, JSON-RPC/EVM, and chain protocol/deployment material.

It is the primary source for current chain and HVM gateway behavior, but it also contains historical documentation: current status must be derived from the latest canonical artifacts rather than stale snapshots.

## 4. hashburst/blockchain-hvm-framework

`hashburst/blockchain-hvm-framework` contains the HVM framework, reference implementations and application/SDK services, DeFi/scalability components, and framework web/backend interfaces.

It does not replace `blockchain` as production-chain authority or Node Installer as the production installation path.

## 5. hashburst/node

`hashburst/node` is the canonical repository for the HashBurst Node runtime. It covers persistent identity, enrollment integration, signed control plane, anti-replay, capabilities, MiningControlProvider/AI1 integration, and boundaries toward TEP, P2P/Federation, and Sovereignty.

Arbitrary shell execution and private-key export are not part of the control contract.

## 6. hashburst/node-installer

`hashburst/node-installer` is the production installation and lifecycle layer. It consumes published/verified releases, configures authorized runtime state, binds public identities, generates services, verifies readiness, and manages upgrade/rollback between verified releases.

It does not invent network authority, validator identity, bootnodes, or private keys.

## 7. hashburst/tep

`hashburst/tep` is the canonical repository for the TEP protocol family and runtime. It covers TEP identity/addressing, TEP ledger, TEP Proof of History, deterministic encoding, discovery, routing, federation, and recovery mechanisms.

The **TEP Ledger is separate from the public HashBurst/HVM blockchain**. Integrations must preserve this separation.

## 8. hashburst/mining-accelerator

`hashburst/mining-accelerator` is the canonical repository for AI1 mining optimization. AI1 observes, predicts, decides, and produces signed proposals; authorization and application belong to the Node control plane and local provider.

TEP, Federation, wallets, and arbitrary miner control remain outside the Accelerator.

## 9. HashBurst-Blockchain-WebApp-Core

`hashburst/HashBurst-Blockchain-WebApp-Core` is a web/client application integrating blockchain access, local wallet handling, IPFS, and user-interface functions. It is a consumer of HashBurst services, not the authority for HVM protocol, TEP, or production installation.

Version/configuration references in the WebApp must be checked against canonical sources before being treated as current state.

## 10. HVM and TEP separation

HVM and TEP have different ledgers and responsibilities. HVM provides the public blockchain and EVM/Web3 surface; TEP provides its transport protocol, identity, addressing, ledger, and resilience mechanisms.

An application may integrate both without merging their trust domains.

## 11. Node and Installer separation

Node defines runtime and control contract. Node Installer distributes and manages the lifecycle of authorized releases. A runtime change belongs in Node; an installation/lifecycle change belongs in Node Installer.

## 12. Node and Mining Accelerator separation

AI1 produces analysis and proposals. Node verifies control context and decides whether an allowed action may proceed. This separates optimization, authorization, and application.

## 13. Framework and production

The HVM framework provides components, SDKs, reference implementations, and application services. Features present in the framework must not automatically be claimed as enabled on the production chain without confirmation from the canonical production repository/profile.

## 14. Web3 applications

Web3 applications consume public endpoints and keep user keys client-side. They must not import founder keys, validator keys, or operational secrets from infrastructure repositories.

Public HVM APIs are documented in C7.

## 15. Independent versioning

Blockchain/HVM, TEP, Node, Node Installer, and Mining Accelerator may use different version lines. Numeric version equality must not be assumed, and a release in one repository does not implicitly update the others.

## 16. Historical and legacy code

Legacy directories, tags, snapshots, preceding scripts, and archived documentation may be retained for provenance, interoperability, or audit. They must remain distinguishable from the current canonical path.

A historical file is not automatically a production procedure.

## 17. Change-routing rule

Before opening a change:

- protocol/chain/EVM → `blockchain`;
- HVM framework/SDK/reference → `blockchain-hvm-framework`;
- Node runtime/control plane → `node`;
- installation/lifecycle → `node-installer`;
- TEP protocol/runtime → `tep`;
- AI1 mining optimization → `mining-accelerator`;
- web/client experience → relevant application repository.

Cross-repository changes must explicitly declare dependencies and compatibility.

## 18. Architecture checklist

Before publishing or integrating a feature verify: authoritative repository, effective version, HVM/TEP boundary, Node/Installer boundary, Node/AI1 boundary, current-vs-legacy status, absence of secrets, explicit compatibility, and documentation maintained in the correct location.
