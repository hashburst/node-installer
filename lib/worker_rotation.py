"""Persistent rotation state machine; external pool actions are not performed here."""
import sqlite3, secrets

class Rotation:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS rotations (id TEXT PRIMARY KEY, worker TEXT NOT NULL, old_alias TEXT NOT NULL, new_alias TEXT NOT NULL, state TEXT NOT NULL, evidence TEXT)")
        self.db.execute("CREATE UNIQUE INDEX IF NOT EXISTS active_worker ON rotations(worker) WHERE state NOT IN ('complete','aborted')")
        self.db.commit()
    def stage(self,worker,old_alias,new_alias):
        if not all(isinstance(v,str) and v for v in (worker,old_alias,new_alias)) or old_alias==new_alias:
            raise ValueError("invalid rotation")
        rid=secrets.token_hex(16)
        with self.db:
            self.db.execute("INSERT INTO rotations VALUES (?,?,?,?,?,NULL)",(rid,worker,old_alias,new_alias,"staged"))
        return rid
    def advance(self,rid,expected,evidence):
        transitions={"staged":"acknowledged","acknowledged":"accounted","accounted":"complete"}
        if expected not in transitions or not isinstance(evidence,str) or len(evidence)!=64:
            raise ValueError("invalid transition or evidence digest")
        bytes.fromhex(evidence)
        with self.db:
            if self.db.execute("UPDATE rotations SET state=?,evidence=? WHERE id=? AND state=?",(transitions[expected],evidence,rid,expected)).rowcount!=1:
                raise ValueError("state mismatch")
        return transitions[expected]
    def close(self):
        self.db.close()
