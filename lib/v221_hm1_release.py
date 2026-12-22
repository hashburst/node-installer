"""Verify the independently signed HM1 Linux distribution before composition."""
import hashlib
import json
import tarfile
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .v221_node_signature import PIN

ARCHIVE = 'HashburstMiner-HM1-linux-x86_64.tar.gz'
ASSETS = {ARCHIVE, 'native-dependencies.txt', 'SHA256SUMS'}
SIDECARS = {'hm1-release-payload.json', 'hm1-release-payload.sig', 'hm1-release-ed25519-public.pem'}


def read(root, name, limit):
    p = Path(root) / name
    if p.is_symlink() or not p.is_file() or p.stat().st_size > limit:
        raise ValueError('invalid HM1 asset: ' + name)
    return p.read_bytes()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root, entry):
    if (entry.get('repository'), entry.get('asset'), entry.get('state')) != (
        'hashburst/HashburstMiner', ARCHIVE, 'signed_release_published'
    ):
        raise ValueError('official HM1 release binding required')
    root = Path(root)
    raw = read(root, 'hm1-release-payload.json', 65536)
    key = serialization.load_pem_public_key(read(root, 'hm1-release-ed25519-public.pem', 4096))
    if not isinstance(key, Ed25519PublicKey) or digest(key.public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )) != PIN:
        raise ValueError('untrusted HM1 signing key')
    key.verify(read(root, 'hm1-release-payload.sig', 64), raw)
    payload = json.loads(raw)
    if (payload.get('schema') != 'hashburst-hm1-signed-distribution-v1'
            or payload.get('platform') != 'linux-x86_64'
            or payload.get('production_activation_authorized') is not False
            or set(payload.get('assets', {})) != ASSETS
            or payload['assets'][ARCHIVE] != entry.get('sha256')):
        raise ValueError('HM1 release contract mismatch')
    for field in ('tag', 'source_commit', 'workflow_sha', 'workflow_run', 'ci_zip_sha256'):
        if not entry.get(field) or payload.get(field) != entry[field]:
            raise ValueError('HM1 source binding mismatch: ' + field)
    for name in ASSETS:
        if digest(read(root, name, 32 * 1024 * 1024)) != payload['assets'][name]:
            raise ValueError('HM1 digest mismatch: ' + name)
    with tarfile.open(root / ARCHIVE, 'r:gz') as archive:
        members = archive.getmembers()
        if (len(members) != 3 or {m.name for m in members} != {'HashburstMiner', 'LICENSE', 'manifest.json'}
                or any(not m.isfile() or m.size > 32*1024*1024 for m in members)):
            raise ValueError('invalid HM1 archive inventory')
        manifest = json.load(archive.extractfile('manifest.json'))
        for field in ('source_commit', 'workflow_sha', 'workflow_run', 'platform', 'production_activation_authorized'):
            if manifest.get(field) != payload[field]:
                raise ValueError('HM1 manifest mismatch: ' + field)
        if manifest.get('schema') != 'hashburst-hm1-linux-distribution-v1' or manifest.get('build_baseline') != 'ubuntu-22.04' or set(manifest.get('files', {})) != {'HashburstMiner', 'LICENSE'}:
            raise ValueError('invalid HM1 manifest')
        for name, expected in manifest['files'].items():
            data = archive.extractfile(name).read()
            if digest(data) != expected:
                raise ValueError('HM1 member digest mismatch')
            if name == 'HashburstMiner' and (not archive.getmember(name).mode & 0o111 or
                    data[:6] != b'\x7fELF\x02\x01' or data[18:20] != b'\x3e\x00'):
                raise ValueError('HM1 executable architecture mismatch')
    return payload
