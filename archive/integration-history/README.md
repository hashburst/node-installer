# Installer branch history

This directory records the merge of the pre-v2.2.3 branches into the history of the Installer. The deployed release and its tag have their own signed provenance. This directory is for maintainers only.

## Earlier squash merges

GitHub retained the changes from these branches in squash commits on the default branch. Each original head has the same Git tree as its corresponding squash commit. The history merge keeps the current versions of those paths, including all subsequent changes.

| Pull request | Branch | Original head | Integrated commit |
|---|---|---|---|
| [#3](https://github.com/hashburst/node-installer/pull/3) | `agent/replication-v2.1.4` | `7d4a7583c8e3` | `8497c6ccf283` |
| [#4](https://github.com/hashburst/node-installer/pull/4) | `agent/tep-app-rpc-step6` | `0a46ec333d0f` | `e83cf7eb44e2` |
| [#5](https://github.com/hashburst/node-installer/pull/5) | `agent/v215-hardening` | `7334c243a408` | `307598687c38` |
| [#6](https://github.com/hashburst/node-installer/pull/6) | `agent/v215-sandbox-gate` | `0adcb105586f` | `293b73a68e3b` |
| [#7](https://github.com/hashburst/node-installer/pull/7) | `agent/v215-blockchain-bootstrap` | `0b67e8ac54c4` | `8ffa2ccafcd9` |
| [#8](https://github.com/hashburst/node-installer/pull/8) | `agent/v215-blockchain-network-autojoin` | `acd87371bf63` | `f36b94e5f668` |
| [#12](https://github.com/hashburst/node-installer/pull/12) | `feature/tep-ha-v1` | `5fc3083e237a` | `9f01ae8dd4ea` |

See [provenance.json](provenance.json) for the full commit and tree IDs. To check a pair locally, run `git diff --exit-code <head> <squash_commit> --` with the two recorded IDs.

## PCB high availability experiment

[PR #21](https://github.com/hashburst/node-installer/pull/21) merged into `work/v220-hashburst-only`. Its five additions are preserved under [pcb-ha](pcb-ha/) as non-executable text. The emulator header omits a lab host address. The original source and file modes remain available in [the historical tree](https://github.com/hashburst/node-installer/tree/d3e58abd5de402686c8c692e1a0af29e6db389b3).

The diagnostic programs and service templates were designed for an isolated test environment. Keep them out of the installation paths. The legacy installer copies the service files in its top-level systemd directory. Installing these old units could start privileged software or expose a diagnostic listener. Do not deploy them on a node.
