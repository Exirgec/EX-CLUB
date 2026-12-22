"""Local command-line cashier; no network or payment capture."""
import argparse
import json
import sqlite3
import tempfile
from pathlib import Path
from pos.store import POS, seed

def main():
    p=argparse.ArgumentParser(description="EX POS synthetic sandbox")
    p.add_argument("--db",help="Disposable synthetic SQLite file outside repo")
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("demo")
    sub.add_parser("seed")
    for name,fields in (("sell",("id","pod","basket")),("refund",("id","original","basket")),
                        ("stock",("pod","sku")),("receipt",("id",)),("report",("pod",))):
        cmd=sub.add_parser(name)
        for f in fields: cmd.add_argument(f)
    a=p.parse_args()
    if a.action=="demo":
        with tempfile.TemporaryDirectory() as tmp:
            pos=POS(Path(tmp)/"demo.sqlite")
            try:
                seed(pos)
                result={"sale":pos.sell("DEMO-S1","DEMO-A",{"DEMO-SOAP":2}),
                        "refund":pos.refund("DEMO-R1","DEMO-S1",{"DEMO-SOAP":1}),
                        "stock_A":pos.stock("DEMO-A","DEMO-SOAP"),"stock_B":pos.stock("DEMO-B","DEMO-SOAP"),
                        "report":pos.report("DEMO-A")}
            finally: pos.close()
    else:
        if not a.db: p.error("--db is required except for demo")
        path=Path(a.db)
        if a.action=="seed" and path.exists(): p.error("seed needs a fresh file")
        if a.action!="seed" and not path.is_file(): p.error("seed the database first")
        pos=POS(path)
        try:
            if a.action=="seed": seed(pos); result={"seeded":True}
            elif a.action=="sell": result=pos.sell(a.id,a.pod,json.loads(a.basket))
            elif a.action=="refund": result=pos.refund(a.id,a.original,json.loads(a.basket))
            elif a.action=="stock": result={"quantity":pos.stock(a.pod,a.sku)}
            elif a.action=="receipt": result=pos.receipt(a.id)
            else: result=pos.report(a.pod)
        finally: pos.close()
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,sqlite3.IntegrityError) as exc:
        raise SystemExit(f"Rejected: {exc}")
