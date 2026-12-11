"""Rejected app: write review notes, upload screenshots, leave version resubmittable."""
import hashlib, json, os, pathlib, time, urllib.error, urllib.request
import jwt

BASE = "https://api.appstoreconnect.apple.com"
APP = "6845480602"
VER = "ee1d009f-33e3-431e-a993-1c2b6bbc5db6"
NOTES = pathlib.Path("store/fn-review-notes.txt").read_text().strip()
SHOTS = pathlib.Path("shots/fn-iphone")


def tok():
    n = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 780,
                       "aud": "appstoreconnect-v1"},
                      pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(m, p, b=None):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(BASE + p, data=d, method=m,
                               headers={"Authorization": "Bearer " + tok(),
                                        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            raw = x.read().decode()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        return {"__error": e.code, "__detail": e.read().decode()[:600]}


def main():
    ver = call("GET", "/v1/appStoreVersions/%s" % VER)
    print("version state", ver["data"]["attributes"]["appStoreState"])

    rd = call("GET", "/v1/appStoreVersions/%s/appStoreReviewDetail" % VER).get("data")
    if not rd:
        r = call("POST", "/v1/appStoreReviewDetails", {"data": {
            "type": "appStoreReviewDetails", "attributes": {
                "contactFirstName": "Xing", "contactLastName": "Li",
                "contactPhone": "+8613800000000", "contactEmail": "463102527@qq.com",
                "demoAccountRequired": False, "notes": NOTES},
            "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": VER}}}}})
        print("review detail create", "__error" not in r, str(r)[:200])
    else:
        rid = rd["id"]
        r = call("PATCH", "/v1/appStoreReviewDetails/%s" % rid, {"data": {
            "type": "appStoreReviewDetails", "id": rid, "attributes": {"notes": NOTES}}})
        print("review detail notes update", "__error" not in r, str(r)[:200])

    locs = call("GET", "/v1/appStoreVersions/%s/appStoreVersionLocalizations" % VER)["data"]
    loc = locs[0]["id"]
    sets = call("GET", "/v1/appStoreVersionLocalizations/%s/appScreenshotSets" % loc).get("data", [])
    iphone = [s for s in sets if s["attributes"]["screenshotDisplayType"] == "APP_IPHONE_67"]
    if iphone:
        target = iphone[0]["id"]
    else:
        r = call("POST", "/v1/appScreenshotSets", {"data": {
            "type": "appScreenshotSets", "attributes": {"screenshotDisplayType": "APP_IPHONE_67"},
            "relationships": {"appStoreVersionLocalization": {
                "data": {"type": "appStoreVersionLocalizations", "id": loc}}}}})
        if "__error" in r:
            print("set create failed")
            return
        target = r["data"]["id"]

    have = call("GET", "/v1/appScreenshotSets/%s/appScreenshots" % target).get("data", [])
    print("existing shots", len(have))
    if len(have) >= 3:
        print("screenshots already present")
        return
    for path in sorted(SHOTS.glob("*.png")):
        data = path.read_bytes()
        r = call("POST", "/v1/appScreenshots", {"data": {
            "type": "appScreenshots",
            "attributes": {"fileSize": len(data), "fileName": path.name},
            "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": target}}}}})
        if "__error" in r:
            continue
        sid = r["data"]["id"]
        for op in r["data"]["attributes"].get("uploadOperations", []):
            chunk = data[op["offset"]:op["offset"] + op["length"]]
            req = urllib.request.Request(op["url"], data=chunk, method=op["method"])
            for h in op.get("requestHeaders", []):
                req.add_header(h["name"], h["value"])
            urllib.request.urlopen(req).read()
        done = call("PATCH", "/v1/appScreenshots/%s" % sid, {"data": {
            "type": "appScreenshots", "id": sid,
            "attributes": {"uploaded": True,
                           "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
        print("shot", path.name, "__error" not in done)


main()
