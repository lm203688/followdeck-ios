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
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
vid=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]["id"]
b=call("GET","/v1/apps/%s/builds?limit=1" % app)["data"][0]
print("build", b["id"], b["attributes"]["version"], b["attributes"]["processingState"])
r=call("PATCH","/v1/appStoreVersions/%s/relationships/build" % vid, {"data":{"type":"builds","id":b["id"]}})
print("attach", "__error" not in r, str(r)[:200])
v=call("GET","/v1/appStoreVersions/%s?include=build" % vid)
print("version", v["data"]["attributes"]["appStoreState"], "build:", [i["id"] for i in v.get("included",[]) if i["type"]=="builds"])
