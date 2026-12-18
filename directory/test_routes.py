"""Verify every directory route and the project evidence shown on it."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from urllib.request import urlopen
from functools import partial
from build import build

with TemporaryDirectory() as tmp:
    root=Path(tmp)
    build(root)
    cards=json.loads((root/'exskills/catalog.json').read_text())
    assert len(cards)==len(set(c['slug'] for c in cards))>0
    handler=partial(SimpleHTTPRequestHandler,directory=tmp)
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        try:
            for c in cards:
                assert c['url']=='https://exir.fun/'+c['slug']
                with urlopen('http://127.0.0.1:%d/%s' % (server.server_port,c['slug']),timeout=4) as resp:
                    assert resp.status==200
                    body=resp.read().decode()
                assert all(s in body for s in (c['name'],c['source'],c['url'],c['place'],c['where']))
                assert 'Verified project use' in body
                for u in c['verified_uses']:
                    assert u['evidence'].startswith('https://') and u['project'] in body and u['evidence'] in body
                if c['slug']=='exmentor':
                    assert 'Gec Pani' in body and 'mentor.demo' in body
        finally:
            server.shutdown()
    print(len(cards),'local HTTP routes passed')
