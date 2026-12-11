import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE="https://api.appstoreconnect.apple.com"
APP="6845480602"
SUB="fe6f2c0b-6711-44a6-9650-de66f0e065db"
def tok():
    n=int(time.time())
    return jwt.encode({"iss":os.environ["ASC_ISSUER_ID"],"iat":n,"exp":n+780,"aud":"appstoreconnect-v1"},
        pathlib.Path("/tmp/AuthKey.p8").read_text(),algorithm="ES256",headers={"kid":os.environ["ASC_KEY_ID"],"typ":"JWT"})
def call(m,p,b=None,quiet=False):
    d=json.dumps(b).encode() if b is not None else None
    r=urllib.request.Request(BASE+p,data=d,method=m,headers={"Authorization":"Bearer "+tok(),"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            raw=x.read().decode(); return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        detail=e.read().decode()
        if not quiet: print("HTTP",e.code,m,p,detail[:300])
        return {"__error":e.code,"__detail":detail}
app=call("GET","/v1/apps/%s" % APP, quiet=True)
if "__error" in app:
    app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrors")["data"][0]["id"]
    print("resolved via bundle ->", app)
vs=call("GET","/v1/apps/%s/appStoreVersions" % APP)
for v in vs.get("data",[]):
    a=v["attributes"]
    print("version", a["versionString"], v["id"], a["appStoreState"], a.get("createdDate"))
s=call("GET","/v1/reviewSubmissions/%s" % SUB)
print("submission", json.dumps(s.get("data",{}).get("attributes",{}) if "__error" not in s else s)[:300])
r=call("GET","/v1/reviewSubmissions/%s/items" % SUB)
for it in r.get("data",[]):
    print("item", it["attributes"].get("state"), json.dumps(it["attributes"])[:300])
rd=call("GET","/v1/appStoreVersions/ee1d009f-33e3-431e-a993-1c2b6bbc5db/appStoreReviewDetail")
print("reviewDetail", json.dumps(rd.get("data",{}) or {}, ensure_ascii=False)[:400])
