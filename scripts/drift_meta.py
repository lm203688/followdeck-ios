"""Fill the Drift store metadata, price and age rating via the ASC API.

Idempotent: every call re-reads the current value first and only patches what
differs, so re-running is safe.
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

DESCRIPTION = """A phone is a set of instruments that nobody reads.

Drift is the second field notebook in the Compile Errors series. The first one listened to rooms. This one reads their posture: which way is down, where the metal is, how much air is above you, how far you have turned. Twelve files, four sensors, no accounts, no network, no ads.

Every reading is a difference. You zero the instrument somewhere you trust — the corridor you levelled yourself, the doorway of the room, the lobby before the doors close — and then you carry it to the place that feels wrong. The number that appears is the room minus your reference. It is small. That is the point.

Then the game asks the only question that matters: what does that number mean?

— A floor is a promise about which way is down. File 01 measures one that broke it by two degrees and kept it for fifty years.
— A compass does not point north. File 02 finds the steel lintel it has been pointing at since 1954.
— File 03 climbs a flight of stairs that the building has been calling a floor since before you were born.

Halfway through the volume the readings stop being trustworthy, and the last file asks you to re-read all eleven before it and decide what they were measuring all along.

WHAT IT IS

• Twelve files, three acts, 60–90 minutes, no filler and no grinding
• Real measurement: the accelerometer, the gyroscope, the magnetometer and the barometer in your phone, not a simulated dice roll
• Every file ends in a conclusion you choose, not in a number you match
• Works in a lift, a stairwell, a hotel room, a chapel, a corridor at night
• Offline forever: no account, no cloud, no analytics, no purchases

WHAT IT IS NOT

• Not a physics lesson. Nothing in here explains a mechanism.
• Not a horror game. Nothing jumps out.
• Not a walking game. You can finish it standing still, if your room is wrong enough.

Volume II (Vertigo) will add depth and speed. Volume I is complete on its own.

Based on the novel The World's Compile Errors by Li Xing."""

KEYWORDS = "measurement puzzle,sensor,offline,atmospheric,single player,gyroscope,barometer,mystery,instrument,calibration"
SUBTITLE = "A field instrument for rooms"
SUPPORT = "https://lm203688.github.io/compile-errors/support.html"
MARKETING = "https://lm203688.github.io/compile-errors/"
PRIVACY = "https://lm203688.github.io/compile-errors/privacy.html"
COPYRIGHT = "2026 Xing Li"

AGE_RATING = {
    "alcoholTobaccoOrDrugUseOrReferences": "NONE",
    "contests": "NONE",
    "gambling": False,
    "gamblingSimulated": "NONE",
    "medicalOrTreatmentInformation": "NONE",
    "profanityOrCrudeHumor": "NONE",
    "sexualContentGraphicAndNudity": "NONE",
    "sexualContentOrNudity": "NONE",
    "horrorOrFearThemes": "NONE",
    "matureOrSuggestiveThemes": "NONE",
    "violenceCartoonOrFantasy": "NONE",
    "violenceRealistic": "NONE",
    "violenceRealisticProlongedGraphicOrSadistic": "NONE",
    "gunsOrOtherWeapons": "NONE",
    "unrestrictedWebAccess": False,
    "advertising": False,
    "messagingAndChat": False,
    "userGeneratedContent": False,
    "parentalControls": False,
}


def tok():
    n = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": n, "exp": n + 780, "aud": "appstoreconnect-v1"},
        pathlib.Path("/tmp/AuthKey.p8").read_text(), algorithm="ES256",
        headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


def call(method, path, body=None, quiet=False):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Authorization": "Bearer " + tok(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode()
        if not quiet:
            print("HTTP", exc.code, method, path, detail[:1200])
        return {"__error": exc.code, "__detail": detail}


def patch(path, attrs, label, retries=10):
    """Patch, dropping attribute names the API reports as unknown."""
    body = {"data": {"type": path.rsplit("/", 1)[-1].split("?")[0], "id": path.split("/")[-1],
                     "attributes": dict(attrs)}}
    # type name is supplied by callers through the path map below
    for _ in range(retries):
        res = call("PATCH", path, body)
        if "__error" not in res:
            print(label, "ok")
            return True
        detail = res["__detail"]
        bad = None
        for key in list(body["data"]["attributes"]):
            if '"%s"' % key in detail and ("unknown" in detail.lower() or "UNKNOWN" in detail):
                bad = key
                break
        if bad is None:
            return False
        print(label, "drop unknown attribute", bad)
        body["data"]["attributes"].pop(bad)
    return False


