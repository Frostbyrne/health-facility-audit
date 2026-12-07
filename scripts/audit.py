"""Facility-level audit: WHO/KEMRI-Wellcome SSA public health facility list (Maina et al. 2019) vs OSM."""
import csv, gzip, json, math, os, sys, time
from collections import defaultdict
import numpy as np
import pandas as pd
import shapefile
from rapidfuzz import fuzz, process
from shapely.geometry import Point, shape
from shapely.ops import nearest_points, unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from countries import COUNTRIES, label
from normalize import distinctive, full_norm, num_conflict

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
WORK = os.path.join(ROOT, "cache", "work")
os.makedirs(RES, exist_ok=True); os.makedirs(WORK, exist_ok=True)

R_EARTH = 6371.0088


def free_wait():
    import shutil
    while shutil.disk_usage("/home").free < 300e6:
        print("/home free < 300 MB; pausing 120 s", flush=True); time.sleep(120)


def atomic_json(obj, path, **kw):
    free_wait()
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f, **kw)
    os.replace(path + ".tmp", path)


def atomic_csv(df, path, **kw):
    free_wait()
    tmp = path + ".tmp" + (".gz" if path.endswith(".gz") else "")
    df.to_csv(tmp, **kw)
    os.replace(tmp, path)


def hav(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(a))


# ---------------------------------------------------------------- WHO
def load_who():
    d = pd.read_excel(os.path.join(ROOT, "data/who/ssa_mfl_130219.xlsx"), sheet_name=0)
    d.columns = ["country", "admin1", "name", "ftype", "ownership", "lat", "lon", "llsource"]
    d["who_id"] = d.index + 2  # spreadsheet row number
    d["name"] = d["name"].astype(str).str.strip()
    d["iso3"] = d.country.map(lambda c: COUNTRIES[c][0])
    d["iso2"] = d.country.map(lambda c: COUNTRIES[c][1])
    d["label"] = d.country.map(label)
    d["dname"] = d.name.map(distinctive)
    d["fname"] = d.name.map(full_norm)
    return d


# ---------------------------------------------------------------- OSM
NAME_KEYS = ["name", "name:en", "name:fr", "name:pt", "official_name", "alt_name", "old_name", "short_name", "loc_name"]


def load_osm(iso2):
    with gzip.open(os.path.join(ROOT, "cache/osm", f"{iso2}.json.gz"), "rt", encoding="utf-8") as f:
        d = json.load(f)
    rows = []
    for e in d["elements"]:
        if "lat" in e:
            lat, lon = e["lat"], e["lon"]
        elif "center" in e:
            lat, lon = e["center"]["lat"], e["center"]["lon"]
        else:
            continue
        t = e.get("tags", {})
        names = []
        for k in NAME_KEYS:
            if k in t:
                names += [n.strip() for n in t[k].split(";") if n.strip()]
        rows.append(dict(osm_type=e["type"], osm_id=e["id"], lat=lat, lon=lon, tags=t,
                         name=t.get("name", ""), names=names,
                         dnames=sorted({distinctive(n) for n in names} - {""}),
                         fnames=sorted({full_norm(n) for n in names} - {""})))
        rows[-1]["tier"] = osm_tier(rows[-1])
    ts = d.get("osm3s", {}).get("timestamp_osm_base")
    return rows, ts, d.get("_meta", {})


def load_places(iso2):
    path = os.path.join(ROOT, "cache/places", f"{iso2}.json.gz")
    if not os.path.exists(path):
        return None
    with gzip.open(path, "rt", encoding="utf-8") as f:
        d = json.load(f)
    idx = defaultdict(list)
    for e in d["elements"]:
        if "lat" not in e:
            continue
        t = e.get("tags", {})
        for k in ("name", "alt_name", "old_name", "name:en", "name:fr"):
            for n in t.get(k, "").split(";"):
                dn = distinctive(n)
                if dn:
                    idx[dn].append((e["lat"], e["lon"], t.get("name"), t.get("place"), e["id"]))
    return idx


def place_anchor(pidx, dname, lat, lon, km=60.0):
    """Nearest OSM settlement whose (distinctive) name equals the facility's distinctive name."""
    if pidx is None or not dname:
        return None
    best = None
    cands = list(pidx.get(dname, []))
    toks = dname.split()
    if len(toks) > 1:  # also try each long token (e.g. 'sabon garin ushe' -> 'ushe')
        for tkn in toks:
            if len(tkn) >= 5:
                cands += pidx.get(tkn, [])
    for (a, b, nm, pl, pid) in cands:
        d = float(hav(lat, lon, a, b))
        if d <= km and (best is None or d < best["dist_km"]):
            best = dict(name=nm, place=pl, lat=a, lon=b, dist_km=round(d, 2), osm=f"https://www.openstreetmap.org/node/{pid}")
    return best


