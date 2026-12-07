"""Build results/summary.md from audit outputs."""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from countries import COUNTRIES, label

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
WORK = os.path.join(ROOT, "cache", "work")

res = pd.read_csv(os.path.join(WORK, "who_match_results.csv.gz"))
st = json.load(open(os.path.join(WORK, "osm_stats.json")))["osm_stats"]
an = pd.read_csv(os.path.join(RES, "who_anomalies.csv"))
mis = json.load(open(os.path.join(RES, "misplaced.geojson")))["features"]
dup = json.load(open(os.path.join(RES, "osm_duplicates.geojson")))["features"]
SPEC = ["outside_listed_country", "in_sea", "shared_coords_different_facility", "duplicate_name_same_coords",
        "default_coord_zero", "default_coord_whole_degree", "default_coord_country_centroid", "invalid_coord"]
who_n = pd.read_excel(os.path.join(ROOT, "data/who/ssa_mfl_130219.xlsx"), sheet_name=0)["Country"].value_counts()

rows = []
for c in sorted(COUNTRIES, key=lambda c: label(c)):
    lab = label(c); iso3, iso2, _ = COUNTRIES[c]
    r = res[res.country == c]
    s = st.get(iso2, {})
    if c == "Zanzibar":
        osm_n = s.get("zanzibar"); dupn = "(in TZA)"
    elif c == "Tanzania":
        osm_n = s.get("total", 0) - s.get("zanzibar", 0); dupn = s.get("dup_groups")
    else:
        osm_n = s.get("total"); dupn = s.get("dup_groups")
    matchable = (r.cls != "generic_name_only").sum()
    strong = (r.cls == "strong").sum()
    rows.append(dict(ISO3=lab, Country=c, WHO=int(who_n.get(c, 0)), WHO_located=len(r), OSM=osm_n,
                     strong=int(strong), strong_pct=round(100 * strong / len(r), 1) if len(r) else None,
                     weak=int((r.cls == "weak_match").sum()), missing=int((r.cls == "missing").sum()),
                     misplaced=sum(1 for f in mis if f["properties"]["who_id"] in set(r.who_id)),
                     osm_dup_groups=dupn, who_anomalies=int(an[(an.country == c) & an.anomaly.isin(SPEC)].who_id.nunique()),
                     admin1_incons=int(((an.country == c) & (an.anomaly == "admin1_inconsistent_with_neighbours")).sum()),
                     who_no_coords=int((an[(an.country == c)].anomaly == "no_coordinates").sum())))
t = pd.DataFrame(rows)
tot = dict(ISO3="**Total**", Country="", WHO=t.WHO.sum(), WHO_located=t.WHO_located.sum(),
           OSM=sum(v["total"] for v in st.values()), strong=t.strong.sum(),
           strong_pct=round(100 * t.strong.sum() / t.WHO_located.sum(), 1), weak=t.weak.sum(), missing=t.missing.sum(),
           misplaced=len(mis), osm_dup_groups=len(dup), who_anomalies=int(an[an.anomaly.isin(SPEC)].who_id.nunique()), admin1_incons=int((an.anomaly == "admin1_inconsistent_with_neighbours").sum()),
           who_no_coords=int((an.anomaly == "no_coordinates").sum()))
t.to_csv(os.path.join(RES, "per_country.csv"), index=False)
tt = pd.concat([t, pd.DataFrame([tot])])

hdr = ["ISO3", "Country", "WHO", "WHO located*", "OSM features", "Strong match", "Strong %", "Weak (0.6-0.8)",
       "Missing in OSM", "Misplaced pairs", "OSM dup groups", "WHO anomalies**", "WHO no coords", "Admin1 inconsistent***"]
lines = ["| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
for x in tt.itertuples():
    lines.append("| " + " | ".join(str(v) for v in (x.ISO3, x.Country, x.WHO, x.WHO_located, x.OSM, x.strong, x.strong_pct,
                                                     x.weak, x.missing, x.misplaced, x.osm_dup_groups, x.who_anomalies, x.who_no_coords, x.admin1_incons)) + " |")
cls = res.cls.value_counts()
ac = an.anomaly.value_counts()
ts = sorted({v.get("ts") for v in st.values() if v.get("ts")})
eps = pd.Series([v.get("endpoint") for v in st.values()]).value_counts().to_dict()
open(os.path.join(WORK, "table.md"), "w").write("\n".join(lines))
json.dump(dict(cls=cls.to_dict(), anomalies=ac.to_dict(), osm_ts=[ts[0], ts[-1]] if ts else None, endpoints=eps,
               totals={k: (int(v) if not isinstance(v, str) else v) for k, v in tot.items()}),
          open(os.path.join(WORK, "headline.json"), "w"), indent=1, default=str)
print("\n".join(lines[-1:]))
print(cls); print(ac); print(ts[:1], ts[-1:], eps)
