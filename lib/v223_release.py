"""Reproducible PRODUCTIVE distribution candidate, with separate service authorization."""
import argparse
import json
from pathlib import Path
import re
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from lib import v222_release as previous
from lib.v221_legacy_contract import unique_object
from lib.v221_release_builder import canonical, entries, git, sha
from lib.v221_technical_release import require

ROOT = Path(__file__).resolve().parents[1]
BASE = "d51a003282242e80fb2569cd7895994452c2b53d"
VERSION = "v2.2.3"
PRODUCT = "HashBurst-Node-Installer-" + VERSION
ARCHIVE = PRODUCT + ".tar.gz"
COMPONENTS = "HashBurst-" + VERSION + "-components.tar.gz"
SOURCE_INPUT = "2b3ad893b762d4900cead0360d37c7aca626d121820de76e3a15ec27d382f852"
LOCK = "distribution/v221-artifact-lock.json"
LOCK_SHA = "0d4523bdd39eae16054c5b14dc73663e7fd0a387424528cec5e4a10c8e00740c"
SCOPE = dict(distribution_scope="PRODUCTIVE", automatic_production_apply=False,
             production_activation_authorized=False, fullnode_host_lifecycle_acceptance="HOLD",
             hvm_connected_mainnet="NOT_TESTED", tep_live_federation="NOT_TESTED",
             hm1_ai1_production="NOT_AUTHORIZED", discovery_required="tep_ledger_live")
PATHS = {"lib/v223_release.py", "bin/hb-v223-productive", "tests/test_v223_release.py",
         "docs/operations/INSTALLER-v2.2.3-PRODUCTIVE.md"}
UNSIGNED = (ARCHIVE, COMPONENTS, "manifest.json", "provenance.json", "sbom.spdx.json")
SIGNATURES = (("release-payload.json", "release-payload.sig"),
              ("bootstrap-payload.json", "bootstrap-payload.sig"))
PUBLIC = previous.authority.PUBLIC


def source(root, commit):
    require(bool(re.fullmatch("[a-f0-9]{40}", commit)), "full commit required")
    git(root, "merge-base", "--is-ancestor", BASE, commit)
    changed = set(git(root, "diff", "--no-renames", "--name-only", "-z",
                      BASE, commit).decode().split("\0")) - {""}
    require(changed == PATHS, "unexpected productive candidate source changes")
    return entries(root, commit)


def _components(upstream, lock_bytes):
    """Reuse pinned software only. Never transfer test admissions, state or host IDs."""
    require(sha(lock_bytes) == LOCK_SHA, "component lock mismatch")
    lock = json.loads(lock_bytes, object_pairs_hook=unique_object)
    require(lock["activation_authorized"] is False, "component policy drift")
    require(previous.inputs.sha(upstream) == SOURCE_INPUT, "wrong upstream input")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        inv = previous.inputs.inventory(upstream, path)
        previous.inputs.public_pins(inv)
        for obj in [*lock["assets"], lock["tep_observer"]]:
            require(inv["app/cache/" + obj["asset"]] == obj["sha256"], "component digest mismatch")
        keep = sorted(n for n in inv if n.startswith("app/cache/") or
                      n in ("app/one/hashburst-mainnet", "app/protocol.freeze.json"))
        rows = [(n, "100755" if n == "app/one/hashburst-mainnet" else "100644",
                 (path / n).read_bytes()) for n in keep]
        require(all(sha(b) == inv[n] for n, _, b in rows), "component changed")
        return rows


def _inventory(rows):
    return {n: dict(mode=m,sha256=sha(data)) for n,m,data in rows}


