"""Draw 40 stratified verification cases (seeded), spread across classes and countries."""
import json, os, random, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
WORK = os.path.join(ROOT, "cache", "work")
rng = random.Random(20261207)
QUOTA = dict(strong=6, misplaced=12, missing=14, duplicate=4, anomaly=4)

who = pd.read_excel(os.path.join(ROOT, "data/who/ssa_mfl_130219.xlsx"), sheet_name=0)
who.columns = ["country", "admin1", "name", "ftype", "ownership", "lat", "lon", "llsource"]
who["who_id"] = who.index + 2
W = who.set_index("who_id")
res = pd.read_csv(os.path.join(WORK, "who_match_results.csv.gz"))


def spread(items, key, n):
    """Round-robin over countries so no country dominates."""
    by = {}
    for it in items:
        by.setdefault(key(it), []).append(it)
    for v in by.values():
        rng.shuffle(v)
    keys = list(by); rng.shuffle(keys)
    out = []
    while len(out) < n and any(by.values()):
        for k in keys:
            if by[k] and len(out) < n:
                out.append(by[k].pop())
    return out


cases = []
osm_ll = {}
for f in os.listdir(os.path.join(ROOT, "cache/osm")):
    pass


def who_case(cid, cls, wid, extra=None):
    w = W.loc[wid]
    c = dict(case_id=cid, cls=cls, who_id=int(wid), country=w.country, who_name=w["name"], who_type=w.ftype,
             who_admin1=w.admin1, who_llsource=None if pd.isna(w.llsource) else w.llsource,
             who_lat=None if pd.isna(w.lat) else float(w.lat), who_lon=None if pd.isna(w.lon) else float(w.lon))
    c.update(extra or {})
    return c


# strong
s = res[res.cls == "strong"].to_dict("records")
for i, r in enumerate(spread(s, lambda r: r["country"], QUOTA["strong"])):
    cases.append(who_case(f"S{i+1:02d}", "strong", r["who_id"], dict(osm=r["osm"], dist_km=r["dist_km"], sim=r["sim"], radius=3000)))
# misplaced
mis = json.load(open(os.path.join(RES, "misplaced.geojson")))["features"]
for i, f in enumerate(spread(mis, lambda f: f["properties"]["iso3"], QUOTA["misplaced"])):
    p = f["properties"]
    cases.append(who_case(f"M{i+1:02d}", "misplaced", p["who_id"], dict(osm=p["osm"], osm_name=p["osm_name"], osm_lat=p["osm_lat"],
                                                                      osm_lon=p["osm_lon"], dist_km=p["distance_km"],
                                                                      auto_side_hint=p["auto_side_hint"], settlement_anchor=p.get("settlement_anchor"),
                                                                      radius=int(min(60000, p["distance_km"] * 1000 + 5000)))))
# missing
miss = []
for fn in os.listdir(RES):
    if fn.endswith("_missing.geojson"):
        miss += json.load(open(os.path.join(RES, fn)))["features"]
for i, f in enumerate(spread(miss, lambda f: f["properties"]["country"], QUOTA["missing"])):
    p = f["properties"]
    cases.append(who_case(f"X{i+1:02d}", "missing", p["who_id"], dict(hint=p.get("nearest_osm_health_feature_2km"),
                                                                    settlement=p.get("same_name_settlement"), radius=5000)))
# duplicates
dup = json.load(open(os.path.join(RES, "osm_duplicates.geojson")))["features"]
for i, f in enumerate(spread(dup, lambda f: f["properties"]["iso3"], QUOTA["duplicate"])):
    p = f["properties"]
    m0 = p["members"][0]
    cases.append(dict(case_id=f"D{i+1:02d}", cls="duplicate", country=p["iso3"], members=p["members"], pairs=p["pairs"],
                      osm_lat=m0["lat"], osm_lon=m0["lon"], who_lat=None))
# anomalies (exclude no_coordinates; prefer distinct anomaly types)
an = pd.read_csv(os.path.join(RES, "who_anomalies.csv"))
an = an[an.anomaly.isin(["outside_listed_country", "in_sea", "shared_coords_different_facility", "admin1_inconsistent_with_neighbours"])]
picked = []
for t in ["outside_listed_country", "in_sea", "shared_coords_different_facility", "admin1_inconsistent_with_neighbours"]:
    sub = an[an.anomaly == t]
    if len(sub):
        picked.append(sub.iloc[rng.randrange(len(sub))])
for i, a in enumerate(picked[:QUOTA["anomaly"]]):
    cases.append(who_case(f"A{i+1:02d}", "anomaly", int(a.who_id), dict(anomaly=a.anomaly, detail=a.detail, name_search=False)))
json.dump(cases, open(os.path.join(WORK, "cases.json"), "w"), ensure_ascii=False, indent=1)
print(len(cases), pd.Series([c["cls"] for c in cases]).value_counts().to_dict())
print(pd.Series([c["country"] for c in cases]).value_counts().to_dict())