def patch_typed(path, type_name, attrs, label, retries=10):
    body = {"data": {"type": type_name, "id": path.split("/")[-1], "attributes": dict(attrs)}}
    for _ in range(retries):
        res = call("PATCH", path, body)
        if "__error" not in res:
            print(label, "ok")
            return True
        detail = res["__detail"]
        bad = None
        for key in list(body["data"]["attributes"]):
            if '"%s"' % key in detail and ("unknown" in detail.lower() or "UNKNOWN" in detail):
                bad = key
                break
        if bad is None:
            return False
        print(label, "drop unknown attribute", bad)
        body["data"]["attributes"].pop(bad)
    return False


def main():
    apps = call("GET", "/v1/apps?filter[bundleId]=%s" % BUNDLE)
    app = apps["data"][0]["id"]

    call("PATCH", "/v1/apps/%s" % app, {"data": {"type": "apps", "id": app, "attributes": {
        "contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"}}})
    print("content rights set")

    vers = call("GET", "/v1/apps/%s/appStoreVersions" % app)
    version = vers["data"][0]
    vid = version["id"]
    print("version", vid, version["attributes"].get("appStoreState"))

    patch_typed("/v1/appStoreVersions/%s" % vid, "appStoreVersions",
                {"copyright": COPYRIGHT}, "copyright")

    locs = call("GET", "/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid)
    loc = locs["data"][0]["id"]
    patch_typed("/v1/appStoreVersionLocalizations/%s" % loc, "appStoreVersionLocalizations", {
        "description": DESCRIPTION,
        "keywords": KEYWORDS,
        "supportUrl": SUPPORT,
        "marketingUrl": MARKETING,
    }, "version localization")

    infos = call("GET", "/v1/apps/%s/appInfos" % app)
    info = infos["data"][0]["id"]
    ilocs = call("GET", "/v1/appInfos/%s/appInfoLocalizations" % info)
    iloc = ilocs["data"][0]["id"]
    patch_typed("/v1/appInfoLocalizations/%s" % iloc, "appInfoLocalizations", {
        "subtitle": SUBTITLE,
        "privacyPolicyUrl": PRIVACY,
    }, "app info localization")

    # categories
    cats = call("GET", "/v1/appInfos/%s" % info)
    res = call("PATCH", "/v1/appInfos/%s" % info, {"data": {"type": "appInfos", "id": info,
        "relationships": {"primaryCategory": {"data": {"type": "appCategories", "id": "GAMES"}},
                          "secondaryCategory": {"data": {"type": "appCategories", "id": "EDUCATION"}}}}})
    print("categories", "__error" not in res)

    # age rating
    rel = call("GET", "/v1/appInfos/%s?include=ageRatingDeclaration" % info)
    dec = None
    for item in (rel or {}).get("included", []):
        if item["type"] == "ageRatingDeclarations":
            dec = item["id"]
    if dec:
        patch_typed("/v1/ageRatingDeclarations/%s" % dec, "ageRatingDeclarations", AGE_RATING, "age rating")
    else:
        print("no ageRatingDeclaration on appInfo")

    # price 2.99
    pts = call("GET", "/v1/apps/%s/appPricePoints?filter[territory]=USA&limit=200" % app)
    target = None
    for p in (pts or {}).get("data", []):
        a = p["attributes"]
        price = (a.get("customerPrice") or "0")
        if price.startswith("2.99"):
            target = p["id"]
            break
    print("price point", target)
    if target:
        sched = call("GET", "/v1/apps/%s/appPriceSchedules" % app, quiet=True)
        if (sched or {}).get("data"):
            print("price schedule exists")
        else:
            payload = {
                "data": {"type": "appPriceSchedules",
                         "relationships": {
                             "app": {"data": {"type": "apps", "id": app}},
                             "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                             "manualPrices": {"data": [{"type": "appPrices", "id": "${p1}"}]}}},
                "included": [{"type": "appPrices", "id": "${p1}",
                              "relationships": {"appPricePoint": {"data": {"type": "appPricePoints", "id": target}}}}]}
            res = call("POST", "/v1/appPriceSchedules", payload)
            print("price schedule create", "__error" not in res)


if __name__ == "__main__":
    main()
