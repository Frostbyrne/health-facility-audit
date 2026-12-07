import json, gzip, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from countries import COUNTRIES
D = json.load(open(os.path.join(ROOT, "cache/work/dossiers.json")))
osm = {}
def tags(url):
    if not url: return None
    t, i = url.rstrip("/").split("/")[-2:]
    if not osm:
        for f in os.listdir(os.path.join(ROOT, "cache/osm")):
            for e in json.load(gzip.open(os.path.join(ROOT, "cache/osm", f), "rt"))["elements"]:
                osm[f"{e['type']}/{e['id']}"] = e.get("tags", {})
    tg = osm.get(f"{t}/{i}", {})
    return {k: v for k, v in tg.items() if k.split(":")[0] in ("name","alt_name","official_name","amenity","healthcare","operator","source","wikidata","addr","health_facility","is_in","note","ref","old_name","building")}
pref = sys.argv[1] if len(sys.argv) > 1 else ""
for cid, d in D.items():
    if not cid.startswith(pref): continue
    c = d["case"]
    print("=" * 100); print(cid, c["cls"], c.get("country"), "|", c.get("who_name"), "|", c.get("who_type"), "| Admin1:", c.get("who_admin1"), "| ll:", c.get("who_llsource"), c.get("who_lat"), c.get("who_lon"))
    for k in ("osm", "osm_name", "dist_km", "sim", "auto_side_hint", "settlement_anchor", "hint", "settlement", "anomaly", "detail"):
        if c.get(k) is not None: print(f"  {k}: {c[k]}")
    if c.get("osm"): print("  OSM tags:", tags(c["osm"]))
    if c.get("hint"): print("  hint tags:", tags(c["hint"]["osm"]))
    if c.get("members"):
        for m in c["members"]: print("  member:", m["osm"], m["name"], m["lat"], m["lon"], tags(m["osm"]))
        for p in c["pairs"]: print("  pair:", p)
    for k in ("nom_who", "nom_osm"):
        if k in d: print(f"  {k}:", (d[k].get("display") or d[k].get("error")))
    s = d.get("search_who")
    if s:
        print("  search", s.get("query"), "->")
        for h in (s.get("hits") or [])[:10]: print("     ", h["osm"], h["cls"], "|", h["name"], "|", round(h["lat"],5), round(h["lon"],5), "|", (h.get("display") or "")[:80])
