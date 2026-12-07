"""List cached OSM health features within R km of each missing case (any name), plus fuzzy token hits within 10 km."""
import json, gzip, os, sys
import numpy as np
from rapidfuzz import fuzz
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from countries import COUNTRIES
from normalize import distinctive
from audit import hav
D = json.load(open(os.path.join(ROOT, "cache/work/dossiers.json")))
cache = {}
for cid, d in D.items():
    c = d["case"]
    if not cid.startswith(sys.argv[1] if len(sys.argv) > 1 else "X") or c.get("who_lat") is None:
        continue
    iso2 = COUNTRIES[c["country"]][1]
    if iso2 not in cache:
        cache[iso2] = json.load(gzip.open(os.path.join(ROOT, "cache/osm", f"{iso2}.json.gz"), "rt"))["elements"]
    els = cache[iso2]
    lat = np.array([e.get("lat", e.get("center", {}).get("lat")) for e in els], float)
    lon = np.array([e.get("lon", e.get("center", {}).get("lon")) for e in els], float)
    dist = hav(c["who_lat"], c["who_lon"], lat, lon)
    dn = distinctive(c["who_name"])
    print("=" * 80); print(cid, c["who_name"], "| dn:", dn)
    for i in np.argsort(dist)[:8]:
        if dist[i] > 3: break
        t = els[i].get("tags", {})
        print(f"   {dist[i]:.2f} km {els[i]['type']}/{els[i]['id']} {t.get('name')!r} amenity={t.get('amenity')} hc={t.get('healthcare')}")
    for i in np.nonzero(dist < 15)[0]:
        t = els[i].get("tags", {})
        nm = " ".join(v for k, v in t.items() if "name" in k)
        if dn and nm and fuzz.partial_ratio(dn, distinctive(nm)) >= 80 and dist[i] > 0:
            print(f"   FUZZY {dist[i]:.2f} km {els[i]['type']}/{els[i]['id']} {nm!r} amenity={t.get('amenity')} hc={t.get('healthcare')}")
