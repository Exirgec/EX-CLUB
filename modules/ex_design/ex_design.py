"""EX DESIGN — local, read-only brand book and MCP stdio pilot."""
import argparse
import html
import json
import re
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, urlencode

ROOT = Path(__file__).resolve().parent
BRAND = json.loads((ROOT / "brand.json").read_text(encoding="utf-8"))
VERSION = BRAND["version"]

def contrast(a, b):
    def lum(s):
        v = [int(s[i:i+2],16)/255 for i in (1,3,5)]
        v = [x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in v]
        return sum(x*y for x,y in zip(v,(.2126,.7152,.0722)))
    x,y = sorted((lum(a),lum(b)))
    return (y+.05)/(x+.05)

def validate():
    c = BRAND["colors"]
    if not all(re.fullmatch(r"#[0-9A-Fa-f]{6}", v) for v in c.values()):
        raise ValueError("Invalid color")
    pairs = [("primary_text","primary"),("support_text","support"),("ink","surface"),("muted","canvas"),("focus","surface")]
    results = {f"{a}/{b}": round(contrast(c[a],c[b]),2) for a,b in pairs}
    if any(v < 4.5 for v in results.values()):
        raise ValueError(results)
    return results

def css():
    validate()
    variables = [f"--ex-{k.replace('_','-')}:{v}" for k,v in BRAND["colors"].items()]
    variables += [f"--ex-space-{k}:{v}px" for k,v in BRAND["space"].items()]
    variables += [f"--ex-radius-{k}:{v}px" for k,v in BRAND["radius"].items()]
    variables += [f"--ex-font:{BRAND['font']['body']}",f"--ex-size:{BRAND['font']['size']}px"]
    return ":root{"+ ";".join(variables)+"}\n"+(ROOT/"ui.css").read_text(encoding="utf-8")

