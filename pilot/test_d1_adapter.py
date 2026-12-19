import unittest
from d1_adapter import put_receipt

class FakeDB:
    def __init__(self): self.rows={}
    def prepare(self, sql): return Statement(self,sql)
class Statement:
    def __init__(self,db,sql): self.db,self.sql=db,sql
    def bind(self,*args): self.args=args; return self
    async def run(self): self.db.rows.setdefault(self.args[0],self.args[2])
    async def first(self,column): return self.db.rows.get(self.args[0])
class D1Tests(unittest.IsolatedAsyncioTestCase):
    async def test_replay_and_conflict(self):
        db=FakeDB()
        a=await put_receipt(db,"job",{"status":"HOLD"})
        self.assertEqual(a,await put_receipt(db,"job",{"status":"HOLD"}))
        with self.assertRaises(ValueError):
            await put_receipt(db,"job",{"status":"READY"})
