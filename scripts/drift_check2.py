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
        return {"__error":e.code,"__detail":e.read().decode()[:300]}
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
sch=call("GET","/v1/apps/%s/appPriceSchedules" % app)
print("schedule:", json.dumps(sch)[:600])
for p in sch.get("data",[]):
    for rel in ["manualPrices","automaticPrices"]:
        pass
pr=call("GET","/v1/apps/%s/appPriceSchedule" % app)
print("priceSchedule:", json.dumps(pr)[:400])
vid=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]["id"]
sl=call("GET","/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid)["data"][0]["attributes"]
print("loc:", {k:(str(v)[:40] if v else v) for k,v in sl.items() if k in ("keywords","description","supportUrl","marketingUrl")})
infos=call("GET","/v1/apps/%s/appInfos" % app)["data"][0]
print("appInfo cats:", {k:v for k,v in infos["attributes"].items() if "Categor" in k or k=="state"})
iloc=call("GET","/v1/appInfos/%s/appInfoLocalizations" % infos["id"])["data"][0]["attributes"]
print("iloc:", {k:(str(v)[:40] if v else v) for k,v in iloc.items() if k in ("subtitle","privacyPolicyUrl")})
