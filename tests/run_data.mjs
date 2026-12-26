// Contrôle des données : pas de question injuste ni de réponse ambiguë.
// Lancer :  node tests/run_data.mjs   (ou : npm test)
import { readFileSync } from "node:fs";
import * as games from "../js/games.js";
import { migrate } from "../js/store.js";

const read = (f) => JSON.parse(readFileSync(new URL(`../data/${f}`, import.meta.url)));
let failures = 0;
function ok(bad, msg) {
  if (!bad.length) console.log("  ok  -", msg);
  else { console.error("  FAIL-", msg, bad.slice(0, 5)); failures++; }
}
const twins = (l) => l.filter((x, i) => l.indexOf(x) !== i);
const tooClose = (l, km) => l.flatMap((a, i) => l.slice(i + 1).filter((b) => games.distKm(a, b) < km).map((b) => `${a.name} / ${b.name}`));

const countries = read("countries.json");
const by = Object.fromEntries(countries.map((c) => [c.iso3, c]));
ok(twins(countries.map((c) => c.capital)), "capitales toutes différentes");
ok(countries.filter((c) => /City|Port of|^St\.|^South /.test(c.capital)).map((c) => c.capital), "capitales en français");
ok(countries.flatMap((c) => c.borders.filter((b) => !by[b].borders.includes(c.iso3)).map((b) => `${c.name} / ${by[b].name}`)), "frontières réciproques");

const world = read("cities_world.json");
ok(countries.filter((c) => !world.some((w) => w.iso3 === c.iso3 && w.name === c.capital)).map((c) => c.name), "villes du monde : toutes les capitales y sont");
ok(countries.flatMap((c) => tooClose(world.filter((w) => w.iso3 === c.iso3), 39)), "villes du monde : deux villes d'un pays jamais côte à côte");
ok(world.filter((w) => !by[w.iso3] || by[w.iso3].name !== w.country).map((w) => w.name), "villes du monde : nom du pays à jour");
ok(world.filter((w) => w.easy).length >= 100 ? [] : ["trop peu"], "villes du monde : au moins 100 villes faciles");

const fr = read("france/cities.json");
const paris = fr.find((c) => c.name === "Paris");
ok(fr.filter((c) => c !== paris && games.distKm(c, paris) < games.CITY_THRESHOLD_KM).map((c) => c.name), "villes de France : un clic sur Paris ne valide que Paris");
const prefs = Object.values(read("france/prefectures.json")).map((p) => p.pref);
ok(prefs.filter((p) => !fr.some((c) => c.name === p)).length <= 8 ? [] : prefs, "villes de France : préfectures présentes (sauf banlieue de Paris)");

const monuments = read("france/monuments.json");
ok(monuments.filter(games.inParis).length >= 40 && monuments.filter((m) => !games.inParis(m)).length >= 40 ? [] : ["déséquilibre"], "monuments : Paris et le reste de la France équilibrés");

const sizes = { world_city: world.length, ...Object.fromEntries(["river", "sea", "desert", "range", "peak"].map((s) => [s, read(`${s}s.json`).length])) };
ok(Object.keys(sizes).filter((s) => sizes[s] !== games.WORLD_TOTAL[s]), "totaux du tableau de bord (monde)");
ok(fr.length === games.FR_TOTALS.fr_city && monuments.length === games.FR_TOTALS.fr_monument ? [] : ["écart"], "totaux du tableau de bord (France)");
ok(read("usa/states.geojson").features.length === games.US_TOTAL.us_state ? [] : ["écart"], "50 états américains");

const moved = migrate({ "world_city:Seoul (Corée du Sud)": { m: 0.7 }, "flag:FRA": { m: 1 } });
ok(moved["world_city:Séoul (Corée du Sud)"]?.m === 0.7 && moved["flag:FRA"] && Object.keys(moved).length === 2 ? [] : ["perdue"], "progression reprise après une correction de nom");

if (failures) { console.error(`${failures} test(s) en échec`); process.exit(1); }
console.log("Tous les tests de données OK");
