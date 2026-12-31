# HashBurst Engineering Nomenclature

This document provides a canonical reference for abbreviations and engineering
terms used in HashBurst technical documentation.

Only terminology whose meaning is established by the corresponding technical
implementation or documentation should be added here.

| Term | Meaning | Scope |
|---|---|---|
| HVM | HashBurst Virtual Machine | Blockchain execution and network environment |
| HBT | HashBurst Token / native HashBurst asset terminology | Blockchain and framework |
| HB | HashBurst | Project and ecosystem |
| TEP | Transport Encrypted Protocol | [Encrypted peer communications](#transport-encrypted-protocol) |
| HB-TEP | HashBurst + Transport Encrypted Protocol | [TEP applied to the HashBurst ecosystem](#tep-in-hashburst) |
| P2P | Peer-to-peer | Network transport |
| RPC | Remote Procedure Call | Node/API interfaces |
| JSON-RPC | JSON Remote Procedure Call | EVM-compatible API |
| EVM | Ethereum Virtual Machine compatibility layer | Web3/API compatibility |
| API | Application Programming Interface | Software interfaces |
| CI | Continuous Integration | Repository verification |
| SHA-256 | Secure Hash Algorithm 256-bit | Artifact integrity |
| SBOM | Software Bill of Materials | Software supply-chain evidence |

## Usage

Engineering documents may link to this file instead of repeatedly expanding
established terminology.

Public-facing websites should prefer descriptive technical language and should
not expose internal development-stage abbreviations where they are unnecessary.

Terms whose historical expansion is uncertain must not be retroactively
invented. Such terms should be documented only after their authoritative
meaning has been established.

## TEP in HashBurst

**HB** stands for **HashBurst**. **HB-TEP** means TEP applied to the
HashBurst ecosystem (*TEP applicato all'ecosistema HashBurst*).
The protocol uses hash-based addressing and a distributed ledger. A TEP
address can identify a peer independently of an IP address or DNS name.
An implementation can still use IP links to carry packets.

The TEP ledger records membership separately from the HVM blockchain.
A live reader checks admitted identities against the ledger and uses fresh
presence proofs to identify reachable members. A static peer list describes
configured contacts. A heartbeat alone cannot establish ledger admission.
See the [full-node requirements](operations/INSTALLER-v2.2.3-PRODUCTIVE.md#explicit-production-activation-on-a-new-host).

## Patent references

The following records list **Gabriele Edmondo Pegoraro** as inventor.
The US grant for the protocol is [US11799659B2](https://patents.google.com/patent/US11799659B2/en?inventor=Gabriele+Edmondo+Pegoraro&oq=Gabriele+Edmondo+Pegoraro).
For processing clusters, see the Italian publication
[IT202200015489A1](https://patents.google.com/patent/IT202200015489A1/en?inventor=Gabriele+Edmondo+PEGORARO)
and grants [EP4311159B1](https://patents.google.com/patent/EP4311159B1/en?inventor=Gabriele+Edmondo+PEGORARO)
and [US12579010B2](https://patents.google.com/patent/US12579010B2/en?inventor=Gabriele+Edmondo+PEGORARO).

### Transport Encrypted Protocol

The Italian filing of 28 May 2018 names Gabriele Edmondo Pegoraro,
Christian Fabio Persurich and Gianluca Tirozzi as original applicants.
The US record names Gabriele Edmondo Pegoraro as inventor. The publications
describe encrypted communication using hash encapsulation and a blockchain
to resolve identities.

| Jurisdiction | Application | Public record |
|---|---|---|
| Italy | IT102018000005763 (IT201800005763A) | [IT201800005763A1](https://patents.google.com/patent/IT201800005763A1/en) |
| International | PCT/IB2019/054343 | [WO2019229612A1](https://patents.google.com/patent/WO2019229612A1/en) |
| Europe | EP19727914.4A | [EP3804376A1](https://patents.google.com/patent/EP3804376A1/en) |
| United States | US17/059,348 | [US20210243031A1](https://patents.google.com/patent/US20210243031A1/en) and [US11799659B2](https://patents.google.com/patent/US11799659B2/en), granted 24 October 2023 |

### Related bitCorp filings

The following families describe separate inventions. The application and
publication numbers identify the public records. They do not determine
which claims apply to a particular HashBurst build.

**Secure transmission using a graph database.** The records name Gabriele
Edmondo Pegoraro as inventor and BITCORP S.R.L. as applicant. The Italian
filing dates to 17 June 2020 and the PCT filing to 15 June 2021.

| Jurisdiction | Application | Public record |
|---|---|---|
| Italy | IT102020000014518 | [IT202000014518A1](https://patents.google.com/patent/IT202000014518A1/en) |
| International | PCT/IB2021/055255 | [WO2021255633A1](https://patents.google.com/patent/WO2021255633A1/en) |
| Europe | EP21743569.2A | [EP4169234A1](https://patents.google.com/patent/EP4169234A1/en) and [EP4169234B1](https://patents.google.com/patent/EP4169234B1/en) |
| United States | US18/001,937 | [US20230231836A1](https://patents.google.com/patent/US20230231836A1/en) and [US12335247B2](https://patents.google.com/patent/US12335247B2/en), granted 17 June 2025 |

**Secure data transmission over a telecommunications network.** BITCORP S.R.L.
filed a separate Italian application on 17 June 2020, also naming Gabriele
Edmondo Pegoraro as inventor. Italy published it on 17 December 2021.

| Jurisdiction | Application | Public record |
|---|---|---|
| Italy | IT102020000014509 | [IT202000014509A1](https://patents.google.com/patent/IT202000014509A1/en) |
| International | PCT/IB2021/055250 | [WO2021255630A1](https://patents.google.com/patent/WO2021255630A1/en) |
| Europe | EP21743568.4A | [EP4169233A1](https://patents.google.com/patent/EP4169233A1/en), [EP4169233B1](https://patents.google.com/patent/EP4169233B1/en) and [EP4169233C0](https://patents.google.com/patent/EP4169233C0/en) |
| United States | US18/001,939 | [US20230239155A1](https://patents.google.com/patent/US20230239155A1/en) and [US12609828B2](https://patentsgazette.uspto.gov/week16/OG/html/1545-3/US12609828-20260421.html), granted 21 April 2026 |

**Processing clusters.** The records name Gabriele Edmondo Pegoraro as
inventor and BITCORP S.R.L. as applicant. This family concerns allocation
of processing resources across a cluster.

| Jurisdiction | Application | Public record |
|---|---|---|
| Italy | IT102022000015489 | [IT202200015489A1](https://patents.google.com/patent/IT202200015489A1/en) |
| Europe | EP23187038.7A | [EP4311159A1](https://patents.google.com/patent/EP4311159A1/en) and [EP4311159B1](https://patents.google.com/patent/EP4311159B1/en), granted 30 September 2026 |
| United States | US18/356,381, filed 21 July 2023 | [US20240028421A1](https://patents.google.com/patent/US20240028421A1/en) and [US12579010B2](https://patentsgazette.uspto.gov/week11/OG/html/1544-3/US12579010-20260317.html), granted 17 March 2026 |
