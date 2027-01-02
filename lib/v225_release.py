"""Productive release with an explicit, verified operator start."""
import argparse
import io
import os
import shutil
import stat
import tarfile
import json
from pathlib import Path
import re
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from lib import v222_release as previous
from lib import v225_runtime as runtime
from lib.v221_legacy_contract import unique_object
from lib.v221_release_builder import canonical, entries, git, sha
from lib.v221_technical_release import require

ROOT = Path(__file__).resolve().parents[1]
BASE = "5dafc1ebdfdb6f0d0672d5372fd42618943cdb89"
VERSION = "v2.2.5"
PRODUCT = "HashBurst-Node-Installer-" + VERSION
ARCHIVE = PRODUCT + ".tar.gz"
COMPONENTS = "HashBurst-" + VERSION + "-components.tar.gz"
SOURCE_INPUT = "2b3ad893b762d4900cead0360d37c7aca626d121820de76e3a15ec27d382f852"
LOCK = "distribution/v221-artifact-lock.json"
LOCK_SHA = "0d4523bdd39eae16054c5b14dc73663e7fd0a387424528cec5e4a10c8e00740c"
SCOPE = dict(distribution_scope="PRODUCTIVE", productive=True, production_activation=True,
             production_activation_authorized=True, activation_trigger="explicit_operator_command",
             automatic_production_apply=False, fullnode_host_lifecycle_acceptance="PER_HOST_REQUIRED",
             hvm_connected_mainnet="NOT_TESTED", tep_live_federation="NOT_TESTED",
             hm1_ai1_production="NOT_AUTHORIZED", discovery_required="tep_ledger_live")
TEP = "35f51736371130def1e58e0c5975d1e36acdf8eb"
TEP_LOCK = "distribution/v224-tep.json"
TEP_SHA = "9d42a1fce3b52607475271edcf76e0b9d226093b9ffcb4c4fc8ba6313bbc9e67"
SCOPE.update(tep_commit=TEP, tep_lock_sha256=TEP_SHA, tep_source="native-g4",
             tep_host_acceptance="REQUIRED", mining_autostart=False,
             web3_commit="4dd72578b03cd68c8d21ebeaa5d9072a2bccedd4", mining_settings="LOCAL_ENCRYPTED_DRAFT")
PATHS = {runtime.LOCK, "lib/v225_release.py", "lib/v225_activation.py", "lib/v225_signer.py",
         "lib/v225_runtime.py", "tests/test_v225.py", "docs/operations/INSTALLER-v2.2.5.md"}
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


def native_rows(lock, folder):
    require(sha(lock) == TEP_SHA, "TEP lock mismatch")
    pins = json.loads(lock, object_pairs_hook=unique_object)
    base = Path(folder).absolute()
    for path, digest in sorted(pins.items()):
        source_path = base / path
        require(source_path.resolve() == source_path and source_path.is_file()
                and source_path.stat().st_size <= 1024**2, "TEP source path")
        data = source_path.read_bytes()
        require(sha(data) == digest, "TEP source digest " + path)
        yield path.removeprefix("src/"), "100644", data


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
                    component_lock_sha256=LOCK_SHA, runtime_lock_sha256=runtime.LOCK_SHA, **SCOPE)
    manifest = dict(schema="hashburst-v225-manifest-v1", files=files,
                    component_files=public, **metadata)
    provenance = dict(schema="hashburst-v225-provenance-v1", builder="lib/v225_release.py",
                      source_repository="https://github.com/hashburst/node-installer",
                      maintenance_base=BASE, public_input_sha256=SOURCE_INPUT, **metadata)
    sbom = previous.spdx({"installer/"+k:v for k,v in files.items()} |
                         {"components/"+k:v for k,v in public.items()}, commit, epoch)
    sbom["name"] = PRODUCT
    sbom["creationInfo"]["creators"] = ["Tool: hashburst-installer-2.2.4"]
    for name,obj in (("manifest.json",manifest),("provenance.json",provenance),("sbom.spdx.json",sbom)):
        (out/name).write_bytes(canonical(obj))
    digests = {name:previous.inputs.sha(out/name) for name in UNSIGNED}
    (out/"SHA256SUMS").write_bytes(previous.checksums(digests))
    digests["SHA256SUMS"] = previous.inputs.sha(out/"SHA256SUMS")
    release = canonical(dict(schema="hashburst-v225-release-v1",assets=digests,**metadata))
    bundle = canonical(dict(schema="hashburst-v225-components-v1",
                            release_payload_sha256=sha(release), **metadata))
    for (name,_),raw in zip(SIGNATURES,(release,bundle)):
        (out/name).write_bytes(raw)
    return manifest


