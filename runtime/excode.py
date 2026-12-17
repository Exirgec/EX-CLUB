"""EX Code: bounded, reviewable single-file edits in an isolated checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def apply(root, request):
    if set(request) != {"path","before_sha256","content"}:
        raise ValueError("Invalid request fields")
    name=request["path"]
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_/-]+\.py",name):
        raise ValueError("Only Python source paths allowed")
    parts=name.split("/")
    if len(parts)<2 or parts[0] not in {"runtime","excode","skills","phoenix"} or any(not p for p in parts):
        raise ValueError("Path outside allowed source directories")
    root=Path(root).resolve(strict=True)
    target=root
    for part in parts:
        target=target/part
        if target.is_symlink():
            raise ValueError("Symlinks forbidden")
    if not target.is_file():
        raise ValueError("Existing source file required")
    old=target.read_bytes()
    if digest(old)!=request["before_sha256"]:
        raise ValueError("Stale source hash")
    source=request["content"]
    if not isinstance(source,str) or len(source.encode("utf-8"))>100000:
        raise ValueError("Invalid source size")
    compile(source,name,"exec")
    data=source.encode("utf-8")
    fd,tmp=tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp,target.stat().st_mode & 0o777)
        if target.read_bytes()!=old:
            raise ValueError("Concurrent modification")
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return {"path":name,"before_sha256":digest(old),"after_sha256":digest(data),"status":"applied"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",required=True)
    p.add_argument("--request",required=True)
    args=p.parse_args()
    print(json.dumps(apply(args.root,json.loads(Path(args.request).read_text(encoding="utf-8")))))

if __name__=="__main__":
    main()
