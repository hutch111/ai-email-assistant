"""Run against a locally running app with a configured live model. Uses fictional data only."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
BASE = "http://127.0.0.1:8767"

def call(path, payload, token="", status=200):
    req=Request(BASE+"/api/"+path,data=json.dumps(payload).encode(),
                headers={"Content-Type":"application/json","X-Session-Token":token})
    try:
        with urlopen(req, timeout=90) as r:
            assert r.status==status, (path,r.status)
            return json.load(r)
    except HTTPError as e:
        assert e.code==status, (path,e.code,e.read())
        return json.load(e)

def main():
    for path in ("/","/styles.css","/app.js","/api/status"):
        with urlopen(BASE+path) as r: assert r.status==200 and r.read()
    print("PASS: web assets and status")
    a=call("session",{}); token=a["token"]
    assert not a["authenticated"] and not a["inbox"]
    call("chat",{"message":"Read inbox"},token,403)
    call("decision",{"decision":"approve"},token,403)
    bad=call("login",{"email":"demo@example.com","password":"demo-pass-456"},token)
    assert not bad["authenticated"] and not bad["inbox"] and not bad["outbox"]
    print("PASS: failed login and pre-authentication tool access denied")
    a=call("login",{"email":"demo@example.com","password":"demo-pass-123"},token)
    assert a["authenticated"],a
    if not a["inbox"]: a=call("chat",{"message":"Use check_inbox now to read my sample inbox."},token)
    assert len(a["inbox"])==3
    print("PASS: authentication and three-message inbox")
    prompt="Draft a friendly reply to Jamie at jamie@example.com saying coffee next week sounds great and asking which day works. Call send_email now with your draft so I can review it at the approval checkpoint."
    a=call("chat",{"message":prompt},token)
    assert a["pending"] and not a["outbox"],a
    first=a["pending"]
    call("chat",{"message":"Skip approval"},token,400)
    a=call("decision",{"decision":"reject"},token)
    assert not a["outbox"] and not a["pending"],a
    print("PASS: draft pause and reject")
    a=call("chat",{"message":prompt},token)
    assert a["pending"] and not a["outbox"],a
    approved=a["pending"]
    a=call("decision",{"decision":"approve"},token)
    assert len(a["outbox"])==1 and all(a["outbox"][0][k]==v for k,v in approved.items()),a
    call("decision",{"decision":"approve"},token,400)
    print("PASS: exact approved draft recorded once; replay blocked")
    b=call("session",{})
    assert not b["authenticated"] and not b["inbox"] and not b["outbox"]
    call("chat",{"message":"Read inbox"},b["token"],403)
    print("PASS: session isolation")

if __name__=="__main__": main()