def page(lang="fa", query=""):
    en = lang == "en"
    def tr(fa, eng): return eng if en else fa
    esc = html.escape
    cards = []
    for k,v in BRAND["colors"].items():
        cards.append(f'<article class="swatch"><div style="background:{v}"></div><strong>{esc(k)}</strong><code>{v}</code></article>')
    samples = {
      "button":f'<form method="get"><input type="hidden" name="lang" value="{lang}"><button name="q" value="card" type="submit">{tr("مشاهده نمونه کارت","View card sample")}</button> <button disabled>{tr("غیرفعال","Disabled")}</button></form>',
      "input":f'<label for="sample">{tr("نام نمونه","Sample name")}</label><input id="sample" aria-describedby="help" placeholder="EXIR"><small id="help">{tr("اطلاعات آزمایشی","Demo only")}</small>',
      "card":f'<article class="mini"><h3>EXIR.BEAUTY</h3><p>{tr("نمونه هویت محصول","Product identity sample")}</p></article>',
      "status":f'<span class="status">{tr("در انتظار تأیید","Pending approval")}</span>',
      "disclosure":f'<details><summary>{tr("راهنمای استفاده","Usage guide")}</summary><p>{tr("این نمونه هیچ داده‌ای ذخیره نمی‌کند.","This sample stores no data.")}</p></details>'
    }
    components = ''.join(f'<article class="panel"><h3>{esc(c["en"] if en else c["fa"])}</h3><p lang="en" dir="ltr">{esc(c["rule"])}</p><div class="sample">{samples[c["id"]]}</div></article>' for c in BRAND["components"] if query.casefold() in (c["id"]+" "+c["en"]+" "+c["fa"]+" "+c["rule"]).casefold())
    styles = ''.join(f'<li>{esc(s)}</li>' for s in BRAND["styles"] if query.casefold() in s.casefold())
    toggle = urlencode({"lang":"fa" if en else "en","q":query})
    return f"""<!doctype html><html lang="{lang}" dir="{'ltr' if en else 'rtl'}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EX DESIGN | EXIR.BEAUTY</title><link rel="stylesheet" href="/tokens.css"></head><body>
<a class="skip" href="#main">{tr("رفتن به محتوا","Skip to content")}</a>
<header><div><strong>EX DESIGN</strong><small>EXIR / BEAUTY</small></div><a href="/?{esc(toggle)}">{tr("English","فارسی")}</a></header>
<main id="main"><section class="hero"><span class="status">{tr("نسخه پیشنهادی","Candidate")} {VERSION}</span><h1>{tr("برندبوک دیجیتال اکسیر","The EXIR digital brand book")}</h1><p>{tr("نمونه آزمایشی اکسیر بیوتی؛ استانداردهای بصری قابل استفاده مجدد.","EXIR.BEAUTY pilot — reusable visual standards.")}</p><a class="download" href="/brand.json" download>{tr("دریافت توکن‌ها","Download tokens")}</a></section>
<nav aria-label="{tr("بخش‌ها","Sections")}"><a href="#colors">{tr("رنگ‌ها","Colors")}</a><a href="#components">{tr("اجزا","Components")}</a><a href="#styles">{tr("سبک‌ها","Styles")}</a></nav>
<section id="colors"><h2>{tr("پالت برند","Brand palette")}</h2><p>{tr("۶۰٪ بنفش، ۳۰٪ سفید و ۱۰٪ نارنجی (حمایت از زنان). رنگ BEAUTY برای تأکید بصری است؛ رنگ متن با کنتراست مناسب انتخاب می‌شود.","60% purple, 30% white and 10% orange (support for women). BEAUTY purple is a visual accent; use contrast-safe text.")}</p><div class="grid">{''.join(cards)}</div></section>
<section id="components"><h2>{tr("کتابخانه اجزا","Component library")}</h2><form method="get"><input type="hidden" name="lang" value="{lang}"><label for="q">{tr("جست‌وجوی اجزا و سبک‌ها","Search components and styles")}</label><div class="search"><input id="q" name="q" value="{esc(query,quote=True)}" maxlength="80"><button>{tr("جست‌وجو","Search")}</button></div></form><div class="grid">{components or tr("نتیجه‌ای یافت نشد.","No matches.")}</div></section>
<section id="styles"><h2>{tr("سبک‌های طراحی زیبایی","Beauty design styles")}</h2><ul lang="en" dir="ltr" class="styles">{styles or '<li>No matches.</li>'}</ul></section>
<footer>{tr("فقط برای آزمون؛ بدون ذخیره داده، بدون انتشار تولیدی.","Sandbox only; no stored data or production release.")}</footer></main></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        u = urlsplit(self.path)
        q = parse_qs(u.query)
        lang = "en" if q.get("lang",["fa"])[0] == "en" else "fa"
        routes = {"/":("text/html", lambda:page(lang,q.get("q",[""])[0][:80])),
                  "/brand.json":("application/json",lambda:json.dumps(BRAND,ensure_ascii=False)),
                  "/tokens.css":("text/css",css),
                  "/health":("application/json",lambda:json.dumps({"status":"sandbox","version":VERSION}))}
        if u.path not in routes:
            self.send_error(404); return
        typ,fn = routes[u.path]; data = fn().encode()
        self.send_response(200)
        self.send_header("Content-Type",typ+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self' 'unsafe-inline'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(data)
    def do_POST(self): self.send_error(405)

RESOURCES = {
    "exdesign://brand":("EXIR brand tokens","application/json",lambda:json.dumps(BRAND,ensure_ascii=False)),
    "exdesign://css":("EXIR CSS variables","text/css",css),
    "exdesign://guidelines":("Brand guidelines","text/markdown",lambda:(ROOT/"README.md").read_text(encoding="utf-8"))
}

def error(i, code, message):
    return {"jsonrpc":"2.0","id":i,"error":{"code":code,"message":message}}

def mcp():
    phase = "new"
    for line in sys.stdin:
        try: req=json.loads(line)
        except ValueError:
            print(json.dumps(error(None,-32700,"Parse error")),flush=True); continue
        if not isinstance(req,dict) or req.get("jsonrpc")!="2.0" or not isinstance(req.get("method"),str):
            print(json.dumps(error(None,-32600,"Invalid request")),flush=True); continue
        method=req["method"]; i=req.get("id"); p=req.get("params",{})
        if "id" not in req:
            if method=="notifications/initialized" and phase=="initializing": phase="ready"
            continue
        if method=="initialize" and phase=="new":
            phase="initializing"
            result={"protocolVersion":"2025-06-18","capabilities":{"resources":{}},"serverInfo":{"name":"ex-design","version":VERSION}}
        elif method=="ping": result={}
        elif phase!="ready":
            print(json.dumps(error(i,-32000,"Not initialized")),flush=True); continue
        elif method=="resources/list":
            result={"resources":[{"uri":u,"name":v[0],"mimeType":v[1]} for u,v in RESOURCES.items()]}
        elif method=="resources/read" and isinstance(p,dict) and isinstance(p.get("uri"),str) and p["uri"] in RESOURCES:
            u=p["uri"]; _,typ,fn=RESOURCES[u]; result={"contents":[{"uri":u,"mimeType":typ,"text":fn()}]}
        elif method=="resources/read":
            print(json.dumps(error(i,-32602,"Unknown resource")),flush=True); continue
        else:
            print(json.dumps(error(i,-32601,"Method not found")),flush=True); continue
        print(json.dumps({"jsonrpc":"2.0","id":i,"result":result},ensure_ascii=False),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["serve","mcp","validate"])
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    validate()
    if args.mode=="mcp": mcp()
    elif args.mode=="validate": print(json.dumps(validate()))
    else:
        with ThreadingHTTPServer(("127.0.0.1",args.port),Handler) as server:
            print(f"EX DESIGN sandbox: http://127.0.0.1:{server.server_port}",flush=True)
            server.serve_forever()
