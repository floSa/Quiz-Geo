"""Génère data/usa/states.geojson (les 50 états américains).

Alaska et Hawaï sont dessinés en encart sous la Californie et le Texas, comme sur
les cartes scolaires : à leur vraie place, les 48 autres états seraient
minuscules. Washington D.C. et Porto Rico (pas des états) sont exclus. Noms en
français.

Source : PublicaMundi/MappingAPI (us-states.json, domaine public).
Lancer :  python scripts/build_usa.py
"""

import json
import math
import os
import urllib.request

SRC = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "data", "usa", "states.geojson"))

EXCLUDE = {"District of Columbia", "Puerto Rico"}

# Noms français des états qui diffèrent de l'anglais (les autres sont inchangés).
NOM_FR = {
    "California": "Californie",
    "Florida": "Floride",
    "Georgia": "Géorgie",
    "Louisiana": "Louisiane",
    "New Mexico": "Nouveau-Mexique",
    "North Carolina": "Caroline du Nord",
    "North Dakota": "Dakota du Nord",
    "South Carolina": "Caroline du Sud",
    "South Dakota": "Dakota du Sud",
    "Pennsylvania": "Pennsylvanie",
    "Virginia": "Virginie",
    "West Virginia": "Virginie-Occidentale",
    "Hawaii": "Hawaï",
}

# Encarts : (longitude, latitude d'origine), (longitude, latitude d'arrivée), échelle.
# Tout se fait en Web Mercator, la projection de la carte.
INSETS = {
    "Alaska": ((-153, 64), (-120.5, 26.5), 0.3),
    "Hawaii": ((-157.3, 20.6), (-107, 25.5), 1),
}


def round_coords(x, n=2):
    if isinstance(x, (int, float)):
        return round(x, n)
    return [round_coords(c, n) for c in x]


def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def inset(x, origin, target, k):
    if isinstance(x[0], (int, float)):
        y = merc(target[1]) + (merc(x[1]) - merc(origin[1])) * k
        lat = math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)
        return [target[0] + (x[0] - origin[0]) * k, lat]
    return [inset(c, origin, target, k) for c in x]


def main():
    with urllib.request.urlopen(SRC, timeout=60) as r:
        g = json.loads(r.read())
    feats = []
    for f in g["features"]:
        name = f["properties"]["name"]
        if name in EXCLUDE:
            continue
        coords = f["geometry"]["coordinates"]
        if name in INSETS:
            coords = inset(coords, *INSETS[name])
        feats.append({
            "type": "Feature",
            "id": name,  # identifiant interne = nom anglais (unique)
            "properties": {"nom": NOM_FR.get(name, name)},
            "geometry": {
                "type": f["geometry"]["type"],
                "coordinates": round_coords(coords),
            },
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh,
                  ensure_ascii=False, separators=(",", ":"))
    print(f"{len(feats)} états → {OUT} ({os.path.getsize(OUT)//1024} Ko)")


if __name__ == "__main__":
    main()
