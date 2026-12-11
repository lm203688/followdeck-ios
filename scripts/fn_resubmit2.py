import json, os, pathlib, time, urllib.error, urllib.request
import jwt
BASE = "https://api.appstoreconnect.apple.com"
APP = "6845480602"
NEW = "5bf7cffe-4441-4a88-a672-32961cc07bf6"
OLD = "fe6f2c0b-6711-44a6-9650-de66f0e065db"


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
        return {"__error": e.code, "__detail": e.read().decode()}


ver = [v for v in call("GET", "/v1/apps/%s/appStoreVersions" % APP)["data"] if v["attributes"]["versionString"] == "1.0"][0]
vid = ver["id"]
print("version", vid, ver["attributes"]["appStoreState"])

body = {"data": {"type": "reviewSubmissionItems"}}
body["data"]["relationships"] = {}
body["data"]["relationships"]["reviewSubmission"] = {"data": {"type": "reviewSubmissions", "id": NEW}}
body["data"]["relationships"]["appStoreVersion"] = {"data": {"type": "appStoreVersions", "id": vid}}
it = call("POST", "/v1/reviewSubmissionItems", body)
print("ADD TO NEW ->", json.dumps(it))
