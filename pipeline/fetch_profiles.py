"""Fetch bio facts (Wikidata, CC0) and freely licensed photos (Wikimedia Commons) for every player
in src/data/players.json. Runs in GitHub Actions (Wikimedia is reachable there).

Writes:
  src/data/profiles.json            facts + photo credit per player id
  public/players/<pid>.webp         400 px photos, only CC0 / public domain / CC BY / CC BY-SA
Players are matched by their NBA.com player ID (Wikidata property P3647), never by name.
"""
import html
import io
import json
import re
import sys
import time
from pathlib import Path

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PLAYERS = json.loads((ROOT / "src/data/players.json").read_text())
OUT = ROOT / "src/data/profiles.json"
PHOTOS = ROOT / "public/players"
PHOTOS.mkdir(parents=True, exist_ok=True)

UA = "BagCheckBot/1.0 (https://github.com/benedictnareswara/bag-check)"
S = requests.Session()
S.headers["User-Agent"] = UA
SPARQL = "https://query.wikidata.org/sparql"
COMMONS = "https://commons.wikimedia.org/w/api.php"
ALLOWED = re.compile(r"^(CC0|Public domain|PD.*|CC BY(-SA)? \d\.\d.*|CC BY(-SA)?)$", re.I)

QUERY = """
SELECT ?nba ?item ?image ?birth ?heightCm ?posLabel ?countryLabel ?collegeLabel ?draftTeamLabel ?draftDate ?draftPick WHERE {
  VALUES ?nba { %s }
  ?item wdt:P3647 ?nba .
  OPTIONAL { ?item wdt:P18 ?image . }
  OPTIONAL { ?item wdt:P569 ?birth . }
  OPTIONAL { ?item p:P2048/psn:P2048/wikibase:quantityAmount ?heightM . BIND(?heightM * 100 AS ?heightCm) }
  OPTIONAL { ?item wdt:P413 ?pos . }
  OPTIONAL { ?item wdt:P1532 ?country . }
  OPTIONAL { ?item wdt:P69 ?college . }
  OPTIONAL { ?item p:P647 ?d . ?d ps:P647 ?draftTeam . OPTIONAL { ?d pq:P585 ?draftDate . } OPTIONAL { ?d pq:P1545 ?draftPick . } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""


def get(url, **kw):
    for attempt in range(5):
        r = S.get(url, timeout=60, **kw)
        if r.status_code in (429, 503):
            time.sleep(int(r.headers.get("Retry-After", 5 * (attempt + 1))))
            continue
        r.raise_for_status()
        return r
    r.raise_for_status()


def wikidata(ids):
    facts = {}
    for i in range(0, len(ids), 100):
        chunk = " ".join(f'"{x}"' for x in ids[i:i + 100])
        rows = get(SPARQL, params={"query": QUERY % chunk, "format": "json"}).json()["results"]["bindings"]
        for b in rows:
            v = {k: x["value"] for k, x in b.items()}
            f = facts.setdefault(v["nba"], {"wikidata": v["item"].rsplit("/", 1)[-1], "positions": [], "colleges": []})
            f.setdefault("image", v.get("image"))
            f.setdefault("birth", (v.get("birth") or "")[:10] or None)
            if v.get("posLabel") and v["posLabel"] not in f["positions"] and not v["posLabel"].startswith("Q"):
                f["positions"].append(v["posLabel"])
            if v.get("collegeLabel") and v["collegeLabel"] not in f["colleges"] and not v["collegeLabel"].startswith("Q"):
                f["colleges"].append(v["collegeLabel"])
            if v.get("countryLabel") and not v["countryLabel"].startswith("Q"):
                f.setdefault("country", v["countryLabel"])
            if v.get("draftTeamLabel") and not f.get("draft_team"):
                f["draft_team"] = v["draftTeamLabel"]
                f["draft_year"] = int(v["draftDate"][:4]) if v.get("draftDate") else None
                f["draft_pick"] = int(v["draftPick"]) if (v.get("draftPick") or "").isdigit() else None
        time.sleep(1)
    return facts


def strip_html(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def commons_photo(file_url, pid):
    title = "File:" + requests.utils.unquote(file_url.rsplit("/", 1)[-1])
    q = {"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "url|extmetadata",
         "iiurlwidth": 400, "format": "json", "formatversion": 2}
    page = get(COMMONS, params=q).json()["query"]["pages"][0]
    info = (page.get("imageinfo") or [None])[0]
    if not info:
        return None
    m = info.get("extmetadata", {})
    lic = strip_html(m.get("LicenseShortName", {}).get("value"))
    if not ALLOWED.match(lic):
        return {"skipped": lic or "unknown license"}
    author = strip_html(m.get("Artist", {}).get("value")) or strip_html(m.get("Credit", {}).get("value")) or "Unknown author"
    img = Image.open(io.BytesIO(get(info["thumburl"]).content)).convert("RGB")
    img.thumbnail((400, 500))
    dest = PHOTOS / f"{pid}.webp"
    img.save(dest, "WEBP", quality=78, method=6)
    return {"file": f"players/{pid}.webp", "width": img.width, "height": img.height,
            "author": author[:200], "license": lic, "license_url": m.get("LicenseUrl", {}).get("value"),
            "source_url": info.get("descriptionurl")}


def main():
    ids = [str(p["pid"]) for p in PLAYERS]
    facts = wikidata(ids)
    out, photos, skipped = {}, 0, {}
    for p in PLAYERS:
        f = facts.get(str(p["pid"]))
        if not f:
            continue
        rec = {k: f.get(k) for k in ("wikidata", "positions", "colleges", "country", "draft_team", "draft_year", "draft_pick")}
        if f.get("image"):
            try:
                ph = commons_photo(f["image"], p["pid"])
            except Exception as e:  # one bad file must not stop the run
                ph = {"skipped": f"error: {e}"[:120]}
            if ph and "file" in ph:
                rec["photo"] = ph
                photos += 1
            elif ph:
                skipped[ph["skipped"]] = skipped.get(ph["skipped"], 0) + 1
            time.sleep(0.2)
        out[str(p["pid"])] = rec
    print(f"players: {len(PLAYERS)}, matched on Wikidata: {len(out)}, photos kept: {photos}")
    print("photos skipped by reason:", json.dumps(skipped, indent=1))
    if len(out) < 0.5 * len(PLAYERS):
        sys.exit("Fewer than half the players matched on Wikidata: something is wrong, not saving.")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
