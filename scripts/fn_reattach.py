import hashlib, json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE = "https://api.appstoreconnect.apple.com"
APP = "6845480602"
VIDEO = pathlib.Path("store/field-notes-review.mp4")
NOTE_ADD = pathlib.Path("store/fn-attachment-note.txt")


def tok():
    n = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 900, "aud": "appstoreconnect-v1"},
                      pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(m, p, b=None, raw=False):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(BASE + p, data=d, method=m,
                               headers={"Authorization": "Bearer " + tok(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            body = x.read().decode()
            return json.loads(body) if body.strip() else {}
    except urllib.error.HTTPError as e:
        return {"__error": e.code, "__detail": e.read().decode()[:1200]}


vers = call("GET", "/v1/apps/%s/appStoreVersions" % APP)["data"]
vid = None
for v in vers:
    if v["attributes"]["versionString"] == "1.0":
        vid = v["id"]
        print("version", vid, v["attributes"]["appStoreState"])
rd = call("GET", "/v1/appStoreVersions/%s/appStoreReviewDetail" % vid).get("data")
rid = rd["id"]
print("review detail", rid)

if NOTE_ADD.exists():
    notes = NOTE_ADD.read_text().strip()
    r = call("PATCH", "/v1/appStoreReviewDetails/%s" % rid,
             {"data": {"type": "appStoreReviewDetails", "id": rid, "attributes": {"notes": notes}}})
    print("notes", "__error" not in r, len(notes))

data = VIDEO.read_bytes()
md5 = hashlib.md5(data).hexdigest()
size = len(data)
print("video", size, "bytes md5", md5)

att_body = {
    "data": {
        "type": "appStoreReviewAttachments",
        "attributes": {"fileSize": size, "fileName": VIDEO.name},
        "relationships": {
            "appStoreReviewDetail": {
                "data": {"type": "appStoreReviewDetails", "id": rid}
            }
        },
    }
}
att = call("POST", "/v1/appStoreReviewAttachments", att_body)
if "__error" in att:
    print("attach error", att)
    raise SystemExit(1)
aid = att["data"]["id"]
ops = att["data"]["attributes"]["uploadOperations"]
print("attachment", aid, "ops", len(ops))
for op in ops:
    part = data[op["offset"]: op["offset"] + op["length"]]
    req = urllib.request.Request(op["url"], data=part, method=op["method"],
                                 headers={h["name"]: h["value"] for h in op["requestHeaders"]})
    with urllib.request.urlopen(req) as x:
        print("  put", x.status, len(part))

fin = call("PATCH", "/v1/appStoreReviewAttachments/%s" % aid, {"data": {
    "type": "appStoreReviewAttachments", "id": aid,
    "attributes": {"uploaded": True, "sourceFileChecksum": md5}}})
print("finalise", "__error" not in fin, str(fin)[:300])

subs = call("GET", "/v1/reviewSubmissions?filter[app]=%s" % APP).get("data", [])
sid = None
for s in subs:
    if s["attributes"].get("state") in ("READY_FOR_REVIEW", "WAITING_FOR_REVIEW"):
        sid = s["id"]
if not sid:
    r = call("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions",
             "attributes": {"platform": "IOS"},
             "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})
    if "__error" in r:
        print("submission error", r)
        raise SystemExit(1)
    sid = r["data"]["id"]
print("submission", sid)
item = call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
         "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sid}},
                           "appStoreVersion": {"data": {"type": "appStoreVersions", "id": vid}}}}})
print("item", "__error" not in item, str(item)[:300])
fin2 = call("PATCH", "/v1/reviewSubmissions/%s" % sid,
            {"data": {"type": "reviewSubmissions", "id": sid, "attributes": {"submitted": True}}})
print("submit", "__error" not in fin2, str(fin2)[:400])
print("state now", call("GET", "/v1/apps/%s/appStoreVersions" % APP)["data"][0]["attributes"]["appStoreState"])
