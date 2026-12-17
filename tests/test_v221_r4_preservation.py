"""Scoped R4 source preservation and transactional inactive composition.

The baseline is the real annotated v2.2.0 tag's peeled commit and tree.
This is not a production/runtime authorization or proof of account ownership.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
BASE="6a53ee0cfe6a5b24ed26312739bc936d6463b6b4"
BASE_TREE="3f1cec955fbf1d9becf5ba4fb1a6403708bca403"
PROTECTED_ROOTS=("aggregator","hbfiles","replication","ipfs-scripts","ha","tep","systemd",
                 "config","baseline","patched","integrations","staging","tools")
EXCLUDED=("archive/","docs/")  # separately reconciled historical/documentation work
EXPLICIT={"install.sh",".github/workflows/ci.yml"}


def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])


def inventory(commit):
    entries={}
    for line in git("ls-tree","-r","-z",commit).split(b"\0"):
        if not line:
            continue
        meta,path=line.split(b"\t",1)
        entries[path.decode()]=meta.decode()
    return entries


def subsequence(before,after):
    it=iter(after.splitlines(keepends=True))
    return all(any(line==original for line in it) for original in before.splitlines(keepends=True))


def snapshot(root):
    result={}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("unexpected generation symlink")
        if p.is_file():
            result[p.relative_to(root).as_posix()]=(stat.S_IMODE(p.stat().st_mode),
                                                  hashlib.sha256(p.read_bytes()).hexdigest())
        elif not p.is_dir():
            raise ValueError("unexpected generation member")
    return result


class R4Preservation(unittest.TestCase):
    def test_exact_v220_runtime_sources_modes_and_ci(self):
        self.assertEqual(git("rev-parse",BASE+"^{tree}").decode().strip(),BASE_TREE)
        base,current=inventory(BASE),inventory("HEAD")
        checked=0
        for path,metadata in base.items():
            if path.startswith(EXCLUDED) or path in EXPLICIT:
                continue
            self.assertEqual(current.get(path),metadata,path)
            checked+=1
        self.assertGreater(checked,150)
        for root in PROTECTED_ROOTS:
            prefix=root+"/"
            self.assertEqual({p:v for p,v in current.items() if p.startswith(prefix)},
                             {p:v for p,v in base.items() if p.startswith(prefix)},root)
        for path in EXPLICIT:
            self.assertEqual(base[path].split()[0],current[path].split()[0],path)
            old,new=git("show",BASE+":"+path),git("show","HEAD:"+path)
            self.assertTrue(subsequence(old,new),path+" previous content removed or reordered")
        old=git("show",BASE+":install.sh")
        new=git("show","HEAD:install.sh")
        delimiter=b'VERSION="2.1.6"'
        self.assertEqual(new.split(delimiter,1)[1],old.split(delimiter,1)[1])
        print("V220_RUNTIME_SOURCE_PRESERVATION=PASS")
        print("V220_BASELINE_TRACKED_FILES_VERIFIED="+str(checked))

    def test_successor_candidate_not_an_active_binding(self):
        lock=json.loads((ROOT/"distribution/v221-artifact-lock.json").read_bytes())
        composition=json.loads((ROOT/"distribution/HASHBURST-NODE-INSTALLER-V2.2.1-COMPOSITION.json").read_bytes())
        pending=json.loads((ROOT/"distribution/v221-node-successor-candidate.json").read_bytes())
        node=[a for a in lock["assets"] if a["repository"]=="hashburst/node"]
        self.assertEqual(len(node),1)
        active=node[0]
        self.assertEqual(active["tag"],pending["current_release"])
        self.assertEqual(active["source_commit"],pending["current_source_commit"])
        self.assertEqual(active["sha256"],pending["current_archive_sha256"])
        self.assertEqual(composition["components"]["node"]["release"],active["tag"])
        self.assertEqual(composition["components"]["node"]["archive_sha256"],active["sha256"])
        self.assertNotEqual(pending["candidate_release"],active["tag"])
        self.assertNotIn(pending["candidate_source_commit"],[a.get("source_commit") for a in lock["assets"]])
        self.assertEqual(pending["binding_state"],"HOLD_UNSIGNED_CANDIDATE")
        for field in ("signed","activation_authorized","automatic_production_apply"):
            self.assertIs(pending[field],False)
        self.assertRegex(pending["candidate_source_tree"],r"^[0-9a-f]{40}$")
        self.assertRegex(pending["candidate_ci_artifact_zip_sha256"],r"^[0-9a-f]{64}$")
        self.assertEqual(pending["candidate_runtime_evidence"]["NODE_V022_CANDIDATE_RELEASE_SIGNATURE"],
                         "NOT_AUTHORIZED_NOT_TESTED")
        self.assertNotEqual(pending["candidate_source_commit"],pending["prior_candidate"]["candidate_source_commit"])
        self.assertIs(lock["activation_authorized"],False)
        self.assertIs(composition["policy"]["automatic_production_apply"],False)
        print("R4_NODE_UNSIGNED_CANDIDATE_QUARANTINED=PASS")

    @unittest.skipUnless(os.environ.get("HB_R4_RELEASE_CACHE"),"locked official artifacts required")
    def test_real_inactive_generations_rollback_and_failed_upgrade(self):
        cache=Path(os.environ["HB_R4_RELEASE_CACHE"]).resolve()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            workspace=root/"work"
            identity=root/"persistent-identity"
            identity.write_bytes(b"disposable test identity, not an actual credential")
            before=identity.read_bytes()
            def run(*args,check=True):
                return subprocess.run(["bash",str(ROOT/"install.sh"),"--bootstrap-v221",
                                       "--workspace",str(workspace),*map(str,args)],
                                      cwd=ROOT,check=check,capture_output=True,text=True,timeout=60)
            def selection():
                return json.loads((workspace/"selection.json").read_bytes())
            run("--cache",cache)
            first=selection()["current"]
            self.assertIsNone(selection()["previous"])
            first_snapshot=snapshot(workspace/first)
            run("--cache",cache)
            second_state=selection()
            second=second_state["current"]
            self.assertNotEqual(first,second)
            self.assertEqual(second_state["previous"],first)
            self.assertEqual(snapshot(workspace/second),first_snapshot)
            for generation in (first,second):
                receipt=json.loads((workspace/generation/"PREPARED.json").read_bytes())
                self.assertIs(receipt["activation_authorized"],False)
                self.assertEqual(len(receipt["assets"]),4)
            broken=root/"broken-cache"
            shutil.copytree(cache,broken)
            archive=broken/"HashBurst-Node-v0.2.1.tar.gz"
            with archive.open("ab") as f: f.write(b"tamper")
            self.assertNotEqual(run("--cache",broken,check=False).returncode,0)
            self.assertEqual(selection(),second_state)
            self.assertEqual(snapshot(workspace/first),first_snapshot)
            self.assertEqual(snapshot(workspace/second),first_snapshot)
            # Refuse a rollback target with an unauthorized activation receipt.
            receipt=workspace/first/"PREPARED.json"
            original=receipt.read_bytes()
            modified=json.loads(original)
            modified["activation_authorized"]=True
            receipt.write_text(json.dumps(modified))
            self.assertNotEqual(run("--rollback",check=False).returncode,0)
            self.assertEqual(selection(),second_state)
            receipt.write_bytes(original)
            run("--rollback")
            self.assertEqual(selection(),{"current":first,"previous":None})
            self.assertEqual(snapshot(workspace/first),first_snapshot)
            self.assertEqual(snapshot(workspace/second),first_snapshot)
            self.assertEqual(identity.read_bytes(),before)
            print("R4_OFFICIAL_INACTIVE_GENERATIONS_ROLLBACK=PASS")
            print("R4_TAMPERED_LOCKED_ARTIFACT=REFUSED")


if __name__=="__main__":
    unittest.main()