class Grid:
    def __init__(self, lats, lons, cell=0.25):
        self.cell = cell
        self.lats, self.lons = np.asarray(lats), np.asarray(lons)
        self.g = defaultdict(list)
        for i, (a, b) in enumerate(zip(self.lats, self.lons)):
            self.g[(int(math.floor(a / cell)), int(math.floor(b / cell)))].append(i)

    def near(self, lat, lon, km):
        nlat = int(math.ceil(km / 111.0 / self.cell))
        nlon = int(math.ceil(km / (111.0 * max(math.cos(math.radians(lat)), 0.2)) / self.cell))
        ci, cj = int(math.floor(lat / self.cell)), int(math.floor(lon / self.cell))
        idx = []
        for i in range(ci - nlat, ci + nlat + 1):
            for j in range(cj - nlon, cj + nlon + 1):
                idx += self.g.get((i, j), [])
        if not idx:
            return np.array([], int), np.array([])
        idx = np.array(idx)
        dist = hav(lat, lon, self.lats[idx], self.lons[idx])
        m = dist <= km
        return idx[m], dist[m]


def sim_matrix(qd, cands):
    """Similarity of one WHO distinctive string vs list of lists of OSM distinctive strings."""
    if not qd:
        return np.zeros(len(cands))
    flat, owner = [], []
    for i, dn in enumerate(cands):
        for s in dn:
            flat.append(s); owner.append(i)
    out = np.zeros(len(cands))
    if not flat:
        return out
    sc = process.cdist([qd], flat, scorer=fuzz.token_sort_ratio, workers=1)[0] / 100.0
    for k in np.nonzero(sc >= 0.6)[0]:
        if num_conflict(qd, flat[k]):
            sc[k] = min(sc[k], 0.5)
    np.maximum.at(out, np.array(owner), sc)
    return out


