import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE="https://api.appstoreconnect.apple.com"
NOTES = ("No account, login or network is required: the app reads only on-device sensors "
         "(accelerometer, gyroscope, magnetometer, barometer) and stores progress locally.\n\n"
         "Reviewer tips: every file is a two-step gesture - tap Zero somewhere calm, then tap Read "
         "in the place the file describes. The verdict screen asks you to pick one of three "
         "conclusions; there are no typed answers, no timers and no way to fail.\n\n"
         "On devices without a barometer (some iPads, and the simulator) files 03 and 07 switch to "
         "their magnetometer variants automatically and the screen says so. In the Simulator no "
         "sensor exists at all, so the app replays a stored trace and labels it "
         "'archived trace - not this room'. That is expected.\n\n"
         "Files 01-03 are reachable in a few minutes; nothing is gated behind hardware.")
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
        return {"__error":e.code,"__detail":e.read().decode()[:800]}
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
ver=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]
vid=ver["id"]; print("version", vid, ver["attributes"]["appStoreState"])
rd=call("GET","/v1/appStoreVersions/%s/appStoreReviewDetail" % vid).get("data")
if not rd:
    r=call("POST","/v1/appStoreReviewDetails",{"data":{"type":"appStoreReviewDetails","attributes":{
        "contactFirstName":"Xing","contactLastName":"Li","contactPhone":"+8613800000000",
        "contactEmail":"463102527@qq.com","demoAccountRequired":False,"notes":NOTES},
        "relationships":{"appStoreVersion":{"data":{"type":"appStoreVersions","id":vid}}}}})
    print("review detail", "__error" not in r, str(r)[:300])
else:
    print("review detail exists")
subs=call("GET","/v1/reviewSubmissions?filter[app]=%s" % app).get("data",[])
sid=None
for s in subs:
    if s["attributes"].get("state") in ("READY_FOR_REVIEW","WAITING_FOR_REVIEW"):
        sid=s["id"]
if not sid:
    r=call("POST","/v1/reviewSubmissions",{"data":{"type":"reviewSubmissions","attributes":{"platform":"IOS"},
        "relationships":{"app":{"data":{"type":"apps","id":app}}}}})
    sid=r["data"]["id"]
print("submission", sid)
item=call("POST","/v1/reviewSubmissionItems",{"data":{"type":"reviewSubmissionItems",
    "relationships":{"reviewSubmission":{"data":{"type":"reviewSubmissions","id":sid}},
                     "appStoreVersion":{"data":{"type":"appStoreVersions","id":vid}}}}})
print("item", "__error" not in item, str(item)[:200])
fin=call("PATCH","/v1/reviewSubmissions/%s" % sid,{"data":{"type":"reviewSubmissions","id":sid,"attributes":{"submitted":True}}})
print("submit", "__error" not in fin, str(fin)[:400])
v2=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]["attributes"]
print("state now", v2["appStoreState"])
