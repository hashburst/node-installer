"""Synthetic tests for the explicit production host transition and issuer."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from lib import v223_activation as host, v223_signer as signer, v223_release as release


class Activation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.site = dict(schema="hb-production-site-v1",profile="full-node",
                         config_sha256="b"*64, release_sha256="d"*64,
                         min_finalized_height=2771,tep_network="e"*64,tep_address="f"*64)
        self.cfg = dict(schema=1, role="observer",node_id="observer",peer_id="one",
                        network="mainnet",protocol={"chain_id":4735489},p2p_port=31317,
                        rpc_listen="127.0.0.1:18019",checkpoint_height=8,
                        data_dir="/var/lib/hashburst-hvm-mainnet-ingress",
                        p2p_key_file="/etc/hashburst-hvm-mainnet-ingress/p2p.key",
                        bootnodes=["one"])
        self.tep = dict(dns_source="tep_ledger_live",network_id="e"*64,checkpoint_id="3"*64,
                        registered=2,confirmed=2,observed_at=100,expires_at=130,
                        members=[dict(address=c*64,confirmed=True) for c in "af"])

    def test_operator_only(self):
        self.assertTrue(all(release.SCOPE[k] is True for k in (
            "productive","production_activation","production_activation_authorized")))
        self.assertFalse(release.SCOPE["automatic_production_apply"])
        with patch.object(host, "transaction") as start, self.assertRaises((ValueError, OSError)):
            host.activate(self.root, "1"*40, "2"*64, "3"*64)
        start.assert_not_called()

    def test_site(self):
        args = (self.cfg,self.cfg["protocol"],"d"*64)
        host.check_site(self.site,*args)
        for override in (dict(tep_network="a5"*32),dict(profile="other"),
                         dict(release_sha256="5"*64),dict(min_finalized_height=0)):
            with self.assertRaises(ValueError):
                host.check_site(self.site|override,*args)
        for cfg in (dict(role="validator"), dict(consensus_key_file="key"), dict(bootnodes=[])):
            with self.assertRaises(ValueError):
                host.check_site(self.site,self.cfg|cfg,*args[1:])

    def test_dynamic_members(self):
        host.check_tep(self.tep,self.site,101)
        added=self.tep["members"]+[dict(address="1"*64,confirmed=False)]
        host.check_tep(self.tep|dict(members=added, registered=3),self.site,102)
        for change in (dict(dns_source="static"),dict(expires_at=120),
                       dict(network_id="c"*64),dict(confirmed=1),
                       dict(members=[self.tep["members"][0]]*2),
                       dict(checkpoint_id="9111be82f3791c0a4b56f5fb0b27e689cf5c5849dfc2d243970f2cb3cfa2c7db")):
            with self.assertRaises(ValueError):
                host.check_tep(self.tep|change,self.site,102)
        for now in (99,130,131):
            with self.assertRaises(ValueError):
                host.check_tep(self.tep,self.site,now)

    def test_signed_observer_layout(self):
        from lib import v221_mainnet_observer_lifecycle as replay
        self.assertEqual((host.STATE,host.KEY),(replay.STATE,replay.KEY))
        units=host.unit_texts(self.root,self.cfg)
        unit=units[host.UNITS[0]].decode()
        self.assertIn("ReadWritePaths=/var/lib/hashburst-hvm-mainnet-ingress\n",unit)
        self.assertNotIn("ReadWritePaths=/etc",unit)
        for field,value in (("data_dir","/var/lib/hashburst-v223/hvm"),
                            ("data_dir","/var/lib/hashburst-hvm-mainnet"),
                            ("p2p_key_file","/var/lib/hashburst-v223/hvm/p2p.key"),
                            ("p2p_key_file",str(host.STATE/"p2p.key")),
                            ("p2p_key_file","/etc/hashburst-hvm-mainnet/p2p.key")):
            with self.assertRaises(ValueError):
                host.check_site(self.site,self.cfg|{field:value},self.cfg["protocol"],"d"*64)

    def test_observer_key_separation(self):
        state=self.root/"state"
        keys=self.root/"keys"
        state.mkdir(mode=0o700)
        keys.mkdir(mode=0o700)
        key=keys/"p2p.key"
        key.write_bytes(b"fixture")
        key.chmod(0o600)
        uid=os.geteuid()
        if uid == 0:
            uid=65534
            os.chown(state,uid,-1)
            os.chown(key,uid,-1)
        with patch.object(host,"STATE",state),patch.object(host,"KEY",key):
            host.check_observer_paths(uid)
            key.chmod(0o644)
            with self.assertRaises(ValueError):
                host.check_observer_paths(uid)
            key.chmod(0o600)
            os.link(key,state/"other")
            with self.assertRaises(ValueError):
                host.check_observer_paths(uid)
            (state/"other").unlink()
            key.rename(keys/"actual")
            key.symlink_to(keys/"actual")
            with self.assertRaises(ValueError):
                host.check_observer_paths(uid)

    def test_service_prerequisites(self):
        samples = {48009:self.tep,8091:dict(status="ok",dependency_mode="normal",
                   ipfs_private=True,capacity=dict(available=True)),
                   8094:dict(network=dict(storage_nodes_online=2))}
        with patch.object(host.time,"time",return_value=102), patch.object(
                host, "get", side_effect=lambda p,u: json.dumps(samples[p]).encode()):
            host.dependencies(self.site)
            samples[8091]["dependency_mode"]="isolated"
            with self.assertRaises(ValueError):
                host.dependencies(self.site)

    def flow(self, test, receipt):
        self.calls=[]
        def ctl(*args):
            self.calls.append(args)
            if args[0]=="show":
                return "FragmentPath="+str(self.root/args[1])+"\nDropInPaths="
            return ""
        units=host.unit_texts(self.root,self.cfg)
        with patch.object(host,"SYSTEM",self.root), patch.object(host,"control",side_effect=ctl):
            return host.transaction(units,test,receipt)

    def test_service_sequence(self):
        probe=Mock(return_value=2771)
        self.assertEqual(self.flow(probe,lambda n:n),2771)
        self.assertEqual(probe.call_count,2)
        for u in host.UNITS:
            self.assertTrue((self.root/u).is_file())
            self.assertLess(self.calls.index(("start",u)),self.calls.index(("enable",u)))

    def test_rollback_after_enable(self):
        probe=Mock(side_effect=[2771,ValueError("lost health")])
        receipt=Mock()
        with self.assertRaises(ValueError):
            self.flow(probe,receipt)
        receipt.assert_not_called()
        for u in host.UNITS:
            self.assertIn(("stop",u),self.calls)
            self.assertIn(("disable",u),self.calls)
            self.assertFalse((self.root/u).exists())

    def test_preserve_other_unit(self):
        old = self.root/host.UNITS[1]
        old.write_bytes(b"other")
        with self.assertRaises(FileExistsError):
            self.flow(Mock(),Mock())
        self.assertFalse((self.root/host.UNITS[0]).exists())
        self.assertEqual(old.read_bytes(),b"other")
        self.assertFalse(any(c[0] in ("stop","start","enable") for c in self.calls))

    def test_signing_pin_and_approved_payload(self):
        key=Ed25519PrivateKey.generate()
        a=self.root/"a"
        b=self.root/"b"
        for path in (a,b):
            release._candidate(path,"a"*40,"b"*40,1700000000,[("demo","100644",b"data")],
                               [("app/cache/demo","100644",b"test")])
        approved=host.sha((a/"release-payload.json").read_bytes())
        with self.assertRaises(ValueError):
            signer.attach(a,approved,key)
        auth=release.previous.authority
        with patch.object(auth,"PIN",auth.fingerprint(key.public_key())):
            with self.assertRaises(ValueError):
                signer.attach(a,"0"*64,key)
            signer.attach(a,approved,key)
            release._compare(a,b,True)
            with self.assertRaises(FileExistsError):
                signer.attach(a,approved,key)
