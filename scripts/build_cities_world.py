"""Génère data/cities_world.json : les villes du monde à placer.

La capitale de chaque pays, plus les villes choisies dans villes_monde.txt.
Les coordonnées viennent de GeoNames (CC-BY). Le script s'arrête si une ville est
introuvable ou à moins de 40 km d'une autre du même pays (un seul clic
validerait les deux).

Lancer :  uv run --no-project python scripts/build_cities_world.py
"""

import io
import json
import os
import urllib.request
import zipfile

from villes import km, ascii_, FR

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT = os.path.join(DATA, "cities_world.json")
CITIES = "https://download.geonames.org/export/dump/cities5000.zip"


def main():
    with urllib.request.urlopen(CITIES, timeout=120) as r:
        rows = zipfile.ZipFile(io.BytesIO(r.read())).read("cities5000.txt").decode().splitlines()
    by = {}
    for line in rows:
        c = line.split("\t")
        if c[7] != "PPLX":  # quartiers
            by.setdefault(c[8], []).append(c)

    chosen = {}
    for line in open(os.path.join(HERE, "villes_monde.txt"), encoding="utf-8"):
        if ":" in line and not line.startswith("#"):
            iso, names = line.split(":", 1)
            chosen[iso] = [n.strip() for n in names.split(",") if n.strip()]

    out, errors = [], []
    for country in json.load(open(os.path.join(DATA, "countries.json"), encoding="utf-8")):
        iso, kept = country["iso2"], []
        for i, entry in enumerate([country["capital"], *chosen.get(iso, [])]):
            name, _, source = entry.partition("=")
            source = ascii_(source or FR.get(name, name))
            hits = [c for c in by.get(iso, []) if source in map(ascii_, (c[1], c[2], *c[3].split(",")))]
            hits = [c for c in hits if c[7] == "PPLC"] or hits if i == 0 else hits
            if not hits:
                errors.append(f"{iso} {name} : introuvable")
                continue
            # nom exact d'abord, puis la plus peuplée
            c = max(hits, key=lambda c: (c[7] == "PPLC" and i == 0, int(c[14] or 0)))
            city = {
                "name": name, "iso3": country["iso3"], "country": country["name"],
                "lat": round(float(c[4]), 4), "lng": round(float(c[5]), 4),
                "pop": int(c[14] or 0),
            }
            errors += [f"{iso} {name} trop près de {k['name']}" for k in kept if km(city, k) < 40]
            kept.append(city)
        out += kept
    easy = chosen["FACILES"]
    errors += [f"facile inconnue : {n}" for n in easy if n not in {c["name"] for c in out}]
    assert not errors, "\n".join(errors)

    for c in out:
        if c["name"] in easy:
            c["easy"] = 1
    out.sort(key=lambda x: -x["pop"])
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out)} villes -> {OUT}")


if __name__ == "__main__":
    main()
