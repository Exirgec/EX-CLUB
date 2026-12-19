"""Local-first experience and skill planning extension for EX M2M.
One database per organization; trusted local operator. No network or public export of raw records.
"""
import sqlite3, json, tempfile, unittest
class Knowledge:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS experience(id TEXT PRIMARY KEY, need TEXT NOT NULL, skill TEXT NOT NULL, version TEXT NOT NULL, outcome TEXT CHECK(outcome IN ('passed','failed','untested')), evidence TEXT NOT NULL, lesson TEXT NOT NULL, share INTEGER CHECK(share IN (0,1)))""")
    def record(self,id,need,skill,version,outcome,evidence,lesson,share=False):
        if outcome in ('passed','failed') and not evidence.strip(): raise ValueError('evidence required')
        with self.db: self.db.execute("INSERT INTO experience VALUES (?,?,?,?,?,?,?,?)",(id,need,skill,version,outcome,evidence,lesson,int(share)))
    def plan(self,need):
        rows=self.db.execute("SELECT skill,version,outcome,evidence,lesson FROM experience WHERE need=? ORDER BY skill,version",(need,)).fetchall()
        failed={(r[0],r[1]) for r in rows if r[2]=='failed'}
        return {'candidates':[r for r in rows if r[2]=='passed' and (r[0],r[1]) not in failed], 'warnings':[r for r in rows if r[2]!='passed'], 'human_review_required':True}
    def share_candidates(self):
        # Review queue only: never automatically publish, even with consent.
        return self.db.execute("SELECT id FROM experience WHERE share=1 AND outcome!='untested'").fetchall()
class Tests(unittest.TestCase):
    def test_beauty(self):
        with tempfile.TemporaryDirectory() as d:
            a=Knowledge(d+'/beauty.db'); b=Knowledge(d+'/other.db')
            a.record('1','booking','local-calendar','1','passed','synthetic-test-1','reduce duplicate bookings')
            a.record('2','booking','cloud-calendar','1','failed','synthetic-test-2','privacy risk')
            a.record('3','booking','new-agent','1','untested','','needs testing')
            self.assertEqual(len(a.plan('booking')['candidates']),1)
            self.assertEqual(len(a.plan('booking')['warnings']),2)
            self.assertEqual(b.plan('booking')['candidates'],[])
            self.assertEqual(a.share_candidates(),[])
            with self.assertRaises(ValueError): a.record('4','booking','x','1','passed','','')
            a.db.close(); b.db.close()
if __name__=='__main__': unittest.main()