def build(root, directory, commit, upstream, observer, personal_dist, tep):
    rows = source(root,commit)
    data = {n:b for n,_,b in rows}
    rows = sorted(rows + list(native_rows(data[TEP_LOCK], tep)))
    require(len(rows) == len({row[0] for row in rows}), "native file collision")
    components = runtime.overlay(_components(upstream, data[LOCK]), data[runtime.LOCK], observer, personal_dist)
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


def check(root, directory, commit, upstream, signed, observer, personal_dist, tep):
    with tempfile.TemporaryDirectory() as tmp:
        expected = Path(tmp)/"expected"
        manifest = build(root,expected,commit,upstream,observer,personal_dist,tep)
        _compare(Path(directory),expected,signed)
        return manifest


def _trusted_stage(directory, commit, approved_payload):
    """Check all eleven public assets and return only immutable software bytes.

    The caller has reviewed the release payload digest independently. This
    host-side check needs no git checkout, private key or old bootstrap.
    """
    require(re.fullmatch("[a-f0-9]{40}", commit) and
            re.fullmatch("[a-f0-9]{64}", approved_payload), "release pins required")
    root = Path(directory)
    expected = set(UNSIGNED) | {"SHA256SUMS", PUBLIC} | {v for pair in SIGNATURES for v in pair}
    require(root.resolve() == root.absolute() and root.is_dir()
            and {p.name for p in root.iterdir()} == expected, "release inventory mismatch")
    read = lambda name, size: previous.authority.content(root, name, size)
    key = serialization.load_pem_public_key(read(PUBLIC, 4096))
    require(isinstance(key, Ed25519PublicKey)
            and previous.authority.fingerprint(key) == previous.authority.PIN, "untrusted key")
    payloads = []
    for name, sig in SIGNATURES:
        raw = read(name, 65536)
        key.verify(read(sig, 64), raw)
        payloads.append(raw)
    require(sha(payloads[0]) == approved_payload, "unreviewed release")
    manifest = read("manifest.json", 4*1024*1024)
    content = read(COMPONENTS, 128*1024*1024)
    hashes = {name: previous.inputs.sha(root/name) for name in UNSIGNED}
    require(sha(manifest) == hashes["manifest.json"] and sha(content) == hashes[COMPONENTS],
            "asset changed during verification")
    sums = previous.checksums(hashes)
    require(sums == read("SHA256SUMS", 65536), "checksum inventory mismatch")
    hashes["SHA256SUMS"] = sha(sums)
    doc = json.loads(manifest, object_pairs_hook=unique_object)
    tree = doc["source_tree"]
    require(re.fullmatch("[a-f0-9]{40}", tree), "invalid source tree")
    meta = dict(version=VERSION, source_commit=commit, source_tree=tree, archive=ARCHIVE,
                archive_sha256=hashes[ARCHIVE], components=COMPONENTS, components_sha256=hashes[COMPONENTS],
                component_lock_sha256=LOCK_SHA, runtime_lock_sha256=runtime.LOCK_SHA, **SCOPE)
    require(payloads[0] == canonical(dict(schema="hashburst-v225-release-v1", assets=hashes, **meta))
            and payloads[1] == canonical(dict(schema="hashburst-v225-components-v1",
                                             release_payload_sha256=approved_payload, **meta)),
            "release scope, source or signature binding mismatch")
    require(manifest == canonical(dict(schema="hashburst-v225-manifest-v1", files=doc["files"],
                                        component_files=doc["component_files"], **meta)), "manifest policy")
    lock = (ROOT / LOCK).read_bytes()
    require(sha(lock) == LOCK_SHA, "local lock mismatch")
    spec = json.loads(lock, object_pairs_hook=unique_object)
    overlay = (ROOT / runtime.LOCK).read_bytes()
    inventory = doc["component_files"]
    require(inventory == runtime.expected(overlay), "component lock violation")
    # Keep upstream pins for every inherited component. Replace just the observer.
    for obj in spec["assets"]:
        require(inventory["app/cache/" + obj["asset"]]["sha256"] == obj["sha256"],
                "inherited component changed")
    require(doc["files"].get(runtime.LOCK) == dict(mode="100644", sha256=runtime.LOCK_SHA),
            "installer lock missing")
    pins = (ROOT / TEP_LOCK).read_bytes()
    require(sha(pins) == TEP_SHA, "native lock")
    for path, digest in json.loads(pins).items():
        name = path.removeprefix("src/")
        require(doc["files"].get(name) == dict(mode="100644", sha256=digest)
                , "native runtime mismatch")
    return content, inventory


