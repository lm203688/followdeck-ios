import json, os, pathlib, re, time, urllib.error, urllib.request
import jwt
BASE = "https://api.appstoreconnect.apple.com"
BUNDLE = "com.lixing.compileerrorsdrift"
KEYWORDS = "measurement puzzle,sensor,offline,atmospheric,single player,gyroscope,barometer,mystery"
BOOLS = {"gambling", "socialMediaAgeRestricted", "unrestrictedWebAccess", "advertising",
         "messagingAndChat", "userGeneratedContent", "parentalControls", "lootBox",
         "ageAssurance", "sharedLocation", "inAppControls", "healthOrWellnessTopics"}
ENUMS = {"alcoholTobaccoOrDrugUseOrReferences": "NONE", "contests": "NONE",
         "gamblingSimulated": "NONE", "medicalOrTreatmentInformation": "NONE",
         "profanityOrCrudeHumor": "NONE", "sexualContentGraphicAndNudity": "NONE",
         "sexualContentOrNudity": "NONE", "horrorOrFearThemes": "NONE",
         "matureOrSuggestiveThemes": "NONE", "violenceCartoonOrFantasy": "NONE",
         "violenceRealistic": "NONE", "violenceRealisticProlongedGraphicOrSadistic": "NONE",
         "gunsOrOtherWeapons": "NONE", "socialMedia": "NONE",
         "koreaAgeRatingOverride": "NONE"}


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
        return {"__error": e.code, "__detail": e.read().decode()}


def main():
    app = call("GET", "/v1/apps?filter[bundleId]=%s" % BUNDLE)["data"][0]["id"]
    vid = call("GET", "/v1/apps/%s/appStoreVersions" % app)["data"][0]["id"]
    loc = call("GET", "/v1/appStoreVersions/%s/appStoreVersionLocalizations" % vid)["data"][0]["id"]
    kw = KEYWORDS
    while len(kw) > 100 and "," in kw:
        kw = kw.rsplit(",", 1)[0]
    print("keywords len", len(kw))
    body = {"data": {"type": "appStoreVersionLocalizations", "id": loc, "attributes": {
        "keywords": kw,
        "description": call("GET", "/v1/appStoreVersionLocalizations/%s" % loc)["data"]["attributes"]["description"],
    }}}
    res = call("PATCH", "/v1/appStoreVersionLocalizations/%s" % loc, body)
    print("keywords", "__error" not in res, "" if "__error" not in res else res["__detail"][:300])

    info = call("GET", "/v1/apps/%s/appInfos" % app)["data"][0]["id"]
    rel = call("GET", "/v1/appInfos/%s?include=ageRatingDeclaration" % info)
    dec = [i["id"] for i in rel.get("included", []) if i["type"] == "ageRatingDeclarations"][0]
    attrs = {k: v for k, v in ENUMS.items()}
    attrs.update({k: False for k in BOOLS})
    for attempt in range(40):
        res = call("PATCH", "/v1/ageRatingDeclarations/%s" % dec,
                   {"data": {"type": "ageRatingDeclarations", "id": dec, "attributes": attrs}})
        if "__error" not in res:
            print("age rating ok after", attempt, "attempts")
            return
        detail = res["__detail"]
        print("attempt", attempt, detail[:400].replace("\n", " "))
        m = re.search(r"missing a required attribute.*?attribute '([A-Za-z]+)'", detail, re.S)
        if m and m.group(1) not in attrs:
            name = m.group(1)
            attrs[name] = False if name in BOOLS or "Age" in name else "NONE"
            print("add required", name, attrs[name])
            continue
        m = re.search(r"Unrecognized attribute name: '([A-Za-z]+)'", detail)
        if m:
            attrs.pop(m.group(1), None)
            continue
        m = re.search(r"attribute '([A-Za-z]+)'", detail)
        if m and m.group(1) in attrs and isinstance(attrs[m.group(1)], str):
            print("trying YES-ish for", m.group(1))
            attrs[m.group(1)] = "YES"
            continue
        break


main()
