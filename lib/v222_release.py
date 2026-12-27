"""Reproducible v2.2.2 candidate and offline verification. No signing key in CI."""
import argparse
from datetime import datetime, timezone
import gzip
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from lib import v221_portable_bootstrap as inputs
from lib import v221_release_signing as authority
from lib.v221_legacy_contract import unique_object
from lib.v221_release_builder import canonical, entries, git, sha
from lib.v221_technical_release import require

ROOT = Path(__file__).resolve().parents[1]
BASE = "970ce458d2c4baf832897444b97daf914c2b5f70"
BASE_TREE = "2a3bfc895ccc62c4d71da6424670df2d158eca7d"
# Only the public component inputs are reused. Rebuild both containers.
INPUT_SHA = "366a3b80d2591c1a1155fbebc3ca095b46dbe678eebe8a1b5cb3bffc91ea1144"
VERSION = "v2.2.2"
NAME = "HashBurst-Node-Installer-" + VERSION
ARCHIVE = NAME + ".tar.gz"
PORTABLE = "HashBurst-v2.2.2-public-bootstrap.tar.gz"
UNSIGNED = (ARCHIVE, PORTABLE, "manifest.json", "provenance.json", "sbom.spdx.json", "SHA256SUMS")
SIGNED = UNSIGNED + (authority.PUBLIC, authority.PAYLOAD, authority.SIG, inputs.RECEIPT, inputs.SIG)
SCOPE = dict(automatic_production_apply=False, production_activation_authorized=False,
             distribution_scope="PRIVATE_NONPRODUCTIVE_HOST", hm1_ai1_production="NOT_AUTHORIZED",
             hvm_connected_mainnet="NOT_TESTED", tep_live_federation="NOT_TESTED",
             fullnode_host_lifecycle_acceptance="HOLD")
CHANGES = {
    "install.sh", "lib/v221_persistent_bootstrap.py", "lib/v222_release.py",
    "lib/v222_signer.py", "tests/test_v222_release.py", "tools/v222-private-acceptance.sh",
    ".github/workflows/v222-release.yml", "docs/operations/INSTALLER-v2.2.2-IT.md",
    "docs/operations/INSTALLER-v2.2.2-EN.md",
}


