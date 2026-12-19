"""Local EX M2M operator CLI. No external execution or network access."""
import argparse
import json
from .queue import Queue

def main():
    p=argparse.ArgumentParser(description="EX M2M local mission manager")
    p.add_argument("--db",required=True,help="Private SQLite file")
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("register"); a.add_argument("agent")
    a=sub.add_parser("submit"); a.add_argument("id"); a.add_argument("agent"); a.add_argument("task"); a.add_argument("--dependency")
    a=sub.add_parser("claim"); a.add_argument("id"); a.add_argument("agent")
    a=sub.add_parser("finish"); a.add_argument("id"); a.add_argument("agent"); a.add_argument("result",help="JSON result")
    sub.add_parser("list")
    args=p.parse_args()
    q=Queue(args.db)
    try:
        if args.action=="register": q.register(args.agent)
        elif args.action=="submit": q.submit(args.id,args.agent,args.task,args.dependency)
        elif args.action=="claim": q.claim(args.id,args.agent)
        elif args.action=="finish": print(json.dumps(q.finish(args.id,args.agent,json.loads(args.result)),ensure_ascii=False))
        else: print(json.dumps(q.list(),ensure_ascii=False,indent=2))
    finally: q.db.close()
if __name__=="__main__": main()
