"""Pais e foto dos atletas a partir do Wikidata e do Wikimedia Commons.

Regras:
  - o vinculo exige nome E data de nascimento iguais (homonimos nao se misturam);
  - so entram fotos com licenca livre, sempre com autor, licenca e link da origem;
  - quem nao for encontrado fica sem pais/foto. Nada e deduzido.

    python -m app.pipeline.wikidata_source            # atualiza athletes.json
    python -m app.pipeline.wikidata_source --photos   # e baixa as fotos que faltam
"""
import html
import io
import json
import logging
import re
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import pandas as pd
import requests
from PIL import Image, ImageOps

from app.pipeline.ufcstats_source import _name_key

logger = logging.getLogger(__name__)

BASE = Path(__file__).resolve().parents[2]
OUT_PATH = BASE / "data" / "enrichment" / "athletes.json"
PHOTO_DIR = BASE.parent / "frontend" / "public" / "atletas"
HEADERS = {"User-Agent": "CombatAnalyticsHub/1.0 (https://github.com/Albuqmarq/combat-analytics-hub)"}
PHOTO_WIDTH = 500
STORED_WIDTH = 360
FREE_LICENSE = re.compile(r"^(cc0|cc[ -]by(-sa)?[ -]\d|public domain|pd\b)", re.I)

# P9722 = UFC athlete ID: garante que a pessoa e mesmo atleta do UFC.
QUERY_PEOPLE = "SELECT ?i ?ufc ?dob ?img WHERE { ?i wdt:P9722 ?ufc; wdt:P569 ?dob. OPTIONAL { ?i wdt:P18 ?img } }"
QUERY_COUNTRY = "SELECT ?i ?c WHERE { ?i wdt:P9722 []; wdt:P27 ?c }"
QUERY_COUNTRY_NAMES = """SELECT ?c ?country ?iso WHERE { VALUES ?c { %s }
  ?c rdfs:label ?country. FILTER(LANG(?country)="pt") OPTIONAL { ?c wdt:P297 ?iso } }"""
QUERY_LABELS = """SELECT ?i ?name WHERE { ?i wdt:P9722 []; rdfs:label ?name. FILTER(LANG(?name) IN ("en","mul")) }"""
QUERY_ALIASES = """SELECT ?i ?name WHERE { ?i wdt:P9722 []; skos:altLabel ?name. FILTER(LANG(?name) IN ("en","mul")) }"""


def _sparql(query, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(
                "https://query.wikidata.org/sparql", params={"query": query, "format": "json"},
                headers=HEADERS, timeout=60,
            )
            if response.status_code == 429:
                time.sleep(min(60, int(response.headers.get("Retry-After", 10))))
            response.raise_for_status()
            return [{k: v["value"] for k, v in b.items()} for b in response.json()["results"]["bindings"]]
        except (requests.RequestException, ValueError) as e:
            if attempt == attempts:
                raise
            logger.warning(f"Wikidata falhou ({e}); nova tentativa.")
            time.sleep(5 * attempt)


def _flag(iso):
    return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in iso.upper()) if iso and len(iso) == 2 else None


def _text(value):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", value or ""))).strip() or None


def _name_from_ufc_id(ufc_id):
    """O ID do UFC traz o nome de luta ("charles-oliveira"), as vezes mais curto que o
    nome completo do Wikidata ("Charles Oliveira da Silva")."""
    return _name_key(re.sub(r"-\d+$", "", ufc_id).replace("-", " "))


def _people():
    people = {}
    for r in _sparql(QUERY_PEOPLE):
        p = people.setdefault(r["i"], {"dobs": set(), "names": set(), "countries": {}, "file": None})
        p["dobs"].add(r["dob"][:10])
        p["names"].add(_name_from_ufc_id(r["ufc"]))
        if r.get("img"):
            p["file"] = unquote(r["img"].rsplit("/", 1)[-1])
    citizenship = _sparql(QUERY_COUNTRY)
    values = " ".join(f"<{c}>" for c in sorted({r["c"] for r in citizenship}))
    countries = {r["c"]: (r["country"], r.get("iso")) for r in _sparql(QUERY_COUNTRY_NAMES % values)}
    for r in citizenship:
        if r["i"] in people and r["c"] in countries:
            name, iso = countries[r["c"]]
            people[r["i"]]["countries"][name] = iso
    for r in _sparql(QUERY_LABELS) + _sparql(QUERY_ALIASES):
        if r["i"] in people:
            people[r["i"]]["names"].add(_name_key(r["name"]))
    return people


