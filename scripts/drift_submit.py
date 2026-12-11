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
        return {"__error":e.code,"__detail":e.read().decode()[:900]}
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
ver=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]
print("before", ver["attributes"]["appStoreState"])
sub=call("POST","/v1/reviewSubmissions",{"data":{"type":"reviewSubmissions",
    "attributes":{"platform":"IOS"},
    "relationships":{"app":{"data":{"type":"apps","id":app}}}}})
if "__error" in sub:
    print("create submission failed", sub["__detail"]); raise SystemExit(1)
sid=sub["data"]["id"]; print("submission", sid, sub["data"]["attributes"].get("state"))
item=call("POST","/v1/reviewSubmissionItems",{"data":{"type":"reviewSubmissionItems",
    "relationships":{"reviewSubmission":{"data":{"type":"reviewSubmissions","id":sid}},
                     "appStoreVersion":{"data":{"type":"appStoreVersions","id":ver["id"]}}}}})
print("item", "__error" not in item, str(item)[:300])
fin=call("PATCH","/v1/reviewSubmissions/%s" % sid,{"data":{"type":"reviewSubmissions","id":sid,
    "attributes":{"submitted":True}}})
print("submit", "__error" not in fin, str(fin)[:500])
v2=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]["attributes"]
print("after", v2["appStoreState"], v2.get("createdDate"))
