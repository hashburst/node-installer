# R4 — scoped v2.2.0 source preservation and inactive composition

The pinned v2.2.0 tag peels to `6a53ee0cfe6a5b24ed26312739bc936d6463b6b4`,
tree `3f1cec955fbf1d9becf5ba4fb1a6403708bca403`. The gate compares
all previously tracked files outside historical archive and documentation
trees, except the reviewed additive installer dispatch and CI extensions.
Protected runtime trees are compared exactly, including Git modes, and the
legacy installer body must remain byte-identical. Archive/history and
documentation are outside this scoped marker and require their own review.

The R4 test uses the real signed Node v0.2.1 and locked TEP, AI1 and WebApp
archives. In a disposable workspace it creates two inactive generations
using the official bootstrap, verifies exact prepared bytes and modes,
refuses a tampered-archive upgrade and an unauthorized rollback receipt,
then verifies successful selection rollback and unchanged generation contents.
This is inactive composition, not a simultaneous live Full Node runtime
or productive mining acceptance.

The candidate record is **non-operative evidence** from the upstream Node
v0.2.2 unsigned candidate CI, not a change to the trusted artifact lock
or a substitute for official release bytes. No production authorization
is granted. Final reconciliation remains HOLD until independently signed
release, status verification and new binding acceptance. R3 production
account/payout ownership and the integrated acceptance marker remain open.
