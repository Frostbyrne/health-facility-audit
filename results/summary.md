# OSM vs WHO/KEMRI-Wellcome public health facilities in sub-Saharan Africa: facility-level audit

Run date 2026-12-07. Everything here is reproducible from `scripts/` (see "Method").

## Headline numbers

- **WHO list:** 98,745 public facilities in 50 country labels (Zanzibar is listed separately from Tanzania). 2,350 have no coordinates. 11 confirmed off-shore points are excluded from matching, leaving **96,384 located records matched**.
- **OSM:** 61,274 features tagged `amenity=hospital|clinic|doctors|health_post` or `healthcare=*` across the 49 country extracts. 56,043 of them have a name. This count includes pharmacies, dentists and labs, so it is not a like-for-like facility count.
- **Strong match (≤2 km, name similarity ≥0.8, compatible facility level): 12,388 WHO facilities (12.9%).** This ranges from 0% (São Tomé) and 0.6% (Mauritania) to 71% (Namibia), 59% (Burundi) and 50% (Rwanda).
- **Missing in OSM: 77,189 (80.1%).** These have no OSM health feature within 2 km with similarity ≥0.6 and no exact name match within 50 km. Hand verification found 13 of 14 sampled cases to be truly absent, so this is a real gap and not mainly a matching artefact. The cases are packaged as MapRoulette tasks in 50 `<ISO3>_missing.geojson` files (Zanzibar is merged into TZA).
- **Misplaced pairs: 1,704.** These are the same distinctive name at 2–50 km, after excluding common names (Grâce de Dieu, Bethesda…), facility-level conflicts (health post vs health centre) and OSM objects already strongly matched elsewhere. Median separation is 8.9 km, and 799 pairs are more than 10 km apart. The biggest counts are NGA 292, UGA 253, MLI 230, MDG 140 and ZMB 119.
- **Weak/ambiguous, not counted as either:** 4,084 weak matches (similarity 0.6–0.8 within 2 km, or a type conflict). 869 are ambiguous: a common name or a level conflict blocks the "misplaced" call. 150 have a WHO name that is only generic words (e.g. "Health Post").
- **OSM duplicates: 2,395 groups covering 5,060 features.** The largest group has 17 copies. 143 groups are pharmacy-only; the verification shows these carry most of the false positives.
- **WHO-list anomalies (spec classes): 240 facilities.** These break down as:
  - 63 outside the listed country polygon by more than 2 km. For 5 of them, flipping a sign or swapping lat/lon puts the point back inside the country.
  - 11 confirmed in the sea.
  - 138 records sharing coordinates with a differently named facility.
  - 24 duplicated names at the same coordinates.
  - 4 at whole-degree coordinates.
  - None at (0,0) or at a country centroid.

  On top of the spec classes, 167 records have an Admin1 label that disagrees with all 15 nearest WHO neighbours, with no facility of their own Admin1 within 20 km. 45 more points that Natural Earth puts offshore were reverse-geocoded by OSM into a settlement (islands, Mombasa, Conakry). They are listed as `coastline_doubt_ne_only` and **not** counted.
- **Coordinate source matters.** The strong-match rate is 16.9% for WHO records with `LL source = GPS`, but 4.8% for Geonames, 6.0% for "Digitized from online map" and 4.5% for "Combination". The 149 records whose source is OpenStreetMap match strongly 71% of the time, which works as a sanity check of the matcher. Hospitals match much more often than primary facilities (30.5% vs 11.9%).

### Hand-verification precision (40 cases, metadata only — **no imagery**; details in `verification.md`)

| Class | n | Correct | Precision |
|---|---|---|---|
| Strong match | 6 | 6 | 100% |
| Misplaced (same facility, ≥2 km apart) | 12 | 10 (1 uncertain, 1 wrong) | 83% |
| Missing in OSM | 14 | 13 | 93% |
| OSM duplicate group | 4 | 3 | 75% |
| WHO anomaly | 4 | 3 | 75% |

For misplaced pairs, deciding which side is wrong was possible for 7 of the 10 true pairs. The WHO point was wrong in 5 and the OSM point in 2. The automatic Admin1 hint decides only 95 of 1,704 pairs, and it was right in 1 of the 2 sampled cases where it fired, so treat it as weak.

## Most striking examples

