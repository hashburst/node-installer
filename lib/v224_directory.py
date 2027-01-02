"""Loopback directory owned by one existing authenticated APP generation."""
import logging
from threading import Thread
from wsgiref.simple_server import make_server, WSGIRequestHandler

from lib import tep_epoch
from lib.v224_activation import check_tep, parse
import time

PUBLIC = "/api/hashburst/tep/registry"
PRIVATE = "/v1/tep/registry"


class Quiet(WSGIRequestHandler):
    def log_message(self, *args):
        pass


class Directory:
    def __init__(self, view, site):
        tep_epoch.validate_site(site)
        self.view, self.site = view, dict(site)
        self.ready = False

    def refresh(self, endpoints):
        self.ready = False
        self.view.refresh(endpoints)
        code, raw = self.view.read(PRIVATE)
        if code != 200:
            raise ValueError("no local checkpoint")
        check_tep(parse(raw), self.site, time.time())
        self.ready = True

    def __call__(self, env, start):
        path = env.get("PATH_INFO")
        status, body = "503 Service Unavailable", b'{"error":"fresh_ledger_required"}'
        if env.get("REMOTE_ADDR") != "127.0.0.1" or env.get("REQUEST_METHOD") != "GET":
            status, body = "403 Forbidden", b'{}'
        elif path not in (PUBLIC, PRIVATE):
            status, body = "404 Not Found", b'{}'
        elif self.ready:
            try:
                code, raw = self.view.read(PRIVATE)
                if code == 200:
                    data = parse(raw)
                    check_tep(data, self.site, time.time())
                    if path == PUBLIC:
                        code, raw = self.view.read(PUBLIC)
                        del data["local_address"], data["local_signature"]
                        if code != 200 or parse(raw) != data:
                            raise ValueError("public view mismatch")
                    status, body = "200 OK", raw
            except Exception:
                self.ready = False
        start(status, [("Content-Type","application/json"), ("Cache-Control","no-store"),
                       ("Content-Length",str(len(body)))])
        return [body]


def supervise(site, ledger, private_reader, read_registry, engine, identity, reach,
              sign, endpoints, stop):
    """Call from the APP owner outside its event loop. Reattach on certified turnover."""
    view = tep_epoch.attach(site, ledger, private_reader, read_registry, engine,
                            identity, reach, sign)
    handler = engine.presence_handler
    try:
        app = Directory(view, site)
        with make_server("127.0.0.1", 48009, app, handler_class=Quiet) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                while not stop.is_set():
                    try:
                        app.refresh(endpoints())
                    except Exception as exc:
                        app.ready = False
                        logging.warning("TEP refresh unavailable (%s)", type(exc).__name__)
                    stop.wait(10)
            finally:
                server.shutdown()
                worker.join()
    finally:
        if engine.presence_handler is handler:
            engine.presence_handler = None
        view.state.close()
