import json
import subprocess
import sys
import threading
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from ex_design import BRAND, ROOT, Handler, ThreadingHTTPServer, contrast, validate, css, page

class TestDesign(unittest.TestCase):
    def test_contrast(self):
        self.assertEqual(contrast("#000000","#FFFFFF"),21)
        self.assertTrue(all(v>=4.5 for v in validate().values()))
    def test_tokens(self):
        for key,val in BRAND["colors"].items():
            self.assertIn(f"--ex-{key.replace('_','-')}:{val}",css())
        self.assertEqual(BRAND["status"],"candidate")
        self.assertEqual(BRAND["colors"]["support"],"#F58220")
        self.assertEqual(BRAND["domain_colors"]["BEAUTY"],"#A45CC4")
        self.assertEqual(sum(BRAND["brand_ratio"].values()),100)
    def test_pilot(self):
        self.assertIn("EXIR.BEAUTY",page())
        self.assertIn('lang="fa" dir="rtl"',page())
        self.assertIn('lang="en" dir="ltr"',page("en"))
        self.assertEqual(len(BRAND["styles"]),15)
        self.assertEqual(len(BRAND["components"]),5)
    def test_search_escape(self):
        self.assertIn("Text field",page("en","input"))
        self.assertNotIn("<h3>Button</h3>",page("en","input"))
        self.assertIn("&lt;script&gt;",page("en","<script>"))
        self.assertNotIn("<script>",page("en","<script>"))
    def test_http(self):
        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            base=f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base+"/?lang=en") as res:
                    self.assertIn(b"EXIR.BEAUTY",res.read())
                    self.assertIn("default-src 'none'",res.headers["Content-Security-Policy"])
                with urlopen(base+"/brand.json") as res: self.assertEqual(json.load(res),BRAND)
                with urlopen(base+"/tokens.css") as res: self.assertEqual(res.read().decode(),css())
                with self.assertRaises(HTTPError) as e: urlopen(base+"/README.md")
                self.assertEqual(e.exception.code,404)
                with self.assertRaises(HTTPError) as e: urlopen(Request(base+"/",method="POST"))
                self.assertEqual(e.exception.code,405)
            finally: server.shutdown(); t.join()
    def test_mcp_process(self):
        def rpc(i,m,p=None):
            r={"jsonrpc":"2.0","id":i,"method":m}
            if p is not None:r["params"]=p
            return r
        messages=[rpc(1,"resources/list"),rpc(2,"initialize",{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"test","version":"1"}}),
                  {"jsonrpc":"2.0","method":"notifications/initialized"},rpc(3,"resources/list"),rpc(4,"resources/read",{"uri":"exdesign://brand"}),rpc(5,"resources/read",{"uri":"file:///etc/passwd"}),rpc(6,"tools/call"),rpc(7,"ping")]
        p=subprocess.run([sys.executable,str(ROOT/"ex_design.py"),"mcp"],input="\n".join(map(json.dumps,messages))+"\n",text=True,capture_output=True,check=True,timeout=10)
        rows={r["id"]:r for r in map(json.loads,p.stdout.splitlines())}
        self.assertEqual(len(rows),7)
        self.assertIn("error",rows[1])
        self.assertEqual(rows[2]["result"]["protocolVersion"],"2025-06-18")
        self.assertEqual(len(rows[3]["result"]["resources"]),3)
        self.assertEqual(json.loads(rows[4]["result"]["contents"][0]["text"]),BRAND)
        self.assertIn("error",rows[5]);self.assertIn("error",rows[6])
        self.assertEqual(rows[7]["result"],{})
        self.assertEqual(p.stderr,"")

if __name__=="__main__":unittest.main()
