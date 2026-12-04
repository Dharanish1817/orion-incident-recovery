"""SQLite research ledger with atomic approval and idempotent simulation."""
import json,sqlite3
from contextlib import contextmanager
from pathlib import Path
class Ledger:
    def __init__(self,path):
        self.path=str(path)
        with self.connect() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, payload TEXT NOT NULL, diagnosis TEXT, status TEXT NOT NULL DEFAULT 'new');
            CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,incident_id INTEGER NOT NULL,event TEXT NOT NULL,actor TEXT NOT NULL,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            """)
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10); c.row_factory=sqlite3.Row
        try:
            with c: yield c
        finally:c.close()
    def audit(self,c,i,event,actor): c.execute("INSERT INTO audit(incident_id,event,actor) VALUES(?,?,?)",(i,event,actor))
    def add(self,p):
        with self.connect() as c:
            i=c.execute("INSERT INTO incidents(payload) VALUES(?)",(json.dumps(p),)).lastrowid; self.audit(c,i,"ingested","api"); return i
    def read(self,i):
        with self.connect() as c:r=c.execute("SELECT * FROM incidents WHERE id=?",(i,)).fetchone()
        if r is None:raise KeyError(i)
        return {"id":i,"incident":json.loads(r["payload"]),"diagnosis":json.loads(r["diagnosis"]) if r["diagnosis"] else None,"status":r["status"]}
    def history(self):
        with self.connect() as c: rows=c.execute("SELECT id,payload,diagnosis FROM incidents WHERE status='simulated' ORDER BY id DESC LIMIT 100").fetchall()
        return [{"id":"incident:"+str(r["id"]),"cause":json.loads(r["diagnosis"])["cause"],"text":" ".join(json.loads(r["payload"])["logs"])} for r in rows]
    def propose(self,i,d):
        with self.connect() as c:
            status="pending_approval" if d["requires_approval"] else "no_action"
            if c.execute("UPDATE incidents SET diagnosis=?,status=? WHERE id=? AND status='new'",(json.dumps(d),status,i)).rowcount!=1:raise ValueError("Already diagnosed or not found")
            self.audit(c,i,"diagnosed","agents")
    def approve(self,i,actor,approved):
        with self.connect() as c:
            if c.execute("UPDATE incidents SET status=? WHERE id=? AND status='pending_approval'",("approved" if approved else "rejected",i)).rowcount!=1:raise ValueError("Not pending approval")
            self.audit(c,i,"approved" if approved else "rejected",actor)
    def simulate(self,i,actor):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            r=c.execute("SELECT * FROM incidents WHERE id=?",(i,)).fetchone()
            if r is None:raise KeyError(i)
            if r["status"]=="simulated":return "already_simulated"
            if r["status"]!="approved":raise ValueError("Explicit approval required")
            p=json.loads(r["payload"]); d=json.loads(r["diagnosis"])
            if p["service"]!="demo-worker" or d["proposed_action"]!="simulate_restart" or not d["verified"]:raise ValueError("Policy blocked")
            c.execute("UPDATE incidents SET status='simulated' WHERE id=?",(i,)); self.audit(c,i,"simulated_restart_recorded",actor)
            return "simulated_restart_recorded"
    def events(self,i):
        with self.connect() as c:return [dict(r) for r in c.execute("SELECT event,actor,created_at FROM audit WHERE incident_id=? ORDER BY id",(i,))]
