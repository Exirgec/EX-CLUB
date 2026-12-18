"""EX AUTO sandbox, Python 3 standard library only. Run directly for tests."""
import sqlite3
import unittest

class Auto:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS customer(id TEXT PRIMARY KEY, consent INTEGER NOT NULL CHECK(consent IN (0,1)));
        CREATE TABLE IF NOT EXISTS vehicle(vin TEXT PRIMARY KEY, model TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents>=0));
        CREATE TABLE IF NOT EXISTS booking(vin TEXT PRIMARY KEY REFERENCES vehicle(vin), customer TEXT NOT NULL REFERENCES customer(id));
        """)
    def customer(self, identifier, consent=False):
        with self.db:
            self.db.execute("INSERT INTO customer VALUES (?,?) ON CONFLICT(id) DO UPDATE SET consent=excluded.consent", (identifier,int(bool(consent))))
    def vehicle(self, vin, model, cents):
        with self.db:
            self.db.execute("INSERT INTO vehicle VALUES (?,?,?)",(vin,model,cents))
    def match(self, budget):
        return self.db.execute("SELECT vin,model,cents FROM vehicle WHERE cents<=? AND vin NOT IN (SELECT vin FROM booking) ORDER BY cents,vin",(budget,)).fetchall()
    def reserve(self, vin, customer):
        with self.db:
            self.db.execute("INSERT INTO booking VALUES (?,?)",(vin,customer))
    def cancel(self, vin, customer):
        with self.db:
            return self.db.execute("DELETE FROM booking WHERE vin=? AND customer=?",(vin,customer)).rowcount
    def marketing_allowed(self, customer):
        row=self.db.execute("SELECT consent FROM customer WHERE id=?",(customer,)).fetchone()
        return bool(row and row[0])

class Tests(unittest.TestCase):
    def test_flow(self):
        a=Auto()
        a.customer("demo")
        a.vehicle("DEMO-VIN","Demo EV",2500000)
        self.assertFalse(a.marketing_allowed("demo"))
        self.assertFalse(a.marketing_allowed("unknown"))
        self.assertEqual(a.match(2000000),[])
        self.assertEqual(len(a.match(3000000)),1)
        a.reserve("DEMO-VIN","demo")
        self.assertEqual(a.match(3000000),[])
        with self.assertRaises(sqlite3.IntegrityError):
            a.reserve("DEMO-VIN","demo")
        self.assertEqual(a.cancel("DEMO-VIN","other"),0)
        self.assertEqual(a.cancel("DEMO-VIN","demo"),1)
        self.assertEqual(len(a.match(3000000)),1)
        a.customer("demo",True)
        self.assertTrue(a.marketing_allowed("demo"))
        a.customer("demo",False)
        self.assertFalse(a.marketing_allowed("demo"))
        a.db.close()

if __name__ == "__main__":
    unittest.main()
