#!/bin/sh
# sequential: health features, then settlement nodes (never two Overpass queries at once)
cd /home/frost/healthaudit
nice -n 19 taskset -c 6 .venv/bin/python -I scripts/fetch_osm.py >> cache/fetch.log 2>&1
nice -n 19 taskset -c 6 .venv/bin/python -I scripts/fetch_places.py >> cache/fetch_places.log 2>&1
echo ALLDONE >> cache/fetch.log
