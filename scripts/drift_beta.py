"""Create the Drift internal beta group, attach the newest valid build, add the tester.

Runs in CI only; reads the App Store Connect key from the environment.
"""
import json
import os
import pathlib
import time
import urllib.error
import urllib.request

import jwt

BASE = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.lixing.compileerrorsdrift"
EMAIL = "463102527@qq.com"


def token():
    kid = os.environ["ASC_KEY_ID"]
    iss = os.environ["ASC_ISSUER_ID"]
    key = pathlib.Path("/tmp/AuthKey.p8").read_text()
    now = int(time.time())
    return jwt.encode(
        {"iss": iss, "iat": now, "exp": now + 780, "aud": "appstoreconnect-v1"},
        key, algorithm="ES256", headers={"kid": kid, "typ": "JWT"})


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as response:
            raw = response.read().decode()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        print("HTTP", exc.code, method, path, exc.read().decode()[:900])
        return None


def app_id():
    res = call("GET", "/v1/apps?filter[bundleId]=%s" % BUNDLE)
    data = (res or {}).get("data") or []
    if not data:
        raise SystemExit("app not found")
    print("APP", data[0]["id"], data[0]["attributes"].get("name"))
    return data[0]["id"]


def newest_build(app):
    for _ in range(40):
        res = call("GET", "/v1/builds?filter[app]=%s&limit=5&sort=-uploadedDate" % app)
        for item in (res or {}).get("data", []):
            state = item["attributes"].get("processingState")
            print("build", item["id"], item["attributes"].get("version"), state)
            if state == "VALID":
                return item["id"]
        time.sleep(45)
    raise SystemExit("no valid build yet")


def ensure_beta_locale(app):
    res = call("GET", "/v1/betaAppLocalizations?filter[app]=%s" % app)
    if (res or {}).get("data"):
        print("beta locale exists")
        return
    body = {
        "data": {
            "type": "betaAppLocalizations",
            "attributes": {
                "locale": "en-US",
                "feedbackEmail": EMAIL,
                "description": "Twelve rooms, four instruments, one conclusion per file.",
                "marketingUrl": "https://lm203688.github.io/compile-errors/",
            },
            "relationships": {"app": {"data": {"type": "apps", "id": app}}},
        }
    }
    print("beta locale created", call("POST", "/v1/betaAppLocalizations", body) is not None)


def internal_group(app):
    res = call("GET", "/v1/betaGroups?filter[app]=%s&limit=50" % app)
    for group in (res or {}).get("data", []):
        attrs = group["attributes"]
        print("group", group["id"], attrs.get("name"), "internal=", attrs.get("isInternalGroup"))
        if attrs.get("isInternalGroup"):
            return group["id"]
    body = {
        "data": {
            "type": "betaGroups",
            "attributes": {"name": "Drift Internal", "isInternalGroup": True},
            "relationships": {"app": {"data": {"type": "apps", "id": app}}},
        }
    }
    res = call("POST", "/v1/betaGroups", body)
    if not res or not res.get("data"):
        raise SystemExit("internal group could not be created")
    print("internal created", res["data"]["id"])
    return res["data"]["id"]


def tester_id():
    res = call("GET", "/v1/betaTesters?filter[email]=%s&limit=5" % EMAIL)
    data = (res or {}).get("data") or []
    if data:
        print("tester exists", data[0]["id"], data[0]["attributes"].get("state"))
        return data[0]["id"]
    body = {"data": {"type": "betaTesters",
                     "attributes": {"email": EMAIL, "firstName": "Xing", "lastName": "Li"}}}
    res = call("POST", "/v1/betaTesters", body)
    new_id = ((res or {}).get("data") or {}).get("id")
    print("tester created", new_id)
    return new_id


def main():
    app = app_id()
    build = newest_build(app)
    ensure_beta_locale(app)
    group = internal_group(app)

    call("POST", "/v1/betaGroups/%s/relationships/builds" % group,
         {"data": [{"type": "builds", "id": build}]})
    print("build attached")

    tester = tester_id()
    if tester:
        call("POST", "/v1/betaGroups/%s/relationships/betaTesters" % group,
             {"data": [{"type": "betaTesters", "id": tester}]})
        print("tester attached")

    final = call("GET", "/v1/builds/%s" % build)
    attrs = ((final or {}).get("data") or {}).get("attributes") or {}
    print("SUMMARY state=%s expired=%s betaReviewState=%s" % (
        attrs.get("processingState"), attrs.get("expired"),
        json.dumps(attrs.get("betaReviewState"))))


if __name__ == "__main__":
    main()
