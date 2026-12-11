"""Set the missing store text and upload screenshots for Drift."""
import hashlib, json, os, pathlib, time, urllib.error, urllib.request
import jwt

BASE = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.lixing.compileerrorsdrift"
DESCRIPTION = pathlib.Path("store/description.txt").read_text().strip()
SUPPORT = "https://lm203688.github.io/compile-errors/support.html"
MARKETING = "https://lm203688.github.io/compile-errors/"
SETS = [("APP_IPHONE_67", "shots/iphone-69"), ("APP_IPAD_PRO_3GEN_129", "shots/ipad-129")]


def tok():
    n = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 780,
                       "aud": "appstoreconnect-v1"},
                      pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(m, p, b=None, raw=False, quiet=False):
    d = json.dumps(b).encode() if b is not None else None
    r = urllib.request.Request(BASE + p, data=d, method=m,
                               headers={"Authorization": "Bearer " + tok(),
                                        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r) as x:
            out = x.read().decode()
            return json.loads(out) if out.strip() else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode()
        if not quiet:
            print("HTTP", e.code, m, p, detail[:500].replace("\n", " "))
        return {"__error": e.code, "__detail": detail}


def main():
    app = call("GET", "/v1/apps?filter[bundleId]=%s" % BUNDLE)["data"][0]["id"]
    vid = call("GET", "/v1/apps/%s/appStoreVersions" % app)["data"][0]["id"]
    loc = call("GET", "/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid)["data"][0]["id"]

    res = call("PATCH", "/v1/appStoreVersionLocalizations/%s" % loc, {"data": {
        "type": "appStoreVersionLocalizations", "id": loc, "attributes": {
            "description": DESCRIPTION, "supportUrl": SUPPORT, "marketingUrl": MARKETING}}})
    print("store text", "__error" not in res)

    for dtype, folder in SETS:
        existing = call("GET", "/v1/appStoreVersionLocalizations/%s/appScreenshotSets" % loc)
        target = None
        for item in existing.get("data", []):
            if item["attributes"]["screenshotDisplayType"] == dtype:
                target = item["id"]
        if not target:
            r = call("POST", "/v1/appScreenshotSets", {"data": {
                "type": "appScreenshotSets",
                "attributes": {"screenshotDisplayType": dtype},
                "relationships": {"appStoreVersionLocalization": {
                    "data": {"type": "appStoreVersionLocalizations", "id": loc}}}}})
            if "__error" in r:
                continue
            target = r["data"]["id"]
        have = call("GET", "/v1/appScreenshotSets/%s/appScreenshots" % target).get("data", [])
        if len(have) >= 3:
            print(dtype, "already", len(have), "shots")
            continue
        for path in sorted(pathlib.Path(folder).glob("*.png")):
            data = path.read_bytes()
            r = call("POST", "/v1/appScreenshots", {"data": {
                "type": "appScreenshots",
                "attributes": {"fileSize": len(data), "fileName": path.name},
                "relationships": {"appScreenshotSet": {
                    "data": {"type": "appScreenshotSets", "id": target}}}}})
            if "__error" in r:
                continue
            shot = r["data"]["id"]
            for op in r["data"]["attributes"].get("uploadOperations", []):
                chunk = data[op["offset"]:op["offset"] + op["length"]]
                req = urllib.request.Request(op["url"], data=chunk, method=op["method"])
                for h in op.get("requestHeaders", []):
                    req.add_header(h["name"], h["value"])
                urllib.request.urlopen(req).read()
            digest = hashlib.md5(data).hexdigest()
            done = call("PATCH", "/v1/appScreenshots/%s" % shot, {"data": {
                "type": "appScreenshots", "id": shot,
                "attributes": {"uploaded": True, "sourceFileChecksum": digest}}})
            print(dtype, path.name, "uploaded", "__error" not in done)


main()
