"""Local EX Fish CLI; explicit operator allowlist, no paid API."""
import argparse
import hashlib
import json
from fish.browser import read_page

def execute(url, allowed_origins, reader=read_page):
    result = reader(url, allowed_origins)
    if result["status"] is None or not 200 <= result["status"] < 300:
        raise RuntimeError("Page read failed")
    body = result["text"]
    return {"kind": "fish.read", "status": result["status"],
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "characters": len(body)}

def main():
    parser = argparse.ArgumentParser(description="EX Fish read-only smoke test")
    parser.add_argument("url")
    parser.add_argument("--allow-origin", action="append", required=True)
    args = parser.parse_args()
    print(json.dumps(execute(args.url, args.allow_origin), sort_keys=True))

if __name__ == "__main__":
    main()
