"""EX API | EXIR-GEC-GATEWAY installation check. Run locally on a trusted host.
Set GEC_APP_CLIENT_ID and GEC_APP_KEY_FILE (private PEM outside checkout,
owner-only). python3 exapi/gec_gateway.py uses Python 3 and OpenSSL.
Private GitHub App, only Exirgec/EX-CLUB, Contents read, no webhook.
Never distribute an app key to workers. This checks the app, not agent identity.
"""
import base64
import hashlib
import json
import os
import stat
import subprocess
import time
import urllib.request

REPO = '/repos/Exirgec/EX-CLUB'
MISSION = '/contents/missions/EXIR-RELAY-001/mission.json?ref=ex-phoenix'
BLOB = '7d16abf5b0a1349373b06a2299e8f6b12f657b3b'


def encode(value):
    return base64.urlsafe_b64encode(value).rstrip(b'=')


def jwt():
    key = os.environ['GEC_APP_KEY_FILE']
    info = os.lstat(key)
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError('Use an owner-only key file')
    now = int(time.time())
    data = {'iss': os.environ['GEC_APP_CLIENT_ID'], 'iat': now-60, 'exp': now+480}
    signing = encode(b'{"alg":"RS256","typ":"JWT"}') + b'.' + encode(json.dumps(data).encode())
    sig = subprocess.run(['openssl','dgst','-sha256','-sign',key,'-passin','pass:'],
                         input=signing, check=True, capture_output=True, timeout=8)
    return (signing + b'.' + encode(sig.stdout)).decode()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError('Redirect denied')


def api(path, auth, payload=None, method=None):
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request('https://api.github.com'+path, data=body, method=method,
        headers={'Authorization':'Bearer '+auth, 'Content-Type':'application/json',
                 'Accept':'application/vnd.github+json', 'User-Agent':'EX-CLUB-readiness'})
    with urllib.request.build_opener(NoRedirect).open(req, timeout=15) as response:
        return json.loads(response.read(200000)) if response.status != 204 else None


def check(call=api):
    app = jwt()
    inst = call(REPO+'/installation', app)
    if (inst['account']['id'] != 182644410 or inst['repository_selection'] != 'selected'
            or inst.get('suspended_at') or inst['app_slug'] != 'exir-gec-gateway'):
        raise ValueError('Unexpected installation')
    allowed = {'metadata':'read','contents':'read'}
    if any(allowed.get(k) != v for k,v in inst['permissions'].items()):
        raise ValueError('Excess installation permissions')
    token = call('/app/installations/%d/access_tokens' % inst['id'], app,
                 {'repository_ids':[1499393399], 'permissions':{'contents':'read'}})['token']
    try:
        repos = call('/installation/repositories',token)
        if repos['total_count'] != 1 or repos['repositories'][0]['id'] != 1499393399:
            raise ValueError('Unexpected token scope')
        obj = call(REPO+MISSION,token)
        raw = base64.b64decode(obj['content'])
        if obj['sha'] != BLOB or hashlib.sha1(b'blob %d\0'%len(raw)+raw).hexdigest() != BLOB:
            raise ValueError('Mission changed, review required')
        return {'app_read':True,'mission_sha256':hashlib.sha256(raw).hexdigest(),
                'independent_worker_verified':False}
    finally:
        call('/installation/token',token,method='DELETE')


if __name__ == '__main__':
    try:
        print(json.dumps(check()))
    except Exception as error:
        raise SystemExit('BLOCKED: '+type(error).__name__) from None
