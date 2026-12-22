# Historical TEP G7 public evidence

Official tag source e9b47d28114d2c4dc7d622c1b9f2efbbd8fbbb52.
Run https://github.com/hashburst/tep/actions/runs/41235551083 (success).

- contract.zip: artifact 13055229030, job 124639124691;
  sha256 e1a63bb1c4ea2f0faca139f7fcd230d1cff1851ff2e1689844bf47a076a7c553.
- qc.zip: artifact 13055950465, job 124640058094;
  sha256 ab9652ed1909f75dcfb505b5f5e51617219e28cb1a7fe54be2bad114b3e80549.
- Certify job 124640825988 emitted the four-host convergence marker and
  checkpoint ID 9111be82f3791c0a4b56f5fb0b27e689cf5c5849dfc2d243970f2cb3cfa2c7db.

The original ZIPs are preserved byte-for-byte; they contain public validator
identities, enrollment certificate signatures and QC votes, not keys or user
data. The envelope is deterministically reconstructed by
lib/v221_tep_g7_evidence.py, then independently verified by the canonical
TEP observer. Original signatures authenticate the controlled G7 checkpoint
(count 9001); the historical workflow generated its checkpoint payload
for the testnet host acceptance. It is not a current production ledger,
a current governance authority, or proof of a connected mainnet.
