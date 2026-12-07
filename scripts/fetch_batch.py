"""Batched variant of fetch_osm.py for an overloaded Overpass: several countries per query (each country's
results are separated by a `make marker` element), so fewer queue slots are needed. Same politeness rules:
one query at a time, >=5 s between queries, exponential backoff on 429/502/504, timeout:300.
Writes the same per-country cache files (gzip, atomic rename)."""
import gzip, json, os, sys, time
import requests
sys.path.insert(0, os.path.dirname(__file__))
from countries import COUNTRIES
from fetch_osm import UA, ENDPOINTS, CACHE, free_mb

BLOCK = """area["ISO3166-1"="{iso2}"][admin_level=2]->.a;
(
  nwr["amenity"~"^(hospital|clinic|doctors|health_post)$"](area.a);
  nwr["healthcare"](area.a);
);
out center tags;
make marker iso="{iso2}";
out;
"""
BIG = {"NG", "TZ", "KE", "ZA", "UG", "CD"}


def run(group):
    q = "[out:json][timeout:300];\n" + "".join(BLOCK.format(iso2=i) for i in group)
    delay, dead = 30, set()
    for attempt in range(60):
        while free_mb() < 300:
            print("  free space < 300 MB; pausing", flush=True); time.sleep(120)
        live = [e for e in ENDPOINTS if e not in dead] or ENDPOINTS
        ep = live[attempt % len(live)]
        try:
            r = requests.post(ep, data={"data": q}, headers={"User-Agent": UA}, timeout=400)
        except requests.RequestException as e:
            print(f"  {group} {ep} error {e}; sleep {delay}", flush=True)
            time.sleep(delay); delay = min(delay * 2, 300); continue
        if r.status_code == 200:
            try:
                d = r.json()
            except ValueError:
                if "osm3s_osm_base" in r.text:
                    dead.add(ep)
                print(f"  {group} {ep} non-JSON; sleep {delay}", flush=True)
                time.sleep(delay); delay = min(delay * 2, 300); continue
            if "remark" in d and ("error" in d["remark"].lower() or "timed out" in d["remark"].lower()):
                print(f"  {group} remark {d['remark'][:150]}; sleep {delay}", flush=True)
                time.sleep(delay); delay = min(delay * 2, 300); continue
            # split by markers: elements before marker XX belong to XX
            cur, out = [], {}
            for e in d["elements"]:
                if e.get("type") == "marker":
                    out[e["tags"]["iso"]] = cur; cur = []
                else:
                    cur.append(e)
            if set(out) != set(group):
                print(f"  {group} incomplete markers {sorted(out)}; sleep {delay}", flush=True)
                time.sleep(delay); delay = min(delay * 2, 300); continue
            for iso2, els in out.items():
                dd = dict(version=d.get("version"), generator=d.get("generator"), osm3s=d.get("osm3s"), elements=els,
                          _meta={"endpoint": ep, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                 "query": BLOCK.format(iso2=iso2), "batched_with": group})
                p = os.path.join(CACHE, f"{iso2}.json.gz")
                with gzip.open(p + ".tmp", "wt", encoding="utf-8") as f:
                    json.dump(dd, f)
                os.replace(p + ".tmp", p)
                print(f"{iso2}: {len(els)} elements from {ep} batch (osm3s ts {d.get('osm3s', {}).get('timestamp_osm_base')})", flush=True)
            return True
        print(f"  {group} {ep} HTTP {r.status_code}; sleep {delay}", flush=True)
        time.sleep(delay); delay = min(delay * 2, 300)
    print(f"{group}: FAILED", flush=True)
    return False


if __name__ == "__main__":
    todo = sorted(i for i in {v[1] for v in COUNTRIES.values()} if not os.path.exists(os.path.join(CACHE, f"{i}.json.gz")))
    small = [i for i in todo if i not in BIG]
    groups = [small[k:k + 8] for k in range(0, len(small), 8)] + [[i] for i in todo if i in BIG]
    print("groups:", groups, flush=True)
    for g in groups:
        run(g)
        time.sleep(6)
    print("BATCHDONE", flush=True)
