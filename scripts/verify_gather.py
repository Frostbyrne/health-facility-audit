"""Gather metadata dossiers for hand verification (no imagery).
Per case: Nominatim reverse (1 req/s) at WHO point and OSM point, Overpass name search (any tag) around the WHO point,
NE admin-1 at each point. Output: cache/work/dossiers.json"""
import json, os, re, sys, time
import requests
from unidecode import unidecode
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from normalize import distinctive

UA = "health-facility-audit/1.0 (https://github.com/Frostbyrne/health-facility-audit)"
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, "cache", "work")
OUT = os.path.join(WORK, "dossiers.json")
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
_last = {"nom": 0.0, "ovp": 0.0}


def nominatim(lat, lon, zoom=14):
    wait = 1.1 - (time.time() - _last["nom"])
    if wait > 0:
        time.sleep(wait)
    _last["nom"] = time.time()
    try:
        r = requests.get("https://nominatim.openstreetmap.org/reverse",
                         params=dict(lat=lat, lon=lon, format="jsonv2", zoom=zoom, addressdetails=1, **{"accept-language": "en"}),
                         headers={"User-Agent": UA}, timeout=60)
        j = r.json()
        return dict(display=j.get("display_name"), address=j.get("address"))
    except Exception as e:
        return dict(error=str(e))


def overpass(q):
    for attempt in range(6):
        wait = 6 - (time.time() - _last["ovp"])
        if wait > 0:
            time.sleep(wait)
        _last["ovp"] = time.time()
        ep = OVERPASS[attempt % 2]
        try:
            r = requests.post(ep, data={"data": q}, headers={"User-Agent": UA}, timeout=200)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(20 * (attempt + 1))
    return {"elements": [], "error": "overpass failed"}


def name_search(lat, lon, name, radius=5000):
    """Nominatim free-text search for the distinctive token inside a bounded box (any OSM tag, 1 req/s).
    Kept off Overpass so it never competes with the extract fetcher."""
    toks = [t for t in distinctive(name).split() if len(t) >= 3]
    if not toks:
        return {}
    q = " ".join(toks)
    dlat = radius / 111000.0
    import math
    dlon = radius / (111000.0 * max(math.cos(math.radians(lat)), 0.2))
    wait = 1.1 - (time.time() - _last["nom"])
    if wait > 0:
        time.sleep(wait)
    _last["nom"] = time.time()
    try:
        r = requests.get("https://nominatim.openstreetmap.org/search",
                         params=dict(q=q, format="jsonv2", limit=20, bounded=1, extratags=1, addressdetails=0,
                                     viewbox=f"{lon-dlon},{lat+dlat},{lon+dlon},{lat-dlat}", **{"accept-language": "en"}),
                         headers={"User-Agent": UA}, timeout=60)
        hits = [dict(osm=f"{h['osm_type']}/{h['osm_id']}", name=h.get("name"), cls=f"{h.get('category')}={h.get('type')}",
                     lat=float(h["lat"]), lon=float(h["lon"]), display=h.get("display_name"), extratags=h.get("extratags"))
                for h in r.json()]
        return dict(query=q, hits=hits)
    except Exception as e:
        return dict(query=q, error=str(e))


if __name__ == "__main__":
    cases = json.load(open(os.path.join(WORK, "cases.json")))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for c in cases:
        cid = c["case_id"]
        if cid in done:
            continue
        d = dict(case=c)
        if c.get("who_lat") is not None:
            d["nom_who"] = nominatim(c["who_lat"], c["who_lon"])
            if c.get("name_search", True):
                d["search_who"] = name_search(c["who_lat"], c["who_lon"], c["who_name"], c.get("radius", 5000))
        if c.get("osm_lat") is not None:
            d["nom_osm"] = nominatim(c["osm_lat"], c["osm_lon"])
        done[cid] = d
        json.dump(done, open(OUT, "w"), ensure_ascii=False, indent=1)
        print(cid, "ok", flush=True)
