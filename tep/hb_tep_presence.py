"""Opt-in direct APP service. No heartbeat discovery, relay or daemon startup."""
import time

from . import hb_tep as core
from .hb_tep_app import Identity, ProtocolError, decode_message, encode_message, new_request, new_response
from .hb_tep_runtime import TepEngine

SERVICE = "tep.presence.v1"


def binding(peer):
    return peer.id, peer.peer_id, bytes.fromhex(peer.pubkey)


class PresenceEngine(TepEngine):
    """The host supplies a ledger-bound handler after loading existing identity.

    The handler verifies requester membership and signs only local reachability.
    The existing receive loop has already authenticated and decrypted the packet.
    """
    presence_handler = None

    def __init__(self, *args, local_binding, **kwargs):
        # Never bootstrap a new keypair when attaching the existing APP identity.
        for key in (core.KEY_FILE, core.X25519_KEY):
            if key.is_symlink() or not key.is_file() or key.stat().st_size != 32:
                raise ValueError("existing TEP keys required")
        super().__init__(*args, **kwargs)
        if not self.app_ready or (self.node_id, self.peer_id, bytes.fromhex(self.crypto.pubkey_hex)) != local_binding:
            self.sock.close()
            raise ValueError("local ledger binding mismatch")

    def presence_exchange(self, target, request):
        node, peer_id, key = target
        peer = self.peers.find_by_peer_id(peer_id)
        if not self.app_ready or peer is None or binding(peer) != target or len(key) != 32:
            raise ValueError("APP binding unavailable")
        msg = new_request(source=self.local_identity, destination=Identity(node, peer_id),
                          service=SERVICE, payload=request, ttl_ms=1200, presence=True)
        rid = msg["request_id"]
        pending = self._pending_create(rid)
        try:
            pending["presence_target"] = target
            self._send_plain_to_peer(peer, core.PKT_APP_REQUEST, encode_message(msg, presence=True))
            if not pending["event"].wait(1.2):
                raise TimeoutError("no direct APP response")
            if "presence_result" not in pending:
                raise ValueError("wrong APP response")
            return pending["presence_result"]
        finally:
            self._pending_remove(rid)

    def _handle_authenticated_app_packet(self, parsed, peer, plain, addr):
        try:
            env = decode_message(plain, presence=True)
        except ProtocolError:
            self.stats.pkts_dropped += 1
            return
        if env.service != SERVICE:
            return super()._handle_authenticated_app_packet(parsed, peer, plain, addr)
        try:
            if parsed["version"] != core.TEP_VERSION or not self.app_ready:
                raise ValueError("bad session")
            self._validate_app_identity(env, peer)
            source = binding(peer)
            if env.msg_type == 'req' and parsed['type'] == core.PKT_APP_REQUEST:
                handler = self.presence_handler
                age = int(time.time()*1000) - env.raw['timestamp_ms']
                if handler is None or not -250 <= age <= min(1200, env.raw['ttl_ms']):
                    raise ValueError("unavailable or expired")
                self._replay.check_and_add(peer.peer_id, env.request_id)
                result = handler(source, env.raw['payload'])
                if binding(peer) != source:
                    raise ValueError("session changed")
                msg = new_response(env.raw, source=self.local_identity,
                                   destination=env.source, payload=result, presence=True)
                self._send_plain_to_peer(peer, core.PKT_APP_RESPONSE, encode_message(msg, presence=True), addr=addr)
                return
            if env.msg_type != 'res' or parsed['type'] != core.PKT_APP_RESPONSE or env.raw['status'] != 200:
                raise ValueError("direct response required")
            with self._app_pending_lock:
                pending = self._app_pending.get(env.request_id)
                if not pending or pending.get('presence_target') != source or pending['event'].is_set():
                    raise ValueError("unsolicited presence")
                pending['presence_result'] = (source, addr, env.raw['payload'])
                pending['event'].set()
        except Exception:
            # Never send exception details or pass a rejected response to legacy RPC.
            self.stats.pkts_dropped += 1
