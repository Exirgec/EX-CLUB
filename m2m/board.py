"""EX M2M: local project board, standard library only."""
import sqlite3

class Board:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS tasks(
          id TEXT PRIMARY KEY, title TEXT NOT NULL, owner TEXT NOT NULL,
          state TEXT NOT NULL DEFAULT 'pending', evidence TEXT);
        CREATE TABLE IF NOT EXISTS dependencies(
          task TEXT REFERENCES tasks(id), prerequisite TEXT REFERENCES tasks(id),
          PRIMARY KEY(task, prerequisite), CHECK(task != prerequisite));
        """)
    def add(self, key, title, owner):
        with self.db:
            self.db.execute("INSERT INTO tasks(id,title,owner) VALUES(?,?,?)",(key,title,owner))
    def depend(self, key, prerequisite):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            state = self.db.execute("SELECT state FROM tasks WHERE id=?",(key,)).fetchone()
            if state != ("pending",):
                raise ValueError("Only pending tasks accept dependencies")
            cycle = self.db.execute("""WITH RECURSIVE chain(id) AS (
                SELECT ? UNION SELECT d.prerequisite FROM dependencies d JOIN chain c ON d.task=c.id)
                SELECT 1 FROM chain WHERE id=?""",(prerequisite,key)).fetchone()
            if cycle:
                raise ValueError("Dependency cycle")
            self.db.execute("INSERT INTO dependencies VALUES(?,?)",(key,prerequisite))
    def start(self, key):
        with self.db:
            return self.db.execute("""UPDATE tasks SET state='running' WHERE id=? AND state='pending'
            AND NOT EXISTS(SELECT 1 FROM dependencies d JOIN tasks t ON t.id=d.prerequisite
            WHERE d.task=? AND t.state!='done')""",(key,key)).rowcount == 1
    def finish(self, key, evidence):
        if not isinstance(evidence,str) or not evidence.strip():
            raise ValueError("Evidence required")
        with self.db:
            return self.db.execute("UPDATE tasks SET state='done',evidence=? WHERE id=? AND state='running'",(evidence,key)).rowcount == 1
    def tasks(self):
        return self.db.execute("SELECT id,title,owner,state,evidence FROM tasks ORDER BY id").fetchall()
    def close(self):
        self.db.close()
