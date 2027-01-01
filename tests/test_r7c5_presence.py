import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from tep import hb_tep as core
from tep.hb_tep_presence import PresenceEngine


class Pair(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.nodes = []
        for i in ('a', 'b'):
            root = Path(tmp.name)/i
            with patch.multiple(core, STATE_DIR=root, PEERS_FILE=root/'peers.json',
                                KEY_FILE=root/'key', X25519_KEY=root/'transport'):
                temporary = core.TepCrypto(root)
                local = ('node-'+i, 'peer-'+i, bytes.fromhex(temporary.pubkey_hex))
                engine = PresenceEngine(local_binding=local, node_id='node-'+i, peer_id='peer-'+i,
                                        listen_host='127.0.0.1', listen_port=0, status_port=0)
            self.nodes.append(engine)
            self.addCleanup(engine.sock.close)
        self.a, self.b = self.nodes
        for e, other in ((self.a,self.b),(self.b,self.a)):
            e.peers._peers[other.node_id] = core.Peer(id=other.node_id, peer_id=other.peer_id,
                ip='127.0.0.1', port=other.listen_port, pubkey=other.crypto.pubkey_hex)
            thread = threading.Thread(target=e._recv_loop, daemon=True)
            thread.start()
            self.addCleanup(thread.join, 1)
            self.addCleanup(e._stop.set)

    @staticmethod
    def target(engine):
        return engine.node_id, engine.peer_id, bytes.fromhex(engine.crypto.pubkey_hex)

    def test_direct(self):
        seen = []
        def handler(source, q):
            seen.append(source)
            return dict(response=q['nonce'])
        self.b.presence_handler = handler
        target = self.target(self.b)
        source, addr, body = self.a.presence_exchange(target, {'nonce':'test'})
        self.assertEqual((source,addr,body),(target,('127.0.0.1',self.b.listen_port),{'response':'test'}))
        self.assertEqual(seen,[self.target(self.a)])
        self.assertFalse(self.a._app_pending)

    def test_wrong_key_and_disabled(self):
        target = self.target(self.b)
        with self.assertRaises(ValueError):
            self.a.presence_exchange((*target[:2],bytes(32)),{})
        with self.assertRaises(TimeoutError):
            self.a.presence_exchange(target,{})
        self.assertFalse(self.a._app_pending)

    def test_missing_keys_never_bootstrap(self):
        with tempfile.TemporaryDirectory() as td:
            key = Path(td)/'missing'
            with patch.object(core, 'KEY_FILE', key), self.assertRaises(ValueError):
                PresenceEngine(node_id='a', local_binding=self.target(self.a))
            self.assertFalse(key.exists())

    def test_existing_codec_rejects_presence_by_default(self):
        from tep.hb_tep_app import new_request, ProtocolError
        with self.assertRaises(ProtocolError):
            new_request(source=self.a.local_identity, destination=self.b.local_identity,
                        service='tep.presence.v1', payload={})
