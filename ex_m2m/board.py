"""Local EX M2M project workspace over the existing mission queue.
A trusted human operator records progress. No network or external execution.
"""
import hashlib
import json
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from .queue import Queue

STATES = ("ready", "running", "blocked", "review", "done")
ROUTES = {
    "timeout": "Continuity / EX Pilot",
    "connection": "EX API / connectivity",
    "evidence": "Evidence / Gogoli",
    "quality": "Independent review",
    "approval": "Governance / authority",
    "other": "Responsible owner / triage",
}
def utc():
    return datetime.now(timezone.utc)
def stamp(value):
    if value.tzinfo is None:
        raise ValueError("Timezone required")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")
def date(value):
    return datetime.fromisoformat(value)
def clean(value, field, limit=240):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f"Invalid {field}")
    return value.strip()

class Board:
    def __init__(self, path, evidence, clock=utc):
        self.q = Queue(path)
        self.db = self.q.db
        self.db.row_factory = __import__("sqlite3").Row
        self.evidence = Path(evidence).resolve(strict=True)
        if not self.evidence.is_dir():
            raise ValueError("Evidence folder required")
        self.clock = clock
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS m2m_details(
          id TEXT PRIMARY KEY REFERENCES missions(id),
          project TEXT NOT NULL, priority TEXT NOT NULL,
          due TEXT, updated TEXT NOT NULL, reason TEXT, next_skill TEXT,
          evidence_path TEXT, evidence_hash TEXT
        );
        """)
    def close(self):
        self.db.close()
    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
    def log(self, key, event, now):
        self.db.execute("INSERT INTO audit(mission,event,at) VALUES (?,?,?)", (key,event,now))
    def row(self, key):
        r = self.db.execute("""SELECT m.id,m.agent AS owner,m.task,m.dependency,m.status,
            d.project,d.priority,d.due,d.updated,d.reason,d.next_skill,d.evidence_path,d.evidence_hash
            FROM missions m JOIN m2m_details d USING(id) WHERE m.id=?""",(key,)).fetchone()
        if r is None:
            raise ValueError("Unknown managed mission")
        return dict(r)
    def create(self, *, project, job, title, owner, priority="normal", due=None, dependency=None):
        project,job,title,owner = [clean(a,b) for a,b in zip((project,job,title,owner),("project","job key","title","owner"))]
        if ":" in project or ":" in job:
            raise ValueError("Project and job key may not contain ':'")
        if priority not in ("urgent","high","normal","low"):
            raise ValueError("Invalid priority")
        if due:
            due = stamp(date(due))
        else:
            due = None
        key = project + ":" + job
        dependency = dependency or None
        now = stamp(self.clock())
        with self.tx():
            existing = self.db.execute("SELECT 1 FROM missions WHERE id=?",(key,)).fetchone()
            if existing:
                old = self.row(key)
                expected = (title,owner,priority,due,dependency)
                actual = tuple(old[k] for k in ("task","owner","priority","due","dependency"))
                if actual != expected:
                    raise ValueError("Job key already exists with different scope")
                return old
            if dependency:
                self.row(dependency)
            self.db.execute("INSERT OR IGNORE INTO agents(id) VALUES (?)",(owner,))
            self.db.execute("INSERT INTO missions(id,agent,task,dependency) VALUES (?,?,?,?)",
                            (key,owner,title,dependency))
            self.db.execute("INSERT INTO m2m_details(id,project,priority,due,updated) VALUES (?,?,?,?,?)",
                            (key,project,priority,due,now))
            self.log(key,"created",now)
            return self.row(key)
    def _set(self, key, status, time, reason=None, skill=None):
        self.db.execute("UPDATE missions SET status=? WHERE id=?",(status,key))
        self.db.execute("UPDATE m2m_details SET updated=?,reason=?,next_skill=? WHERE id=?",
                        (time,reason,skill,key))
        self.log(key,status + ((":"+reason) if reason else ""),time)
    def tick(self):
        """Mechanical 60-minute inactivity trigger; never executes outside actions."""
        now = stamp(self.clock())
        cutoff = stamp(self.clock()-timedelta(minutes=60))
        with self.tx():
            rows=self.db.execute("""SELECT m.id FROM missions m JOIN m2m_details d USING(id)
                   WHERE m.status='running' AND d.updated<=?""",(cutoff,)).fetchall()
            for r in rows:
                self._set(r["id"],"blocked",now,"timeout",ROUTES["timeout"])
        return len(rows)
    def _artifact(self, rel):
        rel = clean(rel,"evidence file",500)
        p=Path(rel)
        if p.is_absolute():
            raise ValueError("Evidence path must be relative")
        resolved=(self.evidence/p).resolve(strict=True)
        if not resolved.is_relative_to(self.evidence) or not resolved.is_file():
            raise ValueError("Evidence must be a file within evidence folder")
        if not 0 < resolved.stat().st_size <= 20*1024*1024:
            raise ValueError("Evidence file is empty or exceeds 20 MB")
        return rel, hashlib.sha256(resolved.read_bytes()).hexdigest()
    def action(self, key, action, *, reason=None, evidence=None):
        self.tick()
        now = stamp(self.clock())
        with self.tx():
            r=self.row(key)
            status=r["status"]
            if action in ("start","resume"):
                if status != ("ready" if action=="start" else "blocked"):
                    raise ValueError("Cannot start or resume from current state")
                if r["dependency"] and self.row(r["dependency"])["status"]!="done":
                    raise ValueError("Dependency has not finished")
                self._set(key,"running",now)
            elif action=="heartbeat" and status=="running":
                self.db.execute("UPDATE m2m_details SET updated=? WHERE id=?",(now,key))
                self.log(key,"heartbeat",now)
            elif action=="block" and status in ("running","ready","review"):
                if reason not in ROUTES:
                    raise ValueError("Choose a known blocker")
                self._set(key,"blocked",now,reason,ROUTES[reason])
            elif action=="submit_evidence" and status=="running":
                rel,digest=self._artifact(evidence)
                self.db.execute("UPDATE m2m_details SET evidence_path=?,evidence_hash=? WHERE id=?",
                                (rel,digest,key))
                self._set(key,"review",now)
            elif action=="verify_local" and status=="review":
                rel,digest=self._artifact(r["evidence_path"])
                if digest!=r["evidence_hash"]:
                    raise ValueError("Evidence changed; block and submit revised evidence")
                payload={"scope":"operator-confirmed local artifact, not independent audit or production approval",
                         "file":rel,"sha256":digest}
                self.db.execute("UPDATE missions SET receipt=? WHERE id=?",(json.dumps(payload),key))
                self._set(key,"done",now)
            else:
                raise ValueError("Action is not allowed in current state")
            return self.row(key)
    def snapshot(self):
        self.tick()
        ids=self.db.execute("SELECT id FROM m2m_details ORDER BY updated DESC,id").fetchall()
        rows=[self.row(r["id"]) for r in ids]
        for r in rows:
            r["overdue"]=bool(r["due"] and date(r["due"])<self.clock() and r["status"]!="done")
            r["dependency_wait"]=bool(r["dependency"] and self.row(r["dependency"])["status"]!="done")
        events=[dict(r) for r in self.db.execute("""SELECT a.mission,a.event,a.at FROM audit a
                   JOIN m2m_details d ON d.id=a.mission ORDER BY a.seq DESC LIMIT 100""")]
        # Legacy/import receipts are not interpreted as project completions.
        return {"missions":rows,"audit":events,"mode":"trusted local operator; no remote execution"}