- **Croc Valley Clinic** is listed under *South Africa*, but its point is 1,026 km away in Zambia's South Luangwa. The country assignment is wrong, not the coordinate.
- **Nkangani Postes de Santé** (Comoros) sits at +12.35° N, which is the sea off Yemen. Flipping the latitude sign puts it inside Comoros. **M-afya Clinic** (Kenya) has the same sign error and lands 104 km inside Tanzania.
- **Tebellong Hospital** (Lesotho): the WHO point is 23 km away near Qacha's Nek town. OSM has the hospital in Tebellong itself, next to the Tebellong airstrip, schools and village nodes, so the WHO side is wrong.
- **Kilimatinde Hospital** (Tanzania): the OSM `amenity=hospital` way is named "CCT fish project" (`name:en=Kilimatinde Hospital`) and sits 3.3 km from Kilimatinde village. The WHO point is in the village, so the OSM side is wrong on both name and position.
- **Flacq Regional Hospital** (Mauritius) is "missing" only because it closed. OSM has "ex Dr Bruno Cheong Hospital (closed)". Its replacement, *Sir Anerood Jugnauth Hospital*, is mapped only as `building=hospital` with no `amenity`/`healthcare` tag, which makes it invisible to health queries. The WHO list is out of date here, and the OSM tagging has a gap.
- **Sokouranin** (Guinea): one health post is mapped as 5 separate OSM nodes within 160 m, two of them at identical coordinates.
- **Opobo General Hospital** and **Opobo Comprehensive Health Centre** (Nigeria) share a coordinate to 6 decimals. That is one of 138 shared-coordinate records. 120 of those are Nigerian, mostly pairs of neighbouring or same-town facilities: "Okigwe General Hospital / Okigwe PHC", "Ukpor Dispensary / Ukpor General Hospital", "Usaka Health Centre / Usaka Eleogu Health Centre".
- **Mislabelled facility level is widespread in OSM.** Many Burkina Faso CSPS and Burundi CDS are tagged `amenity=hospital`. Kali Dispensary (Kenya) is tagged `amenity=hospital` + `healthcare=counselling`. The matcher therefore takes facility level from the *name* when the name is unambiguous.

## Per-country table

\* *WHO located* means the records entered into matching: they have coordinates and are not confirmed in-sea. *Strong %* is the share of these.
\*\* *WHO anomalies* counts distinct facilities with at least one spec-class anomaly (outside country, in sea, shared coordinates, duplicate name at the same coordinates, default-looking coordinates).
\*\*\* *Admin1 inconsistent* is an extra check, not counted in \*\*.
*Missing* + *Strong* + *Weak* + *Misplaced* + ambiguous + generic-name-only = *WHO located*. Zanzibar's OSM count covers the Unguja and Pemba bounding boxes; its duplicates are counted under TZA.

