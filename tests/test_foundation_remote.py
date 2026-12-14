import unittest,tempfile,ssl,threading,json
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from lib.foundation_authority import Authority
from lib.foundation_remote import dispatch,enroll_remote
from cryptography.exceptions import InvalidSignature

class RemoteTest(unittest.TestCase):
    def test_https(self):
        import subprocess,urllib.request
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=localhost","-addext","subjectAltName=DNS:localhost","-keyout",str(root/"key"),"-out",str(root/"cert")],check=True,capture_output=True)
            issuer,user=Ed25519PrivateKey.generate(),Ed25519PrivateKey.generate()
            pub=lambda k:k.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
            class Handler(BaseHTTPRequestHandler):
                def do_POST(self):
                    a=Authority(root/"db",issuer,pub(issuer),{"it":"ab"*32})
                    try:
                        data=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                        body=json.dumps(dispatch(a,self.path,data)).encode()
                        self.send_response(200)
                        self.end_headers()
                        self.wfile.write(body)
                    finally:
                        a.close()
            server=HTTPServer(("127.0.0.1",0),Handler)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(root/"cert",root/"key")
            server.socket=ctx.wrap_socket(server.socket,server_side=True)
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            original=urllib.request.build_opener
            def opener(*handlers):
                return original(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=str(root/"cert"))),*handlers)
            try:
                with patch("urllib.request.build_opener",side_effect=opener):
                    url="https://localhost:"+str(server.server_port)
                    result=enroll_remote(url,pub(issuer),user,pub(user).hex(),"ab"*32,"it")
                    self.assertEqual(result["certificate"]["subject"],pub(user).hex())
                    with self.assertRaises(InvalidSignature):
                        enroll_remote(url,pub(Ed25519PrivateKey.generate()),user,pub(user).hex(),"ab"*32,"it")
                a=Authority(root/"db",issuer,pub(issuer),{"it":"ab"*32})
                self.assertTrue(a.check(result["certificate"],bytes.fromhex(result["signature"])))
                a.close()
            finally:
                server.shutdown()
                thread.join()
                server.server_close()
