import json
import unittest
from unittest.mock import patch, Mock
from lib import v224_directory as d, v224_release as r, tep_epoch as ep


class Candidate(unittest.TestCase):
    def test_native_lock(self):
        raw = (r.ROOT / r.TEP_LOCK).read_bytes()
        self.assertEqual(r.sha(raw), r.TEP_SHA)
        pins = json.loads(raw)
        for mod in ("peer_epoch","peer_finality","peer_turnover","peer_presence","peer_runtime"):
            self.assertIn("src/hashburst_tep/"+mod+".py",pins)
        with self.assertRaises(ValueError):
            list(r.native_rows(raw+b' ',r.ROOT))

    def test_directory(self):
        site = dict(tep_network=ep.NETWORK, schema=ep.PROFILE, profile="full-node",
                    epoch_version=1,epoch_height=1,tep_signing_key="11"*32,
                    tep_address="22"*32,epoch_anchor="33"*32,epoch_evidence_sha256="44"*32)
        view = Mock()
        priv = b'{"local_signature":"test","local_address":"test","members":[]}'
        pub = b'{"members":[]}'
        view.read.side_effect=lambda path:(200,priv if path==d.PRIVATE else pub)
        app=d.Directory(view,site)
        def get(path=d.PUBLIC,addr="127.0.0.1"):
            start=Mock()
            body,=app(dict(PATH_INFO=path,REMOTE_ADDR=addr,REQUEST_METHOD="GET"),start)
            return start.call_args.args[0][:3],body
        self.assertEqual(get()[0],"503")
        with self.assertRaises(ValueError):
            app.refresh([])
        with patch.object(d,"check_tep"):
            app.refresh([])
            self.assertEqual(get(),("200",pub))
            self.assertEqual(get(d.PRIVATE),("200",priv))
            self.assertEqual(get(addr="10.0.0.1")[0],"403")
            view.read.side_effect=lambda path:(200,priv)
            self.assertEqual(get()[0],"503")
            view.refresh.side_effect=TimeoutError
            with self.assertRaises(TimeoutError):
                app.refresh([])
            self.assertEqual(get()[0],"503")