| ISO3 | Country | WHO | WHO located* | OSM features | Strong match | Strong % | Weak (0.6-0.8) | Missing in OSM | Misplaced pairs | OSM dup groups | WHO anomalies** | WHO no coords | Admin1 inconsistent*** |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| AGO | Angola | 1575 | 1435 | 827 | 45 | 3.1 | 24 | 1356 | 8 | 18 | 1 | 140 | 5 |
| BDI | Burundi | 665 | 665 | 914 | 393 | 59.1 | 102 | 127 | 31 | 23 | 0 | 0 | 0 |
| BEN | Benin | 819 | 819 | 848 | 80 | 9.8 | 38 | 670 | 22 | 19 | 0 | 0 | 0 |
| BFA | Burkina Faso | 1721 | 1721 | 1206 | 292 | 17.0 | 83 | 1312 | 16 | 28 | 0 | 0 | 0 |
| BWA | Botswana | 624 | 602 | 244 | 72 | 12.0 | 19 | 488 | 19 | 5 | 0 | 22 | 2 |
| CAF | Central African Republic | 555 | 545 | 446 | 113 | 20.7 | 39 | 391 | 2 | 12 | 1 | 10 | 0 |
| CIV | Cote d'Ivoire | 1792 | 1767 | 2606 | 130 | 7.4 | 93 | 1520 | 15 | 51 | 0 | 25 | 8 |
| CMR | Cameroon | 3061 | 3019 | 1841 | 214 | 7.1 | 139 | 2633 | 23 | 46 | 9 | 42 | 1 |
| COD | Democratic Republic of the Congo | 14586 | 14586 | 5122 | 1155 | 7.9 | 574 | 12579 | 57 | 406 | 23 | 0 | 20 |
| COG | Congo | 328 | 321 | 342 | 24 | 7.5 | 11 | 279 | 6 | 14 | 0 | 7 | 2 |
| COM | Comoros | 66 | 64 | 75 | 1 | 1.6 | 4 | 59 | 0 | 3 | 1 | 1 | 0 |
| CPV | Cape Verde | 66 | 65 | 144 | 5 | 7.7 | 6 | 53 | 0 | 11 | 0 | 1 | 1 |
| DJI | Djibouti | 66 | 65 | 51 | 5 | 7.7 | 2 | 57 | 0 | 1 | 1 | 1 | 0 |
| ERI | Eritrea | 269 | 268 | 40 | 13 | 4.9 | 14 | 240 | 1 | 0 | 1 | 0 | 0 |
| ETH | Ethiopia | 5215 | 5176 | 969 | 102 | 2.0 | 62 | 5005 | 3 | 22 | 14 | 39 | 8 |
| GAB | Gabon | 542 | 532 | 379 | 14 | 2.6 | 8 | 502 | 7 | 8 | 1 | 10 | 8 |
| GHA | Ghana | 1960 | 1878 | 1998 | 291 | 15.5 | 66 | 1491 | 22 | 33 | 0 | 82 | 1 |
| GIN | Guinea | 1746 | 1521 | 1120 | 197 | 13.0 | 82 | 1207 | 26 | 31 | 2 | 225 | 1 |
| GMB | Gambia | 103 | 101 | 138 | 11 | 10.9 | 18 | 72 | 0 | 10 | 0 | 2 | 0 |
| GNB | Guinea Bissau | 8 | 8 | 62 | 2 | 25.0 | 1 | 5 | 0 | 3 | 0 | 0 | 0 |
| GNQ | Equatorial Guinea | 47 | 47 | 28 | 6 | 12.8 | 0 | 41 | 0 | 0 | 0 | 0 | 0 |
| KEN | Kenya | 6146 | 6043 | 2332 | 456 | 7.5 | 198 | 5324 | 55 | 136 | 10 | 102 | 19 |
| LBR | Liberia | 740 | 738 | 1180 | 289 | 39.2 | 58 | 344 | 19 | 216 | 8 | 0 | 4 |
| LSO | Lesotho | 117 | 108 | 205 | 24 | 22.2 | 6 | 61 | 15 | 8 | 0 | 9 | 1 |
| MDG | Madagascar | 2677 | 2662 | 1772 | 435 | 16.3 | 128 | 1931 | 140 | 26 | 2 | 13 | 5 |
| MLI | Mali | 1478 | 1448 | 1252 | 223 | 15.4 | 39 | 926 | 230 | 30 | 2 | 30 | 0 |
| MOZ | Mozambique | 1579 | 1578 | 1156 | 622 | 39.4 | 56 | 832 | 57 | 38 | 2 | 0 | 3 |
| MRT | Mauritania | 645 | 645 | 252 | 4 | 0.6 | 12 | 584 | 6 | 3 | 0 | 0 | 0 |
| MUS | Mauritius | 166 | 166 | 326 | 21 | 12.7 | 16 | 127 | 1 | 10 | 0 | 0 | 0 |
| MWI | Malawi | 648 | 639 | 326 | 76 | 11.9 | 21 | 536 | 5 | 9 | 3 | 9 | 1 |
| NAM | Namibia | 369 | 359 | 576 | 255 | 71.0 | 27 | 73 | 4 | 4 | 0 | 10 | 0 |
| NER | Niger | 2886 | 2840 | 736 | 149 | 5.2 | 45 | 2599 | 29 | 17 | 3 | 46 | 1 |
| NGA | Nigeria | 20807 | 19693 | 6665 | 1408 | 7.1 | 432 | 17478 | 292 | 141 | 140 | 1114 | 10 |
| RWA | Rwanda | 572 | 572 | 1021 | 283 | 49.5 | 65 | 206 | 10 | 50 | 0 | 0 | 0 |
| SDN | Sudan | 272 | 262 | 1126 | 15 | 5.7 | 10 | 230 | 7 | 52 | 0 | 10 | 2 |
| SEN | Senegal | 1347 | 1255 | 1783 | 239 | 19.0 | 64 | 909 | 27 | 52 | 3 | 91 | 1 |
| SLE | Sierra Leone | 1120 | 1119 | 485 | 23 | 2.1 | 16 | 1065 | 10 | 12 | 1 | 0 | 0 |
| SOM | Somalia | 879 | 840 | 134 | 23 | 2.7 | 9 | 803 | 4 | 3 | 1 | 39 | 11 |
| SSD | South Sudan | 1747 | 1734 | 486 | 61 | 3.5 | 74 | 1585 | 10 | 10 | 4 | 13 | 0 |
| STP | Sao Tome and Principe | 50 | 50 | 33 | 0 | 0.0 | 6 | 44 | 0 | 3 | 0 | 0 | 0 |
| SWZ | eSwatini | 135 | 132 | 70 | 15 | 11.4 | 4 | 112 | 0 | 5 | 0 | 3 | 0 |
| SYC | Seychelles | 18 | 18 | 39 | 5 | 27.8 | 4 | 9 | 0 | 1 | 0 | 0 | 0 |
| TCD | Chad | 1283 | 1229 | 429 | 50 | 4.1 | 46 | 1106 | 12 | 27 | 0 | 54 | 1 |
| TGO | Togo | 207 | 176 | 754 | 23 | 13.1 | 36 | 110 | 6 | 31 | 0 | 31 | 0 |
| TZA | Tanzania | 6304 | 6303 | 5113 | 2490 | 39.5 | 242 | 3511 | 57 | 224 | 3 | 0 | 1 |
| TZA-ZNZ | Zanzibar | 145 | 145 | 180 | 8 | 5.5 | 28 | 108 | 0 | (in TZA) | 0 | 0 | 0 |
| UGA | Uganda | 3792 | 3677 | 7225 | 1011 | 27.5 | 672 | 1579 | 253 | 397 | 2 | 115 | 16 |
| ZAF | South Africa | 4303 | 4288 | 3245 | 596 | 13.9 | 299 | 3368 | 19 | 103 | 2 | 15 | 15 |
| ZMB | Zambia | 1263 | 1259 | 1822 | 55 | 4.4 | 28 | 827 | 119 | 22 | 0 | 4 | 14 |
| ZWE | Zimbabwe | 1236 | 1201 | 1151 | 364 | 30.3 | 58 | 715 | 59 | 21 | 0 | 35 | 5 |
| **Total** |  | 98745 | 96384 | 61274 | 12388 | 12.9 | 4084 | 77189 | 1704 | 2395 | 240 | 2350 | 167 |