def source(root, commit):
    require(re.fullmatch("[0-9a-f]{40}", commit) and commit != BASE, "exact maintenance commit required")
    require(git(root, "rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE, "base tree changed")
    git(root, "merge-base", "--is-ancestor", BASE, commit)
    changed = set(git(root, "diff", "--no-renames", "--name-only", "-z", BASE, commit).decode().split("\0")) - {""}
    require({"lib/v222_release.py", "lib/v222_signer.py", "install.sh", "lib/v221_persistent_bootstrap.py"}
            <= changed <= CHANGES, "unexpected maintenance delta")
    data = entries(root, commit)
    by_name = {n: b for n, _, b in data}
    require(by_name["install.sh"].split(b'VERSION="2.1.6"', 1)[1] ==
            git(root, "show", BASE + ":install.sh").split(b'VERSION="2.1.6"', 1)[1],
            "legacy installer changed")
    policy = json.loads(by_name["distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json"])["policy"]
    require(policy["automatic_production_apply"] is False and policy["new_full_node_architecture"] is False
            and all(policy[x] is True for x in ("preserve_hvm", "preserve_hb_files", "preserve_storage_aggregator")),
            "composition policy")
    return data


def pack(out, rows, prefix=""):
    with out.open("xb") as f, gzip.GzipFile(filename="", fileobj=f, mode="wb", mtime=0,
                                             compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for name, mode, raw in rows:
                m = tarfile.TarInfo(prefix + name)
                m.uid = m.gid = m.mtime = 0
                m.uname = m.gname = ""
                m.mode = 0o755 if mode == "100755" else 0o644
                m.size = len(raw)
                tar.addfile(m, io.BytesIO(raw))


def portable(upstream, out):
    require(inputs.sha(upstream) == INPUT_SHA, "unexpected public component source")
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        files = inputs.inventory(upstream, path)
        inputs.public_pins(files)
        pack(out, ((n, "100644", (path/n).read_bytes()) for n in sorted(files)))
        require(inputs.inventory(out) == files, "portable inputs changed")
    return files


def spdx(files, commit, epoch):
    created = datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"spdxVersion": "SPDX-2.3", "SPDXID": "SPDXRef-DOCUMENT", "dataLicense": "CC0-1.0",
            "name": NAME, "documentNamespace": "https://github.com/hashburst/node-installer/spdx/" + commit,
            "creationInfo": {"creators": ["Tool: hashburst-installer-2.2.2"], "created": created},
            "files": [{"SPDXID": "SPDXRef-File-" + str(i), "fileName": "./" + n,
                       "checksums": [{"algorithm": "SHA256", "checksumValue": files[n]["sha256"]}],
                       "licenseConcluded": "NOASSERTION", "copyrightText": "NOASSERTION"}
                      for i, n in enumerate(sorted(files))]}


def build(root, commit, upstream, out):
    rows = source(root, commit)
    tree = git(root, "rev-parse", commit + "^{tree}").decode().strip()
    epoch = int(git(root, "show", "-s", "--format=%ct", commit))
    out.mkdir(mode=0o700)
    pack(out/ARCHIVE, rows, NAME + "/")
    public = portable(upstream, out/PORTABLE)
    files = {n: dict(mode=m, sha256=sha(b)) for n, m, b in rows}
    metadata = dict(version=VERSION, source_commit=commit, source_tree=tree, archive=ARCHIVE,
                    archive_sha256=inputs.sha(out/ARCHIVE), public_archive=PORTABLE,
                    public_archive_sha256=inputs.sha(out/PORTABLE), **SCOPE)
    manifest = dict(schema="hashburst-v222-manifest-v1", files=files, public_files=public, **metadata)
    provenance = dict(schema="hashburst-v222-provenance-v1", builder="lib/v222_release.py",
                      source_repository="https://github.com/hashburst/node-installer",
                      maintenance_base=BASE, public_input_sha256=INPUT_SHA, **metadata)
    for name, value in (("manifest.json", manifest), ("provenance.json", provenance),
                        ("sbom.spdx.json", spdx(files, commit, epoch))):
        (out/name).write_bytes(canonical(value))
    (out/"SHA256SUMS").write_bytes(checksums(digests(out)))
    return manifest


def digests(directory):
    return {n: inputs.sha(directory/n) for n in UNSIGNED if n != "SHA256SUMS"}


def checksums(assets):
    return "".join(assets[n] + "  " + n + "\n" for n in sorted(assets) if n != "SHA256SUMS").encode()


def payloads(directory, commit):
    require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "full commit required")
    assets = digests(directory)
    sums = authority.content(directory, "SHA256SUMS", 4096)
    require(sums == checksums(assets), "checksum inventory")
    assets["SHA256SUMS"] = sha(sums)
    release = dict(schema="hashburst-v222-release-v1", version=VERSION, source_commit=commit,
                   assets=assets, private_persistent_host_lifecycle="PASS",
                   host_evidence="REVALIDATED_AT_SIGNER", **SCOPE)
    bundle = dict(schema="hashburst-v222-bootstrap-v1", version=VERSION, source_commit=commit,
                  release_payload_sha256=sha(canonical(release)), public_archive_sha256=assets[PORTABLE],
                  installer_archive_sha256=assets[ARCHIVE], **SCOPE)
    return canonical(release), canonical(bundle)


def member_path(name):
    p = PurePosixPath(name)
    require(name and name != "." and not p.is_absolute() and ".." not in p.parts
            and str(p) == name and "\\" not in name, "unsafe source path")


def unpack(path, manifest, target=None):
    files = manifest["files"]
    require(files and isinstance(files, dict), "empty signed inventory")
    found = set()
    size = 0
    prefix = NAME + "/"
    with tarfile.open(path, "r:gz") as t:
        for m in t:
            require(m.name.startswith(prefix) and m.isfile() and not m.issparse(), "invalid Installer member")
            name = m.name[len(prefix):]
            member_path(name)
            require(name in files and name not in found, "unexpected or repeated source path")
            size += m.size
            require(0 <= m.size <= 64*1024**2 and size <= 128*1024**2, "excessive archive")
            raw = t.extractfile(m).read(m.size+1)
            mode = files[name]["mode"]
            require(mode in ("100644", "100755") and m.mode == (int(mode, 8) & 0o777)
                    and len(raw) == m.size and sha(raw) == files[name]["sha256"], "Installer member mismatch")
            if target is not None:
                dest = target/name
                dest.parent.mkdir(parents=True, exist_ok=True)
                require(dest.resolve() == dest, "source path redirection")
                with dest.open("xb") as f:
                    f.write(raw)
                dest.chmod(0o555 if mode == "100755" else 0o444)
            found.add(name)
    require(found == set(files), "missing Installer member")


def verify(directory, commit):
    d = Path(directory)
    key = serialization.load_pem_public_key(authority.content(d, authority.PUBLIC, 4096))
    require(isinstance(key, Ed25519PublicKey) and authority.fingerprint(key) == authority.PIN,
            "untrusted release authority")
    release, bootstrap = payloads(d, commit)
    for name, sig, expected in ((authority.PAYLOAD, authority.SIG, release),
                                (inputs.RECEIPT, inputs.SIG, bootstrap)):
        raw = authority.content(d, name, 16384)
        require(raw == expected, "wrong release, policy or artifact")
        key.verify(authority.content(d, sig, 64), raw)
    assets = json.loads(release)["assets"]
    raw = authority.content(d, "manifest.json", 4*1024**2)
    require(sha(raw) == assets["manifest.json"], "changed manifest")
    manifest = json.loads(raw, object_pairs_hook=unique_object)
    expected = dict(schema="hashburst-v222-manifest-v1", version=VERSION, source_commit=commit,
                    archive=ARCHIVE, archive_sha256=assets[ARCHIVE], public_archive=PORTABLE,
                    public_archive_sha256=assets[PORTABLE], **SCOPE)
    require(all(canonical(manifest.get(k)) == canonical(v) for k, v in expected.items()), "manifest binding")
    unpack(d/ARCHIVE, manifest)
    public = inputs.inventory(d/PORTABLE)
    inputs.public_pins(public)
    require(public == manifest["public_files"], "public components mismatch")
    return manifest


def verify_source_tree(installer, commit, source=ROOT):
    files = verify(installer, commit)["files"]
    for name, info in files.items():
        member_path(name)
        p = source/name
        require(p.resolve() == p and inputs.sha(p) == info["sha256"]
                and bool(p.stat().st_mode & 0o111) == (info["mode"] == "100755"), "changed source: " + name)
    for p in source.rglob("*"):
        require(not p.is_symlink() and (p.is_dir() or p.relative_to(source).as_posix() in files),
                "unexpected file in extracted Installer")


def extract(directory, installer, commit, target):
    require(Path(directory).resolve() == Path(installer).resolve(), "one signed asset directory required")
    m = verify(installer, commit)
    require(inputs.inventory(Path(installer)/PORTABLE, target) == m["public_files"], "portable input changed")
    return m


def extract_installer(installer, commit, target):
    unpack(Path(installer)/ARCHIVE, verify(installer, commit), target)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("build", "verify", "extract"))
    parser.add_argument("--commit", required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--target", type=Path)
    a = parser.parse_args()
    if a.operation == "build":
        require(a.input is not None, "pinned public input required")
        m = build(ROOT, a.commit, a.input, a.directory)
        print("V222_UNSIGNED_CANDIDATE=PASS")
    else:
        m = verify(a.directory, a.commit)
        if a.operation == "extract":
            require(a.target is not None and a.target.is_absolute(), "fresh absolute target required")
            a.target.mkdir(mode=0o700)
            unpack(a.directory/ARCHIVE, m, a.target)
            verify_source_tree(a.directory, a.commit, a.target)
        print("V222_DUAL_ED25519_VERIFICATION=PASS")
    print("SOURCE_COMMIT=" + m["source_commit"])
    print("ARCHIVE_SHA256=" + m["archive_sha256"])
    print("PORTABLE_SHA256=" + m["public_archive_sha256"])
    print("PRODUCTION_ACTIVATION=NO")


if __name__ == "__main__":
    main()
