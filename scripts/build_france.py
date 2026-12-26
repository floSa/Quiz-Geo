"""Génère les données France métropolitaine dans data/france/ :
  regions.geojson       (13, id = code INSEE, properties.nom)
  departements.geojson  (96, id = code, properties.nom)
  cities.json           (préfectures et villes de plus de 50 000 hab. : nom, lat, lng, pop)

Sources :
  - régions/départements : gregoiredavid/france-geojson (version simplifiée)
  - villes : GeoNames cities5000 (CC-BY)

Lancer :  uv run --no-project python scripts/build_france.py
"""

import json
import os
import urllib.request
import zipfile
import io

from villes import km

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "data", "france"))

GEO = "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/"
REGIONS = GEO + "regions-version-simplifiee.geojson"
DEPS = GEO + "departements-version-simplifiee.geojson"
CITIES = "https://download.geonames.org/export/dump/cities5000.zip"
MIN_POP = 50000
# Banlieues : un clic sur la grande ville voisine les validerait, on les écarte.
MIN_KM_PARIS = 35
MIN_KM = 20
NAMES = {"Dunkirk": "Dunkerque"}
SANS_VILLE = {"Évry-Courcouronnes", "Pontoise"}  # banlieue de Paris, absentes de toute façon


def round_coords(x, n):
    if isinstance(x, (int, float)):
        return round(x, n)
    return [round_coords(c, n) for c in x]


def fetch(url):
    with urllib.request.urlopen(url, timeout=90) as r:
        return r.read()


def build_admin(url, out_name):
    g = json.loads(fetch(url))
    feats = []
    for f in g["features"]:
        code = f["properties"]["code"]
        feats.append({
            "type": "Feature",
            "id": code,
            "properties": {"nom": f["properties"]["nom"]},
            "geometry": {
                "type": f["geometry"]["type"],
                "coordinates": round_coords(f["geometry"]["coordinates"], 3),
            },
        })
    path = os.path.join(OUT, out_name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, separators=(",", ":"))
    print(f"{len(feats)} → {out_name} ({os.path.getsize(path)//1024} Ko)")


def build_cities():
    rows = zipfile.ZipFile(io.BytesIO(fetch(CITIES))).read("cities5000.txt").decode("utf-8").splitlines()
    best = {}  # nom -> entrée la plus peuplée
    for line in rows:
        c = line.split("\t")
        if c[8] != "FR" or c[7] == "PPLX" or any(ch.isdigit() for ch in c[1]):
            continue  # hors France, ou quartier (« Paris 15 Vaugirard »)
        name = NAMES.get(c[1], c[1])
        if name not in best or int(c[14]) > best[name]["pop"]:
            best[name] = {"name": name, "lat": round(float(c[4]), 4), "lng": round(float(c[5]), 4), "pop": int(c[14])}

    with open(os.path.join(OUT, "prefectures.json"), encoding="utf-8") as fh:
        prefs = {d["pref"] for d in json.load(fh).values()}
    missing = prefs - best.keys()
    assert missing <= SANS_VILLE, f"Préfectures introuvables : {missing - SANS_VILLE}"

    paris, cities = best["Paris"], []
    for c in sorted(best.values(), key=lambda x: -x["pop"]):
        if c is not paris and km(c, paris) < MIN_KM_PARIS:
            continue
        near = any(km(c, k) < MIN_KM for k in cities)
        if c["name"] in prefs or (c["pop"] >= MIN_POP and not near):
            cities.append(c)
    with open(os.path.join(OUT, "cities.json"), "w", encoding="utf-8") as fh:
        json.dump(cities, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(cities)} villes → cities.json")


def main():
    os.makedirs(OUT, exist_ok=True)
    build_admin(REGIONS, "regions.geojson")
    build_admin(DEPS, "departements.geojson")
    build_cities()


if __name__ == "__main__":
    main()