def _stage(content, inventory, parent, commit, digest, providers=None):
    """Stage data with exclusive creates. The completion record is written last."""
    parent = Path(parent)
    info = parent.lstat()
    require(parent.is_absolute() and parent.resolve() == parent and stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700,
            "private staging parent required")
    target = parent / (PRODUCT + "-" + commit)
    target.mkdir(mode=0o700)
    try:
        total = 0
        seen = set()
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
            for m in archive:
                previous.member_path(m.name)
                require(m.name in inventory and m.name not in seen and m.type == tarfile.REGTYPE
                        and not m.issparse() and not m.linkname, "invalid member")
                mode = "100755" if m.name == "app/one/hashburst-mainnet" else "100644"
                total += m.size
                require(0 <= m.size <= 64*1024**2 and total <= 128*1024**2
                        and m.mode == (int(mode, 8) & 0o777), "invalid size or mode")
                raw = archive.extractfile(m).read(m.size+1)
                require(len(raw) == m.size and inventory[m.name] == dict(mode=mode, sha256=sha(raw)),
                        "invalid component bytes")
                output = target / m.name
                output.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
                with output.open("xb") as f:
                    f.write(raw)
                output.chmod(0o400)
                require(previous.inputs.sha(output) == inventory[m.name]["sha256"], "stage readback")
                seen.add(m.name)
        require(seen and seen == set(inventory), "incomplete software staging")
        profile = None
        if providers is not None:
            platform, extra, cache = providers
            profile = runtime.providers((target / runtime.CACHE_LOCK).read_bytes(), platform,
                                        extra, cache, target / "providers")
        record = canonical(dict(source_commit=commit, release_payload_sha256=digest, **SCOPE,
                                provider_profile=profile,
                                components=inventory, activation_performed=False, services_started=[]))
        receipt = target / "staged.json"
        with receipt.open("xb") as f:
            f.write(record)
        receipt.chmod(0o400)
        return target
    except BaseException:
        shutil.rmtree(target)
        raise