# ---------------------------------------------------------------- polygons
def load_ne():
    r = shapefile.Reader(os.path.join(ROOT, "data/ne/x/ne_10m_admin_0_countries.shp"), encoding="utf-8")
    flds = [f[0] for f in r.fields[1:]]
    polys = {}
    labels = {}
    for sr in r.iterShapeRecords():
        rec = dict(zip(flds, sr.record))
        g = shape(sr.shape.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        polys[rec["ADM0_A3"]] = (rec["ADMIN"], g)
        labels[rec["ADM0_A3"]] = (rec["LABEL_Y"], rec["LABEL_X"])
    return polys, labels


def load_ne_admin1(iso3s):
    r = shapefile.Reader(os.path.join(ROOT, "data/ne/a1/ne_10m_admin_1_states_provinces.shp"), encoding="utf-8")
    flds = [f[0] for f in r.fields[1:]]
    out = []
    for sr in r.iterShapeRecords():
        rec = dict(zip(flds, sr.record))
        if rec["adm0_a3"] in iso3s or rec["adm0_a3"] in ("SDS", "SOL"):
            g = shape(sr.shape.__geo_interface__)
            if not g.is_valid:
                g = g.buffer(0)
            out.append((rec["adm0_a3"], rec["name"], g))
    return out


def km_to_geom(lat, lon, geom):
    p = Point(lon, lat)
    q = nearest_points(p, geom)[1]
    return float(hav(lat, lon, q.y, q.x))


# ---------------------------------------------------------------- tagging suggestion
def suggest_tags(ftype, name, ownership):
    t = (ftype or "").lower()
    if "hospital" in t or "hôpital" in t or "hopital" in t:
        tags = {"amenity": "hospital", "healthcare": "hospital"}
    elif any(k in t for k in ("dispensary", "dispensaire", "clinic", "clinique", "centre", "center", "centro", "médical", "medical")):
        tags = {"amenity": "clinic", "healthcare": "clinic"}
    elif any(k in t for k in ("post", "poste", "posto", "hut", "case de santé", "station", "unité", "unit")):
        tags = {"amenity": "clinic", "healthcare": "clinic"}  # lowest-tier primary care; see summary.md
    else:
        tags = {"amenity": "clinic", "healthcare": "clinic"}
    tags["name"] = name
    o = (ownership or "")
    if isinstance(o, str) and o.strip():
        ol = o.lower()
        if "govt" in ol or "moh" in ol or "government" in ol:
            tags["operator:type"] = "government"
        elif "fbo" in ol:
            tags["operator:type"] = "religious"
        elif "ngo" in ol or "cbo" in ol:
            tags["operator:type"] = "ngo"
    return tags


HOSP_WORDS = ("hospital", "hôpital", "hopital", "hospitali")
PRIMARY_HC = {"clinic", "centre", "doctor", "health_post", "birthing_centre", "community_health_worker"}
FACILITY_HC = PRIMARY_HC | {"hospital"}


def who_tier(ftype, name):
    t = f"{ftype} {name}".lower()
    return "hospital" if any(w in t for w in HOSP_WORDS) else "primary"


PRIMARY_WORDS = ("centre de sante", "centro de saude", "health cent", "health post", "dispensa", "clinic", "csps", "cds ", "csi ",
                 "poste de sante", "posto de saude", "health hut", "case de sante", "cscom", "csb", "phc", "chps", "zahanati")


def osm_tier(o):
    t = o["tags"]
    nm = " " + " ".join(o["names"]).lower() + " "
    from unidecode import unidecode
    nm = unidecode(nm)
    has_h = any(w in nm for w in ("hospital", "hopital", "hospitali"))
    has_p = any(w in nm for w in PRIMARY_WORDS)
    if has_h != has_p:  # name decides when it is unambiguous (many CSPS are mis-tagged amenity=hospital)
        return "hospital" if has_h else "primary"
    if t.get("amenity") == "hospital" or t.get("healthcare") == "hospital" or any(w in " ".join(o["names"]).lower() for w in HOSP_WORDS):
        return "hospital"
    if t.get("amenity") in ("clinic", "doctors", "health_post") or t.get("healthcare") in PRIMARY_HC:
        return "primary"
    return "other"  # pharmacy, lab, dentist, ...


import re as _re
_POST = _re.compile(r"health post|poste de sante|postes de sante|posto de saude|health hut|case de sante|\bcsb ?(i|1)\b|\bhp\b")
_CENTRE = _re.compile(r"health cent|centre de sante|centro de saude|\bcsb ?(ii|2)\b|\bcscom\b|\bcsps\b|\bcsi\b|\bcds\b|\bphc\b|\bhc\b")


def level(text):
    from unidecode import unidecode
    t = unidecode(str(text)).lower()
    if any(w in t for w in HOSP_WORDS):
        return "hospital"
    p, c = bool(_POST.search(t)), bool(_CENTRE.search(t))
    if p != c:
        return "post" if p else "centre"
    return None


def compatible(wt, o):
    ot = o["tier"]
    return ot == wt


def is_facility(o):
    t = o["tags"]
    return t.get("amenity") in ("hospital", "clinic", "doctors", "health_post") or t.get("healthcare") in FACILITY_HC


def osm_url(o):
    return f"https://www.openstreetmap.org/{o['osm_type']}/{o['osm_id']}"


def gj_point(lat, lon, props):
    return {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 7), round(lat, 7)]}, "properties": props}


