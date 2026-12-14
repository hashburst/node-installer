"""Bounded JSON enrollment transport; deploy behind authenticated HTTPS ingress."""
import json, urllib.request, urllib.parse
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from lib.foundation_enrollment import message

def dispatch(authority,path,data):
    if path=="/challenge" and set(data)=={"public_key","terms_sha256","language"}:
        return authority.issue(**data)
    if path=="/enroll" and set(data)=={"challenge","signature"}:
        cert,sig=authority.enroll(data["challenge"],bytes.fromhex(data["signature"]))
        return {"certificate":cert,"signature":sig.hex()}
    raise ValueError("invalid request")

def enroll_remote(url,pinned,key,public_key,digest,language):
    parsed=urllib.parse.urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("HTTPS authority required")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    opener=urllib.request.build_opener(NoRedirect())
    def post(path,data):
        req=urllib.request.Request(url.rstrip("/")+path,data=message(data),headers={"Content-Type":"application/json"})
        with opener.open(req,timeout=15) as response:
            raw=response.read(65537)
        if len(raw)>65536:
            raise ValueError("oversized response")
        return json.loads(raw)
    c=post("/challenge",dict(public_key=public_key,terms_sha256=digest,language=language))
    if (c["public_key"],c["terms_sha256"],c["language"],c["domain"])!=(public_key,digest,language,"hashburst-enrollment-preview-v1"):
        raise ValueError("challenge binding mismatch")
    result=post("/enroll",dict(challenge=c,signature=key.sign(message(c)).hex()))
    cert=result["certificate"]
    Ed25519PublicKey.from_public_bytes(pinned).verify(bytes.fromhex(result["signature"]),message(cert))
    if (cert["subject"],cert["terms_sha256"],cert["language"],cert["nonce"],cert["domain"])!=(public_key,digest,language,c["nonce"],"hashburst-foundation-acceptance-v1"):
        raise ValueError("certificate binding mismatch")
    return result