def stage(directory, commit, approved_payload, parent, providers=None):
    content, inventory = _trusted_stage(directory, commit, approved_payload)
    return _stage(content, inventory, parent, commit, approved_payload, providers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("profile","activate","personal-preview","build","check-unsigned","verify","stage","bootstrap","check-providers","probe-native","probe-tep"))
    parser.add_argument("--tep",type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--site-sha256")
    parser.add_argument("--input",type=Path)
    parser.add_argument("--directory",type=Path)
    parser.add_argument("--approved-payload-sha256")
    parser.add_argument("--stage-parent", type=Path)
    parser.add_argument("--observer-zip", type=Path)
    parser.add_argument("--personal-dist", type=Path)
    parser.add_argument("--platform", choices=runtime.PLATFORMS)
    parser.add_argument("--provider-cache", type=Path)
    parser.add_argument("--extra", action="store_true")
    opt = parser.parse_args()
    if opt.site_sha256 and opt.action != "activate":
        parser.error("--site-sha256 requires activate")
    if opt.action in ("build", "check-unsigned", "verify", "personal-preview"):
        if not opt.personal_dist:
            parser.error("--personal-dist required")
    elif opt.personal_dist:
        parser.error("--personal-dist requires a build, verification or preview")
    provider_args = None
    if opt.action in ("bootstrap", "check-providers"):
        if not (opt.platform and opt.provider_cache):
            parser.error("--platform and --provider-cache required")
        provider_args = (opt.platform, opt.extra, opt.provider_cache)
        if opt.action == "check-providers":
            result = runtime.providers((ROOT / runtime.LOCK).read_bytes(), *provider_args)
            print(json.dumps(result, sort_keys=True))
            return
    elif opt.platform or opt.provider_cache or opt.extra:
        parser.error("provider selection requires bootstrap or check-providers")
    if opt.action == "activate":
        if not (opt.commit and opt.approved_payload_sha256 and opt.directory and opt.site_sha256):
            parser.error("--commit, --approved-payload-sha256, --directory and --site-sha256 required")
        if opt.stage_parent or opt.input or opt.observer_zip:
            parser.error("unexpected activation inputs")
        from lib.v225_activation import activate
        print(json.dumps(activate(opt.directory, opt.commit, opt.approved_payload_sha256, opt.site_sha256),
                         sort_keys=True))
        return
    if opt.action == "personal-preview":
        with runtime.personal_server((ROOT / runtime.LOCK).read_bytes(), opt.personal_dist, 48723) as server:
            print("LOCAL_PREVIEW=http://127.0.0.1:48723/web3/ ACTIVATION=NO", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
        return
    if opt.action in ("probe-native", "probe-tep"):
        from lib import v223_host_probe as host
        if not opt.input:
            parser.error("--input required")
        if opt.action == "probe-tep":
            result = host.probe("tep", host.build_tep_test(opt.input))
        else:
            if not opt.directory:
                parser.error("--directory with signed HM1 assets required")
            image = host.verified_hm1(opt.directory, ROOT / LOCK)
            result = host.probe("hm1", image, host.read_regular(opt.input.absolute(), 4*1024**2))
        print(json.dumps(result, sort_keys=True))
        return
    if opt.action in ("stage", "bootstrap"):
        if not (opt.commit and opt.approved_payload_sha256 and opt.directory and opt.stage_parent):
            parser.error("--commit, --approved-payload-sha256, --directory and --stage-parent required")
        stage(opt.directory, opt.commit, opt.approved_payload_sha256, opt.stage_parent, provider_args)
    elif opt.action != "profile":
        if not (opt.commit and opt.input and opt.directory):
            parser.error("--commit, --input and --directory required")
        if not opt.observer_zip or not opt.tep:
            parser.error("--observer-zip and --tep required")
        if opt.action == "build":
            build(ROOT,opt.directory,opt.commit,opt.input,opt.observer_zip,opt.personal_dist,opt.tep)
        else:
            check(ROOT,opt.directory,opt.commit,opt.input,opt.action=="verify",opt.observer_zip,opt.personal_dist,opt.tep)
    print(json.dumps(dict(**SCOPE,version=VERSION,operation=opt.action,
                          signatures_verified=opt.action in ("verify", "stage", "bootstrap"),
                          staged=opt.action in ("stage", "bootstrap"), activation_performed=False),
                     sort_keys=True))


if __name__=="__main__":
    main()
