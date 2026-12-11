import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE="https://api.appstoreconnect.apple.com"
def tok():
    n=int(time.time())
    return jwt.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":n,"exp":n+780,"aud":"appstoreconnect-v1"},
        pathlib.Path("/tmp/AuthKey.p8").read_text(),algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
def call(m,p,b=None):
    d=json.dumps(b).encode() if b is not None else None
    r=urllib.request.Request(BASE+p,data=d,method=m,headers={"Authorization":"Bearer "+tok(),"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            raw=x.read().decode(); return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        return {"__error":e.code,"__detail":e.read().decode()[:400]}
for name,bid in [("FieldNotes","com.lixing.compileerrors"),("Drift","com.lixing.compileerrorsdrift")]:
    app=call("GET","/v1/apps?filter[bundleId]=%s" % bid)["data"][0]["id"]
    print("==",name,app)
    gs=call("GET","/v1/apps/%s/betaGroups" % app).get("data",[])
    for g in gs:
        print(" group", g["id"], g["attributes"]["name"], g["attributes"]["isInternalGroup"])
        ts=call("GET","/v1/betaGroups/%s/betaTesters" % g["id"]).get("data",[])
        for t in ts:
            a=t["attributes"]
            print("  tester", a.get("email"), a.get("firstName"), "state:", a.get("state"), "inviteType:", a.get("inviteType"))
    bt=call("GET","/v1/apps/%s/betaTesters" % app).get("data",[])
    print(" app-level testers", len(bt))
