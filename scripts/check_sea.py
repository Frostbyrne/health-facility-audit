"""Nominatim reverse (1 req/s) for every WHO 'in_sea' flag: does OSM place the point on land (small islands missing from NE 10m)?"""
import json, os, sys, time
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from verify_gather import nominatim
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "cache/work/sea_check_z17.json")
an = pd.read_csv(os.path.join(ROOT, "results/who_anomalies.csv"))
sea = an[an.anomaly == "in_sea"]
done = json.load(open(OUT)) if os.path.exists(OUT) else {}
for r in sea.itertuples():
    k = str(r.who_id)
    if k in done:
        continue
    done[k] = nominatim(r.lat, r.lon, zoom=17)
    with open(OUT + ".tmp", "w") as f:
        json.dump(done, f, ensure_ascii=False)
    os.replace(OUT + ".tmp", OUT)
print(len(done))
