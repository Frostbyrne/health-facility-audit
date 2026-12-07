"""Polite per-country Overpass fetch of OSM health features, cached gzip-compressed.
One query at a time, >=5 s between queries, backoff on 429/504, timeout:300."""
import gzip, json, os, shutil, sys, time
import requests
sys.path.insert(0, os.path.dirname(__file__))
from countries import COUNTRIES

UA = "health-facility-audit/1.0 (https://github.com/Frostbyrne/health-facility-audit)"
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
CACHE = os.path.join(os.path.dirname(__file__), "..", "cache", "osm")
os.makedirs(CACHE, exist_ok=True)

Q = """[out:json][timeout:300];
area["ISO3166-1"="{iso2}"][admin_level=2]->.a;
(
  nwr["amenity"~"^(hospital|clinic|doctors|health_post)$"](area.a);
  nwr["healthcare"](area.a);
);
out center tags;"""


def free_mb():
    return shutil.disk_usage("/home").free / 1e6


def fetch(iso2):
    out = os.path.join(CACHE, f"{iso2}.json.gz")
    if os.path.exists(out):
        return "cached"
    while free_mb() < 300:
        print(f"  /home free space {free_mb():.0f} MB < 300 MB; pausing 120 s", flush=True)
        time.sleep(120)
    q = Q.format(iso2=iso2)
    delay = 30
    dead = set()
    for attempt in range(40):
        live = [e for e in ENDPOINTS if e not in dead] or ENDPOINTS
        ep = live[attempt % len(live)]
        try:
            r = requests.post(ep, data={"data": q}, headers={"User-Agent": UA}, timeout=360)
        except requests.RequestException as e:
            print(f"  {iso2} {ep} error {e}; sleep {delay}", flush=True)
            time.sleep(delay); delay = min(delay * 2, 300); continue
        if r.status_code == 200:
            try:
                d = r.json()
            except ValueError:
                if "osm3s_osm_base" in r.text or "No such file" in r.text:
                    dead.add(ep)  # mirror's database is down; stop alternating to it for this country
                print(f"  {iso2} {ep} 200 but non-JSON ({'db down' if ep in dead else r.text[:120]!r}); sleep {delay}", flush=True)
                time.sleep(delay); delay = min(delay * 2, 300); continue
            if "remark" in d and "error" in d.get("remark", "").lower():
                print(f"  {iso2} remark: {d['remark'][:200]}; sleep {delay}", flush=True)
                time.sleep(delay); delay = min(delay * 2, 300); continue
            d["_meta"] = {"endpoint": ep, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "query": q}
            with gzip.open(out + ".tmp", "wt", encoding="utf-8") as f:
                json.dump(d, f)
            os.replace(out + ".tmp", out)
            return f"{len(d['elements'])} elements from {ep} (osm3s ts {d.get('osm3s', {}).get('timestamp_osm_base')})"
        print(f"  {iso2} {ep} HTTP {r.status_code}; sleep {delay}", flush=True)
        time.sleep(delay); delay = min(delay * 2, 300)
    return "FAILED"


if __name__ == "__main__":
    iso2s = sorted({v[1] for v in COUNTRIES.values()})
    for iso2 in iso2s:
        t = time.time()
        res = fetch(iso2)
        print(f"{iso2}: {res} ({time.time() - t:.0f}s)", flush=True)
        if res != "cached":
            time.sleep(6)
