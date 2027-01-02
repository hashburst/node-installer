"""Opt-in certified epoch adapter for a future signed distribution."""
import re
import json
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

NETWORK = 'e7e05608618c0825af3ab3f92b329d6fce0c083d2c39825025467439f36ff12e'
GENESIS = 'd92f2415c63da988bd8f721e82b9b82c98bdcbcfdaeb6aa4c2090f22408262e7'
G7 = '9111be82f3791c0a4b56f5fb0b27e689cf5c5849dfc2d243970f2cb3cfa2c7db'
PROFILE = 'hb-production-site-g4-v2'
FIELDS = {'tep_signing_key','epoch_anchor','epoch_version','epoch_height','epoch_evidence_sha256'}


def validate_site(site):
    if (site.get('schema') != PROFILE or site.get('profile') != 'full-node'
            or site.get('tep_network') != NETWORK):
        raise ValueError('certified full-node profile required')
    for field in ('tep_signing_key','epoch_anchor','epoch_evidence_sha256','tep_address'):
        v = site.get(field)
        if (type(v) is not str or not re.fullmatch('[a-f0-9]{64}',v)
                or v in (NETWORK, G7, '00'*32, 'a5'*32)):
            raise ValueError('invalid epoch pin')
    for field in ('epoch_height','epoch_version'):
        if type(site.get(field)) is not int or not 1 <= site[field] < 2**64:
            raise ValueError('invalid epoch position')


def validate_snapshot(data, site):
    validate_site(site)
    signed = dict(data)
    signature = signed.pop('local_signature',None)
    if signed.get('local_address') != site['tep_address'] or type(signature) is not str:
        raise ValueError('missing local identity proof')
    message = json.dumps(signed,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
    try:
        key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(site['tep_signing_key']))
        key.verify(bytes.fromhex(signature),b'HB-TEP-SITE-REGISTRY-v1\x00'+message)
    except Exception as exc:
        raise ValueError('invalid signed local registry') from exc
    if (data.get('genesis_id') != GENESIS or data.get('network_id') != NETWORK
            or data.get('dns_source') != 'tep_ledger_live'
            or data.get('checkpoint_id') == G7
            or type(data.get('validator_set_version')) is not int
            or data['validator_set_version'] != site['epoch_version']
            or type(data.get('finalized_count')) is not int
            or data['finalized_count'] <= site['epoch_height']
            or data.get('epoch_anchor') != site['epoch_anchor']
            or data.get('epoch_evidence_sha256') != site['epoch_evidence_sha256']):
        raise ValueError('unverified or stale validator epoch')


def attach(site, ledger, private_reader, read_registry, engine, identity, reach, sign):
    """Attach the verified local generation. Caller owns the existing APP service."""
    from hashburst_tep import mainnet_live as live
    from hashburst_tep.peer_finality import FederatedLedger
    from hashburst_tep.peer_presence import PeerDirectory
    validate_site(site)
    trust = ledger.trust
    if (not isinstance(ledger,FederatedLedger) or ledger.fd is None
            or trust.genesis != GENESIS or trust.network != NETWORK
            or trust.initial.checkpoint_id().hex() != site['epoch_anchor']
            or trust.initial.count != site['epoch_height']
            or trust.pins[0] != site['epoch_evidence_sha256']
            or trust.initial.validator_set_version != site['epoch_version']
            or identity.signing_public_key.hex() != site["tep_signing_key"]
            or identity.ledger_address(trust.initial.network_id).hex() != site['tep_address']
            or not engine.app_ready or engine.presence_handler is not None):
        raise ValueError('local epoch or identity mismatch')
    reader = live.State(private_reader,trust)
    try:
        view = PeerDirectory(reader,read_registry,engine,local_sign=sign)
        engine.presence_handler = view.responder(identity,reach,sign)
        return view
    except BaseException:
        reader.close()
        raise
