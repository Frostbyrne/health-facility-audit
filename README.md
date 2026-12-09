# Health facility audit: OpenStreetMap vs the WHO list of public health facilities in sub-Saharan Africa

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25011718.svg)](https://doi.org/10.5281/zenodo.25011718)

Health planners, NGOs and accessibility models increasingly use OpenStreetMap for health-facility locations. This audit compares OSM, **facility by facility**, with the WHO/KEMRI-Wellcome list of 98,745 public health facilities in sub-Saharan Africa (Maina et al. 2019). It reports what OSM is missing, where the two sources place the same facility far apart, which OSM features are duplicated, and where the WHO list itself is wrong. **Nothing was edited in OpenStreetMap.**

Earlier work measured completeness on grids and in country totals: HeiGIT's ohsomeHeX (2020), Andy South's afrihealthsites (2020), and a 2022 arXiv study. What's new here is facility-level fix lists on current OSM data (2026-12-07), checks of the WHO list itself (which its authors asked for), and a hand-verified precision for every class of finding.

## Headline results

| | |
|---|---|
| WHO facilities with usable coordinates | 96,384 (2,350 have none; 11 lie in the sea) |
| OSM health features (49 country extracts) | 61,274 (56,043 named; includes pharmacies, dentists and labs) |
| **Strong match** (≤2 km, same distinctive name) | **12,388 (12.9%)**. Ranges from 0% in São Tomé and 0.6% in Mauritania to 71% in Namibia, 59% in Burundi and 50% in Rwanda |
| **Missing from OSM** | **77,189 (80.1%)** |
| **Same facility placed 2–50 km apart** | 1,704 pairs, median 8.9 km |
| **OSM duplicate groups** | 2,395 groups, 5,060 features |
| **WHO-list errors** | 240 facilities: 63 outside their listed country, 11 in the sea, 138 sharing coordinates with a different facility (120 in Nigeria), 24 duplicate entries, 4 at whole-degree coordinates |

**Hand-verified precision** on 40 cases across 31 countries, overall 35 of 40 (88%):

| Class | Correct |
|---|---|
| Strong match | 6/6 |
| Missing in OSM | 13/14 |
| Misplaced | 10/12 |
| OSM duplicates | 3/4 |
| WHO anomalies | 3/4 |

Verification used metadata only, **not imagery**: OSM tags, nearby settlements and admin areas, and the WHO admin fields. Details are in [`results/verification.md`](results/verification.md).

**Where the WHO coordinates came from matters.** Records located by GPS match OSM strongly 16.9% of the time, against 4.8% for records located with GeoNames. The 149 WHO records that were taken from OSM match 71% of the time, which is a sanity check on the matcher.

## Examples
- **Croc Valley Clinic** is listed under South Africa, but its point is 1,026 km away in Zambia's South Luangwa.
- **Nkangani health post** (Comoros) and **M-afya Clinic** (Kenya) have the sign of their latitude flipped. One lands in the sea off Yemen; the other lands 104 km inside Tanzania.
- **Tebellong Hospital** (Lesotho): the WHO point is 23 km off. OSM places it correctly, next to the Tebellong airstrip.
- **Kilimatinde Hospital** (Tanzania): the OSM hospital is named "CCT fish project" and sits 3.3 km from the village.
- **Flacq Hospital** (Mauritius) has closed. Its replacement is mapped only as `building=hospital`, so health queries can't see it.
- **Facility level:** many Burkina Faso CSPS and Burundi CDS health centres are tagged `amenity=hospital` in OSM.

## Files

All in [`results/`](results):
- `summary.md`: method, per-country table and limitations.
- `per_country.csv`.
- `<ISO3>_missing.geojson`: one Feature per WHO facility missing from OSM, with an `instruction` property. These are MapRoulette-ready.
- `misplaced.geojson`.
- `osm_duplicates.geojson`.
- `who_anomalies.csv`: errors in the WHO list.
- `verification.md`.

The code is in [`scripts/`](scripts); `audit.py` does the matching.

## Read before turning these into mapping tasks
- **Imports.** Adding facilities to OSM *from the WHO list* is an import under the [OSM Import Guidelines](https://wiki.openstreetmap.org/wiki/Import/Guidelines). It needs community discussion first, even though the list is CC0. The missing-facility files are therefore written as "check imagery and local knowledge" tasks, not as data to copy in.
- **The WHO list dates from 2019.** Some "missing" facilities have since closed or been renamed. One of the 14 sampled had.
- **Screening needed:**
  - Filter out pharmacy-only duplicate groups (143), which caused most duplicate false positives.
  - Read "outside country" near disputed borders as "check", not "error".
- **The missing count is conservative.** Any exact name match within 50 km blocks a "missing" call.

## Data and licences
- **WHO list:** "Public health facilities in sub Saharan Africa", figshare [10.6084/m9.figshare.7725374.v1](https://doi.org/10.6084/m9.figshare.7725374.v1), CC0. Described in Maina et al. (2019), *Scientific Data* 6:134.
- **OpenStreetMap:** © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). Files containing OSM-derived data (`misplaced.geojson`, `osm_duplicates.geojson`, and the OSM columns elsewhere) are released under ODbL.
- **Natural Earth:** public domain.
- **Code:** MIT.

OSM data was fetched on 2026-12-07 (Benin from a 2026-07-24 mirror snapshot) through the Overpass API. Queries ran one at a time, at least 5 s apart with backoff, and were identified by this repository's URL.
