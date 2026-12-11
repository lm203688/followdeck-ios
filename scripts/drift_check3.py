import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE="https://api.appstoreconnect.apple.com"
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
        d=e.read().decode()
        if not quiet: print("HTTP",e.code,m,p,d[:300].replace("\n"," "))
        return {"__error":e.code,"__detail":d}
app=call("GET","/v1/apps?filter[bundleId]=com.lixing.compileerrorsdrift")["data"][0]["id"]
pr=call("GET","/v1/apps/%s/appPriceSchedule?include=manualPrices" % app)
for inc in pr.get("included",[]):
    print("price item", inc["type"], json.dumps(inc.get("attributes",{}))[:120])
pp=call("GET","/v1/appPriceSchedules/%s/manualPrices?include=appPricePoint" % app)
print("manualPrices count", len(pp.get("data",[])))
for inc in pp.get("included",[]):
    a=inc.get("attributes",{})
    print("point", inc["type"], a.get("customerPrice"), a.get("proceeds"))
info=call("GET","/v1/apps/%s/appInfos?include=primaryCategory,secondaryCategory" % app)
print("info", json.dumps(info["data"][0].get("relationships",{}))[:200])
for inc in info.get("included",[]):
    print("cat", inc["id"], inc["attributes"].get("platforms"))
vid=call("GET","/v1/apps/%s/appStoreVersions" % app)["data"][0]
print("version state", vid["attributes"]["appStoreState"], "copyright", vid["attributes"].get("copyright"))
loc=call("GET","/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid["id"])["data"][0]["attributes"]
print("desc chars", len(loc.get("description") or ""), "support", loc.get("supportUrl"))
sets=call("GET","/v1/appStoreVersionLocalizations/%s/appScreenshotSets" % call("GET","/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid["id"])["data"][0]["id"])
for s in sets.get("data",[]):
    print("shotset", s["attributes"]["screenshotDisplayType"], s["attributes"].get("appScreenshotsCount"))
bs=call("GET","/v1/apps/%s/builds?limit=3" % app)
for b in bs.get("data",[]):
    print("build", b["attributes"]["version"], b["attributes"]["processingState"])
avail=call("GET","/v1/apps/%s/appAvailabilityV2" % app, quiet=True)
print("availability", json.dumps(avail)[:200])
priv=call("GET","/v1/apps/%s/appPrivacyDetails" % app, quiet=True)
print("privacy", json.dumps(priv)[:200])
