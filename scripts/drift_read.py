"""Read-only: what exists on the Drift app record right now."""
import json, os, pathlib, time, urllib.error, urllib.request
import jwt

BASE = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.lixing.compileerrorsdrift"

def tok():
    n = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 780,
                       "aud": "appstoreconnect-v1"},
                      pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})

def get(path, show=1200):
    req = urllib.request.Request(BASE + path, headers={"Authorization": "Bearer " + tok()})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, path, e.read().decode()[:show])
        return None

apps = get("/v1/apps?filter[bundleId]=%s" % BUNDLE)
app = apps["data"][0]
print("APP", app["id"], json.dumps(app["attributes"]))
print("APP-ATTRS", json.dumps(app["attributes"], ensure_ascii=False)[:800])

vers = get("/v1/apps/%s/appStoreVersions" % app["id"])
for v in (vers or {}).get("data", []):
    a = v["attributes"]
    print("VERSION", v["id"], a.get("versionString"), a.get("appStoreState"),
          "copyright=", a.get("copyright"), "releaseType=", a.get("releaseType"))

infos = get("/v1/apps/%s/appInfos" % app["id"])
for i in (infos or {}).get("data", []):
    print("INFO", i["id"], json.dumps(i["attributes"])[:300])
    loc = get("/v1/appInfos/%s/appInfoLocalizations" % i["id"])
    for l in (loc or {}).get("data", []):
        print("  INFOLOC", l["id"], json.dumps(l["attributes"], ensure_ascii=False)[:400])

if vers and vers.get("data"):
    vid = vers["data"][0]["id"]
    loc = get("/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid)
    for l in (loc or {}).get("data", []):
        print("VERSIONLOC", l["id"], json.dumps(l["attributes"], ensure_ascii=False)[:500])
    sets = get("/v1/appStoreVersions/%s/appStoreVersionLocalizations?limit=5" % vid)
