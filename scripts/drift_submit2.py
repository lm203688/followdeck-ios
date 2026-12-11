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
        return {"__error":e.code,"__detail":e.read().decode()}
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
subs=call("GET","/v1/reviewSubmissions?filter[app]=%s" % app)
for s in subs.get("data",[]):
    print("sub", s["id"], s["attributes"].get("state"))
    # drop unfinished drafts later
ver=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]
print("version", ver["id"], ver["attributes"]["appStoreState"])
r=call("POST","/v1/reviewSubmissionItems",{"data":{"type":"reviewSubmissionItems",
    "relationships":{"reviewSubmission":{"data":{"type":"reviewSubmissions","id":"797e07e3-0be9-40fc-8eaa-f6882c41ea36"}},
                     "appStoreVersion":{"data":{"type":"appStoreVersions","id":ver["id"]}}}}})
print("FULL ITEM RESP:", json.dumps(r, ensure_ascii=False)[:2500] if "__error" in r else json.dumps(r)[:300])
# check review detail / notes presence
rd=call("GET","/v1/appStoreVersions/%s/appStoreReviewDetail" % ver["id"])
print("reviewDetail", json.dumps(rd)[:400])
