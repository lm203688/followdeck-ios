import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE = "https://api.appstoreconnect.apple.com"
APP = "6845480602"


def tok():
    n = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 900, "aud": "appstoreconnect-v1"},
                      pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(m, p, b=None):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(BASE + p, data=d, method=m,
                               headers={"Authorization": "Bearer " + tok(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            body = x.read().decode()
            return json.loads(body) if body.strip() else {}
    except urllib.error.HTTPError as e:
        return {"__error": e.code, "__detail": e.read().decode()[:900]}


subs = call("GET", "/v1/reviewSubmissions?filter[app]=%s&limit=10" % APP)["data"]
for s in subs:
    print("sub", s["id"], s["attributes"].get("state"), s["attributes"].get("submittedDate"))

ver = [v for v in call("GET", "/v1/apps/%s/appStoreVersions" % APP)["data"] if v["attributes"]["versionString"] == "1.0"][0]
vid = ver["id"]
print("version", vid, ver["attributes"]["appStoreState"])

target = None
for s in subs:
    if s["attributes"].get("state") in ("UNRESOLVED_ISSUES", "READY_FOR_REVIEW"):
        if target is None or s["attributes"].get("submittedDate"):
            target = s["id"]
print("target", target)

if target:
    items = call("GET", "/v1/reviewSubmissions/%s/items" % target)
    print("items", json.dumps(items)[:400])
    r = call("PATCH", "/v1/reviewSubmissions/%s" % target,
             {"data": {"type": "reviewSubmissions", "id": target, "attributes": {"submitted": True}}})
    print("patch submit", "__error" in r, str(r)[:500])
    if "__error" in r:
        it = call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
                  "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": target}},
                                    "appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})
        print("add item", "__error" in it, str(it)[:500])
        if "__error" not in it:
            r2 = call("PATCH", "/v1/reviewSubmissions/%s" % target,
                      {"data": {"type": "reviewSubmissions", "id": target, "attributes": {"submitted": True}}})
            print("patch submit 2", "__error" in r2, str(r2)[:500])

for s in call("GET", "/v1/reviewSubmissions?filter[app]=%s&limit=10" % APP)["data"]:
    print("now", s["id"], s["attributes"].get("state"))
print("version now", call("GET", "/v1/apps/%s/appStoreVersions" % APP)["data"][0]["attributes"]["appStoreState"])