def nice(x):
    if isinstance(x, float) and math.isnan(x):
        return None
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    return x


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    who = load_who()
    polys, ne_labels = load_ne()
    ne_names = {k: v[0] for k, v in polys.items()}
    all_geoms = [v[1] for v in polys.values()]
    all_codes = list(polys.keys())
    tree = STRtree(all_geoms)
    country_geom = {c: unary_union([polys[a][1] for a in v[2]]) for c, v in COUNTRIES.items()}
    country_prep = {c: prep(g) for c, g in country_geom.items()}
    a1 = load_ne_admin1({v[2][0] for v in COUNTRIES.values()})
    a1_tree = STRtree([g for _, _, g in a1])

    def admin1_at(lat, lon):
        p = Point(lon, lat)
        for i in a1_tree.query(p, predicate="within"):
            return a1[i][1]
        return None

    def country_at(lat, lon):
        p = Point(lon, lat)
        for i in tree.query(p, predicate="within"):
            return all_codes[i]
        return None

    # ---------------- WHO anomalies
    anomalies = []
    sp = os.path.join(WORK, "sea_check_z17.json")
    sea_z17 = json.load(open(sp)) if os.path.exists(sp) else {}
    LAND_KEYS = ("road", "hamlet", "village", "town", "city", "suburb", "neighbourhood", "island", "isolated_dwelling",
                 "locality", "building", "amenity", "residential")

    def add_anom(r, kind, detail):
        anomalies.append(dict(who_id=r.who_id, country=r.country, admin1=r.admin1, name=r.name, ftype=r.ftype,
                              lat=r.lat, lon=r.lon, llsource=r.llsource, anomaly=kind, detail=detail))

    has = who.lat.notna() & who.lon.notna()
    for r in who[~has].itertuples():
        add_anom(r, "no_coordinates", "Lat/Long blank in source")
    located = who[has].copy()
    print(f"WHO {len(who)} rows, {len(located)} with coordinates", flush=True)

    for r in located.itertuples():
        lat, lon = float(r.lat), float(r.lon)
        if lat == 0 and lon == 0:
            add_anom(r, "default_coord_zero", "0,0")
            continue
        if abs(lat) > 90 or abs(lon) > 180:
            add_anom(r, "invalid_coord", f"{lat},{lon}")
            continue
        if float(lat).is_integer() and float(lon).is_integer():
            add_anom(r, "default_coord_whole_degree", f"{lat},{lon}")
        for a in COUNTRIES[r.country][2]:
            ly, lx = ne_labels[a]
            dc = float(hav(lat, lon, ly, lx))
            cen = polys[a][1].centroid
            dcen = float(hav(lat, lon, cen.y, cen.x))
            if min(dc, dcen) < 1.0:
                add_anom(r, "default_coord_country_centroid",
                         f"{min(dc, dcen):.2f} km from {'NE label point' if dc < dcen else 'polygon centroid'} of {ne_names[a]}")
        p = Point(lon, lat)
        if not country_prep[r.country].contains(p):
            dkm = km_to_geom(lat, lon, country_geom[r.country])
            if dkm > 2.0:
                fixes = [lbl for lbl, (y, x) in (("swapping lat/lon", (lon, lat)), ("flipping the latitude sign", (-lat, lon)),
                                                 ("flipping the longitude sign", (lat, -lon)))
                         if abs(y) <= 90 and country_prep[r.country].contains(Point(x, y))]
                fixtxt = ("; " + " or ".join(fixes) + " puts it inside the listed country") if fixes else ""
                inside = country_at(lat, lon)
                if inside is None:
                    near_i = tree.nearest(p)
                    dland = km_to_geom(lat, lon, all_geoms[near_i])
                    if dland > 1.0:
                        z = sea_z17.get(str(r.who_id))
                        a = (z or {}).get("address") or {}
                        onland = [k for k in LAND_KEYS if k in a]
                        if onland:  # NE 10m coastline too coarse (islands, Mombasa, Conakry peninsula); OSM puts it in a settlement
                            add_anom(r, "coastline_doubt_ne_only", f"NE 10m: {dland:.1f} km offshore, but OSM reverse geocode (zoom 17) gives "
                                     f"{', '.join(str(a[k]) for k in onland[:2])}; probably an island/coast missing from NE 10m (not counted)")
                            inside = "SEA"
                            continue
                        add_anom(r, "in_sea", f"{dland:.1f} km from nearest land ({ne_names[all_codes[near_i]]}); {dkm:.1f} km outside {r.country}" + fixtxt)
                        inside = "SEA"
                if inside != "SEA":
                    det = f"{dkm:.1f} km outside {r.country}; point lies in {ne_names.get(inside, 'no country polygon') if inside else 'no country polygon'}"
                    det += fixtxt
                    add_anom(r, "outside_listed_country", det)
    # duplicate coordinates
    located["ck"] = list(zip(located.lat.round(6), located.lon.round(6)))
    for ck, g in located.groupby("ck"):
        if len(g) < 2:
            continue
        nn = g.fname.nunique()
        for r in g.itertuples():
            same = g[(g.fname == r.fname) & (g.who_id != r.who_id)]
            if len(same):
                add_anom(r, "duplicate_name_same_coords", f"same name as row(s) {','.join(map(str, same.who_id))} at {ck[0]},{ck[1]}")
            others = g[(g.fname != r.fname)]
            if len(others):
                add_anom(r, "shared_coords_different_facility",
                         f"{len(g)} records / {nn} distinct names share {ck[0]},{ck[1]} (e.g. row {others.who_id.iloc[0]}: {others.name.iloc[0]})")
    anom_df = pd.DataFrame(anomalies)
    atomic_csv(anom_df, os.path.join(RES, "who_anomalies.csv"), index=False, quoting=csv.QUOTE_MINIMAL)
    bad_coord_ids = set(anom_df[anom_df.anomaly.isin(["default_coord_zero", "invalid_coord", "in_sea"])].who_id)
    print(f"anomalies: {len(anom_df)} rows, {anom_df.who_id.nunique()} facilities ({time.time()-t0:.0f}s)", flush=True)

    # ---------------- matching per OSM extract
    results = []      # per WHO record
    misplaced = []
    dup_features = []
    osm_stats = {}
    missing_by_iso3 = defaultdict(list)
    places = {}
    osm_ts = {}
    for iso2 in sorted(who.iso2.unique()):
        path = os.path.join(ROOT, "cache/osm", f"{iso2}.json.gz")
        if not os.path.exists(path):
            print(f"!! no OSM extract for {iso2}", flush=True)
            continue
        osm, ts, meta = load_osm(iso2)
        places[iso2] = load_places(iso2)
        osm_ts[iso2] = ts
        named = [o for o in osm if o["dnames"]]
        grid_all = Grid([o["lat"] for o in osm], [o["lon"] for o in osm])
        grid = Grid([o["lat"] for o in named], [o["lon"] for o in named])
        wsub = who[(who.iso2 == iso2) & has & ~who.who_id.isin(bad_coord_ids)]
        # pass 1: candidates
        recs = []
        for r in wsub.itertuples():
            lat, lon = float(r.lat), float(r.lon)
            idx, dist = grid.near(lat, lon, 50.0)
            s = sim_matrix(r.dname, [named[i]["dnames"] for i in idx]) if len(idx) else np.array([])
            recs.append((r, idx, dist, s))
        strong_owner = {}
        comp_cache = {}
        for r, idx, dist, s in recs:
            wt = who_tier(r.ftype, r.name)
            comp_cache[r.who_id] = np.array([compatible(wt, named[int(i)]) for i in idx], bool) if len(idx) else np.array([], bool)
            m = (dist <= 2.0) & (s >= 0.8) & comp_cache[r.who_id]
            if m.any():
                k = np.lexsort((dist[m], -s[m]))[0]
                strong_owner.setdefault(int(idx[m][k]), r.who_id)
        # pass 2: classify
        wgrid_c = Grid(wsub.lat.values.astype(float), wsub.lon.values.astype(float))
        wsub_ids = wsub.who_id.values
        wsub_d = list(wsub.dname.values)
        for r, idx, dist, s in recs:
            lat, lon = float(r.lat), float(r.lon)
            row = dict(who_id=r.who_id, country=r.country, label=r.label, iso3=r.iso3, cls=None, osm=None, dist_km=None, sim=None)
            if not r.dname:
                row["cls"] = "generic_name_only"
                results.append(row); continue
            comp = comp_cache[r.who_id]
            m = (dist <= 2.0) & (s >= 0.8) & comp
            if m.any():
                k = np.lexsort((dist[m], -s[m]))[0]
                o = named[int(idx[m][k])]
                row.update(cls="strong", osm=osm_url(o), dist_km=float(dist[m][k]), sim=float(s[m][k]))
                results.append(row); continue
            near06 = ((dist <= 2.0) & (s >= 0.6)).any()
            not_taken = np.array([strong_owner.get(int(i), r.who_id) == r.who_id for i in idx], bool) if len(idx) else np.array([], bool)
            mm = (dist > 2.0) & (s >= 0.9) & not_taken & comp
            if mm.any() and not near06:
                # uniqueness guard: common names (Grace de Dieu, Bethesda, ...) are collisions, not misplacements
                n_osm = int(((s >= 0.9)).sum())
                wi, wd = wgrid_c.near(lat, lon, 50.0)
                wi = wi[wsub_ids[wi] != r.who_id]
                n_who = int((sim_matrix(r.dname, [[wsub_d[i]] for i in wi]) >= 0.9).sum()) if len(wi) else 0
                k0 = np.lexsort((dist[mm], -s[mm]))[0]
                o0 = named[int(idx[mm][k0])]
                lw, lo = level(f"{r.ftype} {r.name}"), level(" ".join(o0["names"]))
                level_conflict = lw is not None and lo is not None and lw != lo
                if n_osm > 1 or n_who > 0 or level_conflict:
                    row.update(cls="ambiguous_name", sim=float(s[mm].max()))
                    results.append(row); continue
                k = np.lexsort((dist[mm], -s[mm]))[0]
                o = named[int(idx[mm][k])]
                d_km, sv = float(dist[mm][k]), float(s[mm][k])
                row.update(cls="misplaced", osm=osm_url(o), dist_km=d_km, sim=sv)
                results.append(row)
                misplaced.append(dict(r=r, o=o, d=d_km, s=sv))
                continue
            exact50 = ((s >= 0.999) & not_taken).any()
            if not near06 and not exact50:
                row["cls"] = "missing"
                # nearest OSM health feature of any kind (named or not) for context
                ia, da = grid_all.near(lat, lon, 2.0)
                if len(ia):
                    keep = np.array([is_facility(osm[int(i)]) for i in ia], bool)
                    ia, da = ia[keep], da[keep]
                hint = None
                if len(ia):
                    j = int(np.argmin(da)); o = osm[int(ia[j])]
                    hint = dict(osm=osm_url(o), dist_m=round(float(da[j]) * 1000), name=o["name"] or None,
                                amenity=o["tags"].get("amenity"), healthcare=o["tags"].get("healthcare"))
                row["hint"] = hint
                results.append(row)
                missing_by_iso3[r.iso3].append((r, hint, place_anchor(places[iso2], r.dname, lat, lon, 50.0)))
                continue
            row["cls"] = "weak_match"  # 0.6<=sim<0.8 within 2 km, or name match with facility-type conflict
            if len(idx):
                mw = (dist <= 2.0) & (s >= 0.6)
                if mw.any():
                    k = np.lexsort((dist[mw], -s[mw]))[0]
                    o = named[int(idx[mw][k])]
                    row.update(osm=osm_url(o), dist_km=float(dist[mw][k]), sim=float(s[mw][k]))
            results.append(row)

        # ---------------- OSM duplicates
        n = len(osm)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        reason = {}
        for i, o in enumerate(osm):
            if not o["dnames"]:
                continue
            idx, dist = grid_all.near(o["lat"], o["lon"], 0.5)
            for j, dj in zip(idx, dist):
                j = int(j)
                if j <= i or not osm[j]["dnames"]:
                    continue
                p = osm[j]
                s = max((0.0 if num_conflict(a, b) else fuzz.token_sort_ratio(a, b) / 100.0) for a in o["dnames"] for b in p["dnames"])
                why = None
                if dj <= 0.2 and s >= 0.9:
                    why = "within 200 m, name similarity >= 0.9"
                elif (o["osm_type"] == "node") != (p["osm_type"] == "node") and set(o["fnames"]) & set(p["fnames"]):
                    why = "node + area with identical name within 500 m of area centre"
                if why:
                    parent[find(i)] = find(j)
                    reason[(i, j)] = (why, float(dj), s)
        groups = defaultdict(list)
        for (i, j) in reason:
            groups[find(i)]
        for i in range(n):
            if find(i) in groups:
                groups[find(i)].append(i)
        ndup = 0
        for root, mem in groups.items():
            if len(mem) < 2:
                continue
            ndup += 1
            ms = [osm[i] for i in mem]
            pr = [dict(a=osm_url(osm[i]), b=osm_url(osm[j]), reason=w[0], dist_m=round(w[1] * 1000), sim=round(w[2], 2))
                  for (i, j), w in reason.items() if find(i) == root]
            lat0, lon0 = ms[0]["lat"], ms[0]["lon"]
            iso3s = sorted({v[0] for v in COUNTRIES.values() if v[1] == iso2})
            dup_features.append(gj_point(lat0, lon0, dict(
                country_iso2=iso2, iso3=iso3s[0], n_features=len(ms),
                members=[dict(osm=osm_url(m), name=m["name"], amenity=m["tags"].get("amenity"), healthcare=m["tags"].get("healthcare"),
                              lat=m["lat"], lon=m["lon"]) for m in ms],
                pairs=pr,
                instruction=(f"These {len(ms)} OSM health features look like the same facility "
                             f"('{ms[0]['name']}'): {', '.join(osm_url(m) for m in ms)}. Check imagery and tags; if they are one "
                             f"facility, merge tags onto a single object (keep the building/area if one exists) and delete the extra node. "
                             f"If they are genuinely different services (e.g. separate departments), leave them and mark 'not an issue'."))))
        osm_stats[iso2] = dict(total=n, named=sum(1 for o in osm if o["name"]), dup_groups=ndup,
                               zanzibar=sum(1 for o in osm if (-6.5 <= o["lat"] <= -5.7 and o["lon"] > 39.1) or (-5.5 <= o["lat"] <= -4.85 and o["lon"] > 39.5)),
                               ts=ts, endpoint=meta.get("endpoint"), fetched=meta.get("fetched"))
        print(f"{iso2}: OSM {n} WHO {len(wsub)} dup-groups {ndup} ({time.time()-t0:.0f}s)", flush=True)

    # ---------------- write misplaced
    # neighbour-consensus Admin1: majority Admin1 of the 15 nearest OTHER WHO facilities (same WHO country label)
    wl = who[has & ~who.who_id.isin(bad_coord_ids)]
    wgrid = {c: (Grid(g.lat.values, g.lon.values, 0.5), g.admin1.values, g.who_id.values) for c, g in wl.groupby("country")}

    def consensus(country, lat, lon, exclude):
        gr, a1v, ids = wgrid[country]
        for km in (25, 60, 150):
            idx, dist = gr.near(lat, lon, km)
            keep = ids[idx] != exclude
            idx, dist = idx[keep], dist[keep]
            if len(idx) >= 5:
                break
        if not len(idx):
            return None, 0.0
        o = np.argsort(dist)[:15]
        vc = pd.Series(a1v[idx[o]]).value_counts()
        return vc.index[0], float(vc.iloc[0] / len(o))

    # extra WHO check (beyond spec): Admin1 label disagrees with >=80% of the 15 nearest facilities
    extra = []
    for r in wl.itertuples():
        c, f = consensus(r.country, float(r.lat), float(r.lon), r.who_id)
        if c is not None and c != r.admin1 and f >= 0.999:
            # and no facility of its own Admin1 within 20 km (avoids admin-border zones)
            gr, a1v, ids = wgrid[r.country]
            ii, dd = gr.near(float(r.lat), float(r.lon), 20.0)
            if any((a1v[i] == r.admin1 and ids[i] != r.who_id) for i in ii):
                continue
            extra.append(dict(who_id=r.who_id, country=r.country, admin1=r.admin1, name=r.name, ftype=r.ftype, lat=r.lat, lon=r.lon,
                              llsource=r.llsource, anomaly="admin1_inconsistent_with_neighbours",
                              detail=f"all 15 nearest WHO facilities are listed in Admin1 '{c}' and none of Admin1 '{r.admin1}' lies within 20 km"))
    if extra:
        anom_df = pd.concat([anom_df, pd.DataFrame(extra)], ignore_index=True)
        atomic_csv(anom_df, os.path.join(RES, "who_anomalies.csv"), index=False, quoting=csv.QUOTE_MINIMAL)
    print(f"admin1-inconsistent: {len(extra)}", flush=True)

    mfeat = []
    for k, m in enumerate(misplaced):
        r, o = m["r"], m["o"]
        a1_who = admin1_at(float(r.lat), float(r.lon))
        a1_osm = admin1_at(o["lat"], o["lon"])
        lw = str(r.admin1).lower()
        def ok(a):
            if not a:
                return None
            return fuzz.token_set_ratio(lw, a.lower()) >= 80
        cw, fw = consensus(r.country, float(r.lat), float(r.lon), r.who_id)
        co, fo = consensus(r.country, o["lat"], o["lon"], r.who_id)
        okw, oko = (cw == r.admin1), (co == r.admin1)
        pidx = places.get(r.iso2)
        midlat, midlon = (float(r.lat) + o["lat"]) / 2, (float(r.lon) + o["lon"]) / 2
        anc = place_anchor(pidx, r.dname, midlat, midlon, km=m["d"] / 2 + 30)
        anchor_hint = None
        if anc:
            dw = float(hav(float(r.lat), float(r.lon), anc["lat"], anc["lon"]))
            do = float(hav(o["lat"], o["lon"], anc["lat"], anc["lon"]))
            anc.update(dist_from_who_km=round(dw, 2), dist_from_osm_km=round(do, 2))
            if min(dw, do) <= 3.0 and max(dw, do) >= 2 * min(dw, do) + 1.0:
                anchor_hint = "WHO side suspect (OSM point is at the same-named settlement)" if do < dw else "OSM side suspect (WHO point is at the same-named settlement)"
        hint = {(True, False): "OSM side suspect: OSM point sits among WHO facilities of a different Admin1",
                (False, True): "WHO side suspect: WHO point sits among facilities of another Admin1, OSM point among its own",
                (True, True): "undetermined: both points inside the listed Admin1",
                (False, False): "undetermined: neither point inside the listed Admin1"}[(okw, oko)]
        feat = {"type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[float(r.lon), float(r.lat)], [o["lon"], o["lat"]]]},
                "properties": dict(pair_id=k + 1, iso3=r.iso3, who_id=int(r.who_id), who_name=r.name, who_type=r.ftype,
                                   who_admin1=r.admin1, who_llsource=nice(r.llsource), who_lat=float(r.lat), who_lon=float(r.lon),
                                   osm=osm_url(o), osm_name=o["name"], osm_amenity=o["tags"].get("amenity"),
                                   osm_healthcare=o["tags"].get("healthcare"), osm_source=o["tags"].get("source"),
                                   osm_lat=o["lat"], osm_lon=o["lon"],
                                   distance_km=round(m["d"], 2), name_similarity=round(m["s"], 3),
                                   ne_admin1_at_who_point=a1_who, ne_admin1_at_osm_point=a1_osm,
                                   who_nbr_admin1_at_who_point=cw, who_nbr_admin1_at_osm_point=co, admin1_side_hint=hint,
                                   settlement_anchor=anc, auto_side_hint=anchor_hint or hint,
                                   instruction=(f"The WHO 2019 list puts '{r.name}' ({r.ftype}, {r.admin1}) {m['d']:.1f} km from the OSM "
                                                f"feature '{o['name']}' ({osm_url(o)}). One of the two locations is wrong. Check imagery at both "
                                                f"ends of this line; if the OSM object is misplaced, move it; if the WHO point is wrong, "
                                                f"add a note/source to the OSM object and leave it."))}
        mfeat.append(feat)
    atomic_json({"type": "FeatureCollection", "features": mfeat}, os.path.join(RES, "misplaced.geojson"), ensure_ascii=False)
    atomic_json({"type": "FeatureCollection", "features": dup_features}, os.path.join(RES, "osm_duplicates.geojson"), ensure_ascii=False)

    # ---------------- write missing per ISO3
    for f in os.listdir(RES):
        if f.endswith("_missing.geojson"):
            os.remove(os.path.join(RES, f))
    for iso3, lst in missing_by_iso3.items():
        feats = []
        for r, hint, anc in lst:
            tags = suggest_tags(r.ftype, r.name, r.ownership)
            tagtxt = " + ".join(f"{k}={v}" for k, v in tags.items() if k != "name")
            ins = (f"Check imagery: is there a health facility named '{r.name}' ({r.ftype}) here? "
                   f"If yes, add it with {tagtxt} + name={r.name}. ")
            if hint:
                if hint["name"]:
                    ins += (f"Note: OSM already has '{hint['name']}' ({hint['amenity'] or hint['healthcare']}) {hint['dist_m']} m away "
                            f"({hint['osm']}); if that is the same facility, fix its name/alt_name instead of adding a new one. ")
                else:
                    ins += (f"Note: an UNNAMED OSM health feature ({hint['amenity'] or hint['healthcare']}) is {hint['dist_m']} m away "
                            f"({hint['osm']}); if it is this facility, just add name={r.name}. ")
            if anc and anc["dist_km"] > 2.0:
                ins += (f"Note: the OSM settlement '{anc['name']}' ({anc['place']}) is {anc['dist_km']} km from this point "
                        f"({anc['osm']}); the WHO coordinate may be off, so check around that settlement too. ")
            ins += (f"WHO coordinate source: {nice(r.llsource) or 'unknown'}"
                    + (" (often a village centroid, so search the surrounding settlement)." if str(r.llsource).lower() in ("geonames", "encarta", "fallingrain", "digitized from online map") else ".")
                    + " If nothing is visible, mark 'too hard / can't verify' rather than adding."
                    + ' Only use the WHO name if local knowledge, signage or street-level imagery confirms it; otherwise map just the building/amenity without a name. The WHO list is from 2019, so the facility may have closed or been renamed. Running this as a challenge counts as an import-style task: discuss it on community.openstreetmap.org first.')
            feats.append(gj_point(float(r.lat), float(r.lon), dict(
                who_id=int(r.who_id), country=r.country, admin1=r.admin1, who_name=r.name, facility_type=r.ftype,
                ownership=nice(r.ownership), ll_source=nice(r.llsource),
                suggested_tags=tags, nearest_osm_health_feature_2km=hint, same_name_settlement=anc, instruction=ins)))
        atomic_json({"type": "FeatureCollection", "features": feats},
                    os.path.join(RES, f"{iso3}_missing.geojson"), ensure_ascii=False)

    res = pd.DataFrame(results)
    atomic_csv(res, os.path.join(WORK, "who_match_results.csv.gz"), index=False)
    atomic_json(dict(osm_stats=osm_stats, osm_ts=osm_ts), os.path.join(WORK, "osm_stats.json"), indent=1)
    print(res.cls.value_counts(), flush=True)
    print(f"done {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
