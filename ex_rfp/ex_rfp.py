"""EX RFP 0.1.0: offline, evidence-linked RFP drafts (MIT)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
import uuid
from datetime import date, datetime, timezone

VERSION = "0.1.0"
MAX_BYTES = 2_000_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS answers (
 id TEXT PRIMARY KEY, question TEXT NOT NULL, normalized TEXT NOT NULL UNIQUE,
 answer TEXT NOT NULL, source TEXT NOT NULL, source_version TEXT NOT NULL, status TEXT NOT NULL
 CHECK(status IN ('draft','approved','revoked')),
 reviewer TEXT, approved_at TEXT, expires TEXT
);
CREATE TABLE IF NOT EXISTS events (
 id TEXT PRIMARY KEY, occurred_at TEXT NOT NULL, answer_id TEXT NOT NULL,
 action TEXT NOT NULL, operator TEXT
);
"""

def now():
    return datetime.now(timezone.utc).isoformat()

def normalize(text):
    # Keep word order and qualifiers; never infer synonyms or legal equivalence.
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.translate(str.maketrans({"ي": "ی", "ك": "ک", "\u200c": " "}))
    return " ".join(text.strip().rstrip("?؟").split())

def extract(text):
    """One prompt per line; numbered/bulleted requests can be declarative."""
    result, seen = [], set()
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        prefix = re.match(r"^(?:\d+[.)-]|[-*•])\s+", line)
        question = line[prefix.end():].strip() if prefix else line
        if not (prefix or question.endswith(("?", "؟"))):
            continue
        key = normalize(question)
        if key and key not in seen:
            seen.add(key)
            result.append({"line": line_no, "question": question})
    return result

def read_text(path):
    with open(path, "rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Input exceeds 2 MB")
    return data.decode("utf-8-sig")

def local_path(path):
    p = Path(path).expanduser().resolve()
    # Data and drafts must not be placed in a Git working tree.
    if any((parent / ".git").exists() for parent in (p.parent, *p.parents)):
        raise ValueError("Use a private directory outside Git working trees")
    return p

def required(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {label}")
    return value.strip()

class Bank:
    def __init__(self, path):
        p = local_path(path)
        if not p.exists():
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        self.db = sqlite3.connect(p)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def event(self, aid, action, operator=None):
        self.db.execute("INSERT INTO events VALUES (?,?,?,?,?)",
                        (str(uuid.uuid4()), now(), aid, action, operator))

    def add(self, record):
        q = required(record.get("question"), "question")
        answer = required(record.get("answer"), "answer")
        source = required(record.get("source"), "source reference")
        source_version = required(record.get("source_version"), "source version")
        key = normalize(q)
        if not key:
            raise ValueError("Empty normalized question")
        aid = str(uuid.uuid4())
        with self.db:
            self.db.execute("INSERT INTO answers VALUES (?,?,?,?,?,?,'draft',NULL,NULL,NULL)",
                            (aid, q, key, answer, source, source_version))
            self.event(aid, "added")
        return aid

    def approve(self, aid, reviewer, expires):
        reviewer = required(reviewer, "reviewer")
        expires = date.fromisoformat(expires)
        if expires < datetime.now(timezone.utc).date():
            raise ValueError("Approval expiry must not be in the past")
        with self.db:
            result = self.db.execute(
                "UPDATE answers SET status='approved', reviewer=?, approved_at=?, expires=? "
                "WHERE id=? AND status='draft'", (reviewer, now(), expires.isoformat(), aid))
            if result.rowcount != 1:
                raise ValueError("Only an existing draft can be approved")
            self.event(aid, "approved", reviewer)

    def revoke(self, aid, reviewer):
        reviewer = required(reviewer, "reviewer")
        with self.db:
            result = self.db.execute("UPDATE answers SET status='revoked' WHERE id=? AND status!='revoked'", (aid,))
            if result.rowcount != 1:
                raise ValueError("No active answer to revoke")
            self.event(aid, "revoked", reviewer)

    def draft(self, text):
        questions = extract(text)
        if not questions:
            raise ValueError("No questions extracted; use one prompt per line")
        rows = []
        today = datetime.now(timezone.utc).date().isoformat()
        for question in questions:
            found = self.db.execute(
                "SELECT * FROM answers WHERE normalized=? AND status='approved' "
                "AND expires>=? AND reviewer IS NOT NULL AND approved_at IS NOT NULL",
                (normalize(question["question"]), today)).fetchone()
            item = {**question, "status": "NEEDS_REVIEW", "candidate": None}
            if found:
                item.update(status="CANDIDATE_REVIEW_REQUIRED",
                            candidate={k: found[k] for k in ("id","answer","source","source_version","reviewer","approved_at","expires")})
            rows.append(item)
        return {"version": VERSION, "id": str(uuid.uuid4()), "created_at": now(),
                "input_sha256": hashlib.sha256(text.encode()).hexdigest(),
                "status": "DRAFT_ONLY_NOT_AUTHORIZED_FOR_SUBMISSION",
                "questions": rows,
                "counts": {"questions": len(rows),
                           "matched": sum(row["candidate"] is not None for row in rows),
                           "unmatched": sum(row["candidate"] is None for row in rows)}}

def write_draft(path, draft):
    p = local_path(path)
    fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(draft, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="Private local SQLite file outside Git")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add")
    add.add_argument("record", help="Private JSON file containing question, answer, source, source_version")
    for cmd in ("approve", "revoke"):
        p = sub.add_parser(cmd)
        p.add_argument("id")
        p.add_argument("--reviewer", required=True)
        if cmd == "approve":
            p.add_argument("--expires", required=True, help="YYYY-MM-DD (UTC)")
    draft = sub.add_parser("draft")
    draft.add_argument("input", help="UTF-8 text or Markdown, one request per line")
    draft.add_argument("--output", required=True, help="New private JSON file outside Git")
    args = parser.parse_args(argv)
    bank = None
    try:
        bank = Bank(args.db)
        if args.command == "add":
            record = json.loads(read_text(args.record))
            if not isinstance(record, dict):
                raise ValueError("Record must be an object")
            print(json.dumps({"id": bank.add(record), "status": "draft"}))
        elif args.command == "approve":
            bank.approve(args.id, args.reviewer, args.expires)
            print(json.dumps({"id": args.id, "status": "approved"}))
        elif args.command == "revoke":
            bank.revoke(args.id, args.reviewer)
            print(json.dumps({"id": args.id, "status": "revoked"}))
        else:
            report = bank.draft(read_text(args.input))
            write_draft(args.output, report)
            print(json.dumps({"id": report["id"], "status": report["status"], **report["counts"]}))
        return 0
    except (ValueError, OSError, sqlite3.Error, TypeError):
        # No raw data, paths, database contents or exception details in logs.
        print("EX RFP operation rejected; check input, permissions, uniqueness and approval state.", file=sys.stderr)
        return 1
    finally:
        if bank:
            bank.close()

if __name__ == "__main__":
    raise SystemExit(main())
