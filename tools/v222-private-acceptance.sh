#!/usr/bin/env bash
# Explicit, isolated systemd test on the signing host or a dedicated Linux test machine.
set -euo pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
unset PYTHONPATH PYTHONHOME
mode=${1:-}
commit=${2:-}
assets=${3:-}
[[ $EUID -eq 0 && $commit =~ ^[0-9a-f]{40}$ && $assets = /* ]] || exit 2
cd -- "$(dirname -- "$0")/.."
case "$mode" in
  signer)
    [[ $# -eq 6 && $4 = /* && $5 = /opt/hb-v221-mainnet.* && $6 = /* ]] || exit 2
    python3 -B -m lib.v222_signer compare --commit "$commit" --ci "$assets" --input "$4"
    source_args=(--retained "$5" --evidence "$6")
    ;;
  field)
    [[ $# -eq 3 ]] || exit 2
    python3 -B -m lib.v222_release verify --directory "$assets" --commit "$commit"
    source_args=(--portable-directory "$assets" --release-directory "$assets")
    ;;
  *) exit 2 ;;
esac
ev=$(mktemp -d /root/hb-v222-acceptance.XXXXXXXXXXXX)
ws=/opt/hb-v221-persistent.${ev##*.}
printf 'EVIDENCE_DIR=%s\n' "$ev"
printf '%s\n' "$ws" > "$ev/workspace"
if [[ $mode == signer ]]; then
  python3 -B - "$6" "$ev/isolated.json" <<'PY'
import sys
from pathlib import Path
from lib.v222_signer import private_read, verify_prior, write_once
raw = private_read(Path(sys.argv[1]))
verify_prior(raw)
write_once(Path(sys.argv[2]), raw)
PY
  source_args=(--retained "$5" --evidence "$ev/isolated.json")
fi
trap 'printf "%s\n" "V222_PRIVATE_ACCEPTANCE=HOLD" >&2' ERR
run=(bash ./install.sh --bootstrap-v222 --persistent --workspace "$ws")
"${run[@]}" --operation stage --commit "$commit" "${source_args[@]}" >"$ev/stage.log" 2>&1
"${run[@]}" --operation acceptance >"$ev/acceptance.log" 2>&1
printf '%s\n' 'V222_PRIVATE_ACCEPTANCE=PASS' 'PRODUCTION_ACTIVATION=NO'
