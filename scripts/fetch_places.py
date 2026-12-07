"""Second polite pass: named settlement nodes per country (toponym anchors for side-of-error decisions)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import fetch_osm
fetch_osm.CACHE = os.path.join(os.path.dirname(__file__), "..", "cache", "places")
os.makedirs(fetch_osm.CACHE, exist_ok=True)
fetch_osm.Q = """[out:json][timeout:300];
area["ISO3166-1"="{iso2}"][admin_level=2]->.a;
node["place"~"^(city|town|village|hamlet|suburb|quarter|neighbourhood|locality|isolated_dwelling)$"]["name"](area.a);
out;"""
# plain out on nodes = id, lat, lon, tags
if __name__ == "__main__":
    import time
    from countries import COUNTRIES
    for iso2 in sorted({v[1] for v in COUNTRIES.values()}):
        t = time.time(); res = fetch_osm.fetch(iso2)
        print(f"{iso2}: {res} ({time.time()-t:.0f}s)", flush=True)
        if res != "cached":
            time.sleep(6)