## Method

**Data**
- **WHO list:** "Public health facilities in sub-Saharan Africa" (Maina et al. 2019, *Sci Data* 6:134, doi:10.1038/s41597-019-0142-2). Downloaded from the figshare mirror, article 7725374 **v1** (doi:10.6084/m9.figshare.7725374.v1): file `00 SSA MFL (130219).xlsx`, URL https://ndownloader.figshare.com/files/14379593, md5 `3bf56fc31081c8fd798789a3d70564b8`, 98,745 rows. The WHO-hosted XLSX URLs (cdn.who.int / who.int `who-cds-gmp-2019-01-eng.xlsx`) returned 404 on 2026-12-07. The list has a single admin field (Admin1) and **no District field**, so district-level checks were not possible.
- **OSM:** Overpass API, one query per country (`area["ISO3166-1"=XX][admin_level=2]`; `nwr[amenity~hospital|clinic|doctors|health_post]` + `nwr[healthcare]`; `out center tags`; `[timeout:300]`).
  - Politeness: one query at a time, ≥6 s apart, exponential backoff on 429/502/504. User-Agent `health-facility-audit/1.0 (https://github.com/Frostbyrne/health-facility-audit)`.
  - overpass-api.de was at capacity for most of the run, and overpass.kumi.systems' database was down (`osm3s_osm_base` missing). To use fewer queue slots, the last 33 countries were fetched in 9 batched queries: up to 8 countries per query, separated by `make marker` elements, with 6 big countries fetched alone.
  - Cache: `cache/osm/<ISO2>.json.gz`. Snapshot timestamps are 2026-12-07T15:14Z to 19:50Z, **except Benin**, which came from the kumi mirror on its first attempt and is a 2026-07-24 snapshot.
- **Natural Earth 10m admin-0** (v5.1.1) is used for the country and sea checks. NE 10m admin-1 is used only for an informational field.

