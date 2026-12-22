# R4 HVM observer: public R6 checkpoint staging

The official HVM mainnet runtime is pinned at v1.0.1-mainnet
(source 95c1317d5095221b1f0609dac54484c129f513e3). On the control
host the historical R6 run 42514933956 produced an offline bootstrap ledger.
The subsequent R7B diagnostic run 42602837155, job 129111265782,
recorded the ledger hashes before later runtime failure. These hashes are
reused to identify the accepted input, not to certify that diagnostic run.

The stage command uses only the historical public ledger files, two exact
SHA256 pins, the source-pinned protocol.freeze.json and a whitelist of public
checkpoint metadata. It refuses existing stage destinations and symbolic paths.
It does not read or transfer any validator key, runtime identity or vote journal.
The new stage is separate from all installed runtime and systemd state.

On the authorized control host, with a SHA-locked source checkout, run:

```sh
umask 077
WORK="$(mktemp -d /root/HB-R4-HVM-XXXXXX)"
python3 -m lib.v221_hvm_observer_stage \
  --protocol /absolute/verified/source/hvm-network/deploy/mainnet/protocol.freeze.json \
  --destination "$WORK/public-stage"
```

A successful stage means only byte integrity and the public bootstrap boundary.
It is not a verified native replay. The following incremental lifecycle needs
an observer-specific local P2P identity (never copy a validator's key),
canonical configuration, dedicated mount/network namespace, official signed
binary verification, native provision/check, and application health over the
real process. The live connected mainnet test needs separately authorized
network access. No legacy HVM consumer files are modified by this stage.