def _candidate(directory, commit, tree, epoch, rows, components):
    out = Path(directory)
    out.mkdir(mode=0o700)
    previous.pack(out / ARCHIVE, rows, PRODUCT + "/")
    previous.pack(out / COMPONENTS, components)
    files = _inventory(rows)
    public = _inventory(components)
    metadata = dict(version=VERSION, source_commit=commit, source_tree=tree, archive=ARCHIVE,
                    archive_sha256=previous.inputs.sha(out / ARCHIVE), components=COMPONENTS,
                    components_sha256=previous.inputs.sha(out / COMPONENTS),
                    component_lock_sha256=LOCK_SHA, **SCOPE)
    manifest = dict(schema="hashburst-v223-manifest-v1", files=files,
                    component_files=public, **metadata)
    provenance = dict(schema="hashburst-v223-provenance-v1", builder="lib/v223_release.py",
                      source_repository="https://github.com/hashburst/node-installer",
                      maintenance_base=BASE, public_input_sha256=SOURCE_INPUT, **metadata)
    sbom = previous.spdx({"installer/"+k:v for k,v in files.items()} |
                         {"components/"+k:v for k,v in public.items()}, commit, epoch)
    sbom["name"] = PRODUCT
    sbom["creationInfo"]["creators"] = ["Tool: hashburst-installer-2.2.3"]
    for name,obj in (("manifest.json",manifest),("provenance.json",provenance),("sbom.spdx.json",sbom)):
        (out/name).write_bytes(canonical(obj))
    digests = {name:previous.inputs.sha(out/name) for name in UNSIGNED}
    (out/"SHA256SUMS").write_bytes(previous.checksums(digests))
    digests["SHA256SUMS"] = previous.inputs.sha(out/"SHA256SUMS")
    release = canonical(dict(schema="hashburst-v223-release-v1",assets=digests,**metadata))
    bundle = canonical(dict(schema="hashburst-v223-components-v1",
                            release_payload_sha256=sha(release), **metadata))
    for (name,_),raw in zip(SIGNATURES,(release,bundle)):
        (out/name).write_bytes(raw)
    return manifest


def build(root, directory, commit, upstream):
    rows = source(root,commit)
    data = {n:b for n,_,b in rows}
    components = _components(upstream,data[LOCK])
    tree = git(root,"rev-parse",commit+"^{tree}").decode().strip()
    epoch = int(git(root,"show","-s","--format=%ct",commit))
    return _candidate(directory,commit,tree,epoch,rows,components)


def _compare(actual, expected, signed):
    names = {p.name for p in expected.iterdir()}
    if signed:
        names.update([PUBLIC] + [sig for _,sig in SIGNATURES])
    require(not actual.is_symlink() and {p.name for p in actual.iterdir()} == names,
            "unexpected candidate inventory")
    for p in expected.iterdir():
        require(previous.inputs.sha(p) == previous.inputs.sha(actual/p.name),
                "rebuild mismatch: " + p.name)
    if signed:
        key = serialization.load_pem_public_key(previous.authority.content(actual,PUBLIC,4096))
        require(isinstance(key,Ed25519PublicKey) and
                previous.authority.fingerprint(key)==previous.authority.PIN,"untrusted signing key")
        for payload,sig in SIGNATURES:
            key.verify(previous.authority.content(actual,sig,64),(expected/payload).read_bytes())


def check(root, directory, commit, upstream, signed):
    with tempfile.TemporaryDirectory() as tmp:
        expected = Path(tmp)/"expected"
        manifest = build(root,expected,commit,upstream)
        _compare(Path(directory),expected,signed)
        return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("profile","build","check-unsigned","verify"))
    parser.add_argument("--commit")
    parser.add_argument("--input",type=Path)
    parser.add_argument("--directory",type=Path)
    opt = parser.parse_args()
    if opt.action != "profile":
        if not (opt.commit and opt.input and opt.directory):
            parser.error("--commit, --input and --directory required")
        if opt.action == "build":
            build(ROOT,opt.directory,opt.commit,opt.input)
        else:
            check(ROOT,opt.directory,opt.commit,opt.input,opt.action=="verify")
    print(json.dumps(dict(**SCOPE,version=VERSION,operation=opt.action,
                          signatures_verified=opt.action=="verify",production_activation=False),
                     sort_keys=True))


if __name__=="__main__":
    main()