def _photo_info(files):
    """Autor, licenca e URL de cada arquivo do Commons (somente licencas livres)."""
    info, files = {}, sorted(files)
    for start in range(0, len(files), 50):
        response = requests.get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "prop": "imageinfo", "redirects": 1,
            "titles": "|".join(f"File:{f}" for f in files[start:start + 50]),
            "iiprop": "url|extmetadata", "iiurlwidth": PHOTO_WIDTH,
            "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl",
        }, headers=HEADERS, timeout=60)
        response.raise_for_status()
        query = response.json()["query"]
        # O titulo volta normalizado; refaz o caminho ate o nome que pedimos.
        back = {n["to"]: n["from"] for key in ("redirects", "normalized") for n in query.get(key, [])}
        for page in query["pages"].values():
            if "imageinfo" not in page:
                continue
            title = page["title"]
            while title in back:
                title = back[title]
            image, meta = page["imageinfo"][0], page["imageinfo"][0].get("extmetadata", {})
            license_name = _text(meta.get("LicenseShortName", {}).get("value"))
            author = _text(meta.get("Artist", {}).get("value"))
            if not license_name or not FREE_LICENSE.match(license_name) or not author:
                continue
            info[title.removeprefix("File:")] = {
                # O Commons repete o texto quando o autor nao e conhecido.
                "author": "autor desconhecido" if author.lower().startswith("unknown author") else author[:120], "license": license_name,
                "licenseUrl": meta.get("LicenseUrl", {}).get("value"),
                "source": image["descriptionurl"], "url": image["thumburl"],
            }
    return info


def _our_athletes():
    master = pd.read_csv(BASE / "data" / "raw" / "master.csv", low_memory=False,
                         usecols=[f"{c}_{k}" for c in "rb" for k in ("fighter_id", "fighter_name", "dob")])
    parts = [master[[f"{c}_fighter_id", f"{c}_fighter_name", f"{c}_dob"]].set_axis(["id", "name", "dob"], axis=1)
             for c in "rb"]
    return pd.concat(parts).dropna().drop_duplicates()


def update():
    people = _people()
    index = {}
    for qid, p in people.items():
        for name in p["names"]:
            for dob in p["dobs"]:
                index.setdefault((name, dob), set()).add(qid)

    matches = {}
    for r in _our_athletes().itertuples():
        found = index.get((_name_key(r.name), str(r.dob)[:10]), set())
        if len(found) == 1:
            matches[r.id] = next(iter(found))

    photos = _photo_info({people[q]["file"] for q in matches.values() if people[q]["file"]})
    # Mantem o registro das fotos que ja estao no site.
    previous = json.loads(OUT_PATH.read_text(encoding="utf-8")) if OUT_PATH.exists() else {}
    stored = {k: v["photo"]["local"] for k, v in previous.items() if v.get("photo", {}).get("local")}
    athletes = {}
    for fighter_id, qid in sorted(matches.items()):
        p = people[qid]
        entry = {"wikidata": qid.rsplit("/", 1)[-1]}
        # Mais de uma nacionalidade: nao escolhemos por conta propria.
        if len(p["countries"]) == 1:
            entry["country"], iso = next(iter(p["countries"].items()))
            entry["flag"] = _flag(iso)
        if p["file"] in photos:
            entry["photo"] = photos[p["file"]]
            if fighter_id in stored:
                entry["photo"]["local"] = stored[fighter_id]
        athletes[fighter_id] = entry
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(athletes, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info(
        f"{len(athletes)} atletas vinculados, {sum('country' in a for a in athletes.values())} com pais, "
        f"{sum('photo' in a for a in athletes.values())} com foto livre."
    )
    return athletes


def save_photo(content, target):
    """Reduz e grava em WebP: a pagina so precisa de um retrato pequeno."""
    with Image.open(io.BytesIO(content)) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.thumbnail((STORED_WIDTH, STORED_WIDTH * 2))
        image.save(target, "WEBP", quality=78, method=4)


def download_photos(only=None, pause=0.5):
    """Baixa as fotos que ainda nao existem localmente, em ritmo educado com o servidor."""
    athletes = json.loads(OUT_PATH.read_text(encoding="utf-8"))
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    done = 0
    for fighter_id, entry in athletes.items():
        stored = next(PHOTO_DIR.glob(f"{fighter_id}.*"), None)
        if stored and "photo" in entry:
            entry["photo"]["local"] = f"/atletas/{stored.name}"
        if "photo" not in entry or stored or (only is not None and fighter_id not in only):
            continue
        response = requests.get(entry["photo"]["url"], headers=HEADERS, timeout=30)
        if response.status_code == 429:
            time.sleep(int(response.headers.get("Retry-After", 30)))
            response = requests.get(entry["photo"]["url"], headers=HEADERS, timeout=30)
        try:
            response.raise_for_status()
            target = PHOTO_DIR / f"{fighter_id}.webp"
            save_photo(response.content, target)
            entry["photo"]["local"] = f"/atletas/{target.name}"
            done += 1
        except (requests.HTTPError, OSError) as e:
            logger.warning(f"Foto ignorada ({e}): {entry['photo']['source']}")
        time.sleep(pause)
    OUT_PATH.write_text(json.dumps(athletes, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info(f"{done} fotos baixadas.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    update()
    if "--photos" in sys.argv:
        download_photos()
