#!/usr/bin/env python3
"""Upload remaining files to an existing Zenodo draft, reconciling state each attempt."""
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://zenodo.org/api"
RECORD = sys.argv[1]
DIR = sys.argv[2]
TOKEN_FILE = os.path.expanduser("~/.hermes/secrets/zenodo.env")
TOK = [l.split("=", 1)[1].strip() for l in open(TOKEN_FILE, encoding="utf-8") if l.startswith("ZENODO_TOKEN=")][0]


def call(method, path, data=None, raw=None, ctype="application/json", tries=4, quiet=False):
    url = path if path.startswith("http") else API + path
    body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
    last = (0, "none")
    for attempt in range(1, tries + 1):
        req = urllib.request.Request(url, data=body, method=method)
        req.add_header("Authorization", f"Bearer {TOK}")
        req.add_header("Content-Type", ctype)
        try:
            with urllib.request.urlopen(req, timeout=240) as r:
                payload = r.read().decode()
                return r.status, (json.loads(payload) if payload.strip().startswith(("{", "[")) else payload)
        except urllib.error.HTTPError as e:
            body_txt = e.read().decode()[:200]
            last = (e.code, body_txt)
            if not quiet:
                print(f"   [{method} {path.split('/')[-1]}] HTTP {e.code} ({attempt}/{tries})")
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(15 * attempt)
                continue
            return last
        except Exception as e:
            last = (0, str(e)[:200])
            if not quiet:
                print(f"   [{method} {path.split('/')[-1]}] {e} ({attempt}/{tries})")
            time.sleep(15 * attempt)
    return last


def entries():
    code, fl = call("GET", f"/records/{RECORD}/draft/files", quiet=True)
    if code != 200:
        return {}
    lst = fl.get("entries", []) if isinstance(fl, dict) else fl
    return {e["key"]: e.get("status") for e in lst}


def register(name):
    code, res = call("POST", f"/records/{RECORD}/draft/files", data=[{"key": name}])
    return code in (200, 201, 202), code, res


print("before:", entries())
for name in sorted(os.listdir(DIR)):
    path = os.path.join(DIR, name)
    blob = open(path, "rb").read()
    for outer in range(1, 5):
        st = entries().get(name)
        if st == "completed":
            print(f"  = {name} ({len(blob)} B) completed")
            break
        if st is None:
            ok, code, res = register(name)
            if not ok and code not in (400,):
                print(f"  ! register {name}: {code} {res}")
                time.sleep(10 * outer)
                continue
        code, res = call("PUT", f"/records/{RECORD}/draft/files/{name}/content",
                         raw=blob, ctype="application/octet-stream")
        if code not in (200, 201, 202):
            print(f"  ! put {name}: {code}")
            time.sleep(10 * outer)
            continue
        code, res = call("POST", f"/records/{RECORD}/draft/files/{name}/commit")
        if code not in (200, 201, 202):
            print(f"  ! commit {name}: {code} {str(res)[:120]}")
            time.sleep(10 * outer)
            continue
        if entries().get(name) == "completed":
            print(f"  ✓ {name} ({len(blob)} B)")
            break
    else:
        raise SystemExit(f"gave up on {name}")

print("after:", entries())
code, res = call("POST", f"/records/{RECORD}/draft/actions/publish")
print("publish:", code)
if code in (200, 201, 202):
    print("DOI:", res.get("doi"))
    print("URL:", res.get("links", {}).get("self_html"))
else:
    print(str(res)[:500])