**Name normalisation** (`scripts/normalize.py`)
- unidecode, lowercase, tokenise.
- Remove generic facility words in EN/FR/PT/Swahili, plus abbreviations (hospital/hôpital, health centre/centre de santé/centro de saúde, clinic, dispensary/dispensaire/zahanati, post/poste/posto, CSPS, CSI, CSB, CDS, CSCOM, CMA, PHC, HC, CHPS, MCH, district, regional, general, rural, communautaire…).
- Roman level numerals are dropped only when they follow a generic word ("HC II" → generic, but "Bubanza I" keeps "i").
- Aliases: st→saint, sect→secteur.
- Specialty words (maternity, pharmacy, eye…) are kept as distinctive.
- Similarity is RapidFuzz `token_sort_ratio` on the distinctive tokens, taking the max over OSM `name`, `alt_name`, `official_name`, `old_name`, `short_name`, `loc_name` and `name:en/fr/pt`. If both names carry number/letter tokens and they differ ("Tchiniambi 1" vs "2", "secteur 7" vs "8"), similarity is capped at 0.5.

**Classes**, evaluated within the WHO country's OSM extract:
1. **Strong:** ≤2 km, similarity ≥0.8, and compatible facility tier. Hospital vs primary is taken from the name when unambiguous, otherwise from the tags.
2. **Misplaced:** similarity ≥0.9 at 2–50 km, with no ≥0.6 candidate within 2 km. Extra guards are applied:
   - the OSM object is not strongly matched to another WHO record;
   - the name is unique (no other WHO record with similarity ≥0.9 within 50 km, and only one OSM candidate);
   - the facility levels (post/centre/hospital) do not conflict.

   Pairs failing a guard become `ambiguous_name`.
3. **Missing:** no OSM health feature within 2 km at similarity ≥0.6, and no exact (1.0) name match within 50 km. Each task carries the nearest OSM *facility* (hospital/clinic/doctors/health_post) within 2 km as a hint. An unnamed nearby clinic often needs only a `name=`.
4. **OSM duplicates:** features within 200 m with similarity ≥0.9, or a node plus a way/relation with an identical normalised name within 500 m of the area centre. The node-inside-way test is approximate because `out center` gives no polygons. Features are grouped by union-find.

**WHO anomalies**
- Outside the listed country polygon by more than 2 km (Somalia = NE Somalia ∪ Somaliland). The check also tests whether swapping lat/lon or flipping a sign fixes the point.
- In the sea: outside every NE polygon by more than 1 km, **and** a Nominatim reverse lookup at zoom 17 returns no road or settlement. The second test is needed because NE 10m misses many islands and coastal towns.
- Shared exact coordinates with different names.
- Duplicate name at the same coordinates.
- (0,0), whole-degree, or within 1 km of a country label point or centroid.

**Suggested tagging** for missing facilities is `amenity=hospital + healthcare=hospital` for any hospital type, and `amenity=clinic + healthcare=clinic` for every primary type (health post/hut/centre/dispensary), with `operator:type` taken from the WHO ownership. `amenity=health_post` is not suggested because it is a weakly documented value. Mappers should refine `healthcare:speciality` locally.

**MapRoulette files:** one Point Feature per task, with an `instruction` property, `suggested_tags`, WHO properties, and the nearest-OSM-facility hint. `misplaced.geojson` uses one LineString per pair (WHO point → OSM point). `osm_duplicates.geojson` uses one Point per group, with the members listed.

**Known limitations**
- No imagery was used anywhere.
- The OSM count includes non-facility health POIs.
- Exact-name blocking of "missing" means common village names can hide genuinely missing facilities, so the missing count is conservative.
- Plural Portuguese generic words ("postos sanitários") are not in the stop-list, which only affects Cape Verde names.
- Cross-border points near disputed or approximately drawn borders (Ethiopia–Eritrea at Zalambesa, the Ilemi triangle) can be flagged "outside country" because of NE's border line. 1 of the 4 verified anomalies was such an artefact.
- A second pass for settlement anchors (`scripts/fetch_places.py`), meant to decide the misplaced side automatically, was **not run** because Overpass capacity was too low. The `same_name_settlement` / `settlement_anchor` fields are therefore null.

**Reproduce:** `nice -n 19 taskset -c 6 .venv/bin/python -I scripts/fetch_osm.py` (or `fetch_batch.py`), then `check_sea.py`, `audit.py`, `summarize.py`, `make_cases.py`, `verify_gather.py`.
