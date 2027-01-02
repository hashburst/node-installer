"""Site pins must agree with the trusted local reader, including after turnover."""
import unittest
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from lib import tep_epoch as ep, v223_activation as host


class CertifiedSite(unittest.TestCase):
    def test_epoch(self):
        signer = Ed25519PrivateKey.generate()
        def signed(row):
            payload = json.dumps(row,sort_keys=True,separators=(',',':')).encode('ascii')
            return dict(row,local_signature=signer.sign(b'HB-TEP-SITE-REGISTRY-v1\x00'+payload).hex())
        site = dict(tep_signing_key=signer.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex(),schema=ep.PROFILE, profile='full-node', tep_network=ep.NETWORK,
            tep_address='f'*64, epoch_anchor='a'*64, epoch_evidence_sha256='b'*64,
            epoch_height=9,epoch_version=5,config_sha256='c'*64,
            release_sha256='d'*64,min_finalized_height=2771)
        cfg = dict(schema=1,role='observer',node_id='observer',peer_id='one',
            network='mainnet',protocol={'chain_id':4735489},p2p_port=31317,
            rpc_listen='127.0.0.1:18019',checkpoint_height=8,
            data_dir=str(host.STATE),p2p_key_file=str(host.KEY),bootnodes=['one'])
        args = cfg,cfg['protocol'],site['release_sha256']
        host.check_site(site,*args)
        legacy = {k:v for k,v in site.items() if k not in ep.FIELDS}
        with self.assertRaises(ValueError):
            host.check_site(dict(legacy,schema='hb-production-site-v1'),*args)
        data = dict(local_address=site['tep_address'],dns_source='tep_ledger_live',network_id=ep.NETWORK,genesis_id=ep.GENESIS,
            epoch_anchor='a'*64,epoch_evidence_sha256='b'*64,validator_set_version=5,
            checkpoint_id='c'*64,finalized_count=10,registered=2,confirmed=2,
            observed_at=100,expires_at=130,members=[dict(address=c*64,confirmed=True) for c in 'fe'])
        host.check_tep(signed(data),site,102)
        with self.assertRaises(ValueError):
            host.check_tep(dict(signed(data),finalized_count=15),site,102)
        for key,value in [('epoch_anchor','c'*64),('epoch_evidence_sha256','c'*64),
                ('checkpoint_id',ep.G7),('validator_set_version',1),('finalized_count',9),
                ('dns_source','static'),('dns_source','tep_ledger_test'),('confirmed',1),
                ('genesis_id','e'*64),('network_id','a'*64)]:
            with self.assertRaises(ValueError):
                host.check_tep(signed(dict(data,**{key:value})),site,102)
        with self.assertRaises(ValueError):
            host.check_tep(signed(data),site,130)
