"""Outils communs aux scripts qui choisissent des villes dans GeoNames."""

import math
import re
import unicodedata

# Nom affiché → nom GeoNames, quand GeoNames ne connaît pas la forme française.
FR = {"Tarawa-Sud": "Tarawa", "Koweït": "Kuwait City", "Cité du Vatican": "Vatican City"}


def ascii_(s):
    s = unicodedata.normalize("NFD", s.replace("ø", "o").replace("ł", "l").replace("Ł", "L"))
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def km(a, b):
    p, q = math.radians(a["lat"]), math.radians(b["lat"])
    s = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b["lng"] - a["lng"]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(s))
