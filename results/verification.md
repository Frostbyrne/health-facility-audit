# Hand verification: 40 cases, metadata only

**No imagery was used.** Each case was judged from the following sources:
- the OSM tags of the features involved (from the cached extracts);
- a Nominatim reverse geocode (zoom 14; zoom 17 for the sea check) at the WHO point and at the OSM point, which gives the village/town and admin area each point actually sits in;
- a Nominatim bounded free-text search for the facility's distinctive name tokens around the WHO point (radius 5 km, or distance + 5 km for misplaced pairs), which returns *any* OSM object type (places, schools, buildings, roads);
- a scan of the cached OSM health extract within 3 km, plus fuzzy token hits within 15 km (`scripts/near_list.py`);
- targeted Nominatim searches for alternative/new names (e.g. "Bruno Cheong Hospital").

The WHO list has only an Admin1 field and no District field, so admin checks are at Admin1 level, plus the locality names returned by Nominatim. None of the sampled facilities had a `wikidata` tag.

Sampling: `scripts/make_cases.py` with seed 20261207, stratified by class (6 strong, 12 misplaced, 14 missing, 4 duplicate groups, 4 anomalies) and round-robin across countries. The sample covers 31 countries. Raw dossiers are in `cache/work/dossiers.json`.

## Precision per class

| Class | n | Correct | Uncertain | Wrong | Precision (uncertain = not correct) |
|---|---|---|---|---|---|
| Strong match | 6 | 6 | 0 | 0 | **100%** |
| Misplaced pair (same facility, ≥2 km apart) | 12 | 10 | 1 | 1 | **83%** |
| Missing in OSM (truly absent from OSM) | 14 | 13 | 0 | 1 | **93%** |
| OSM duplicate group (same facility mapped >1×) | 4 | 3 | 0 | 1 | **75%** |
| WHO anomaly (the record really is defective) | 4 | 3 | 0 | 1 | **75%** |
| **All** | 40 | 35 | 1 | 4 | 88% |

With n = 4–14 per class, these are rough estimates. For example, the 95% Wilson interval for 13/14 is roughly 69–99%.

**Which side is wrong (misplaced pairs):** of the 10 true pairs, the WHO point is wrong in 5, the OSM point in 2, and 3 are undetermined from metadata alone. The automatic `auto_side_hint` fired on 2 sampled pairs and was right once (M06) and wrong once (M02).

## Case log

### Strong matches (6/6 correct)
| Case | Country | WHO facility | OSM | Evidence | Verdict |
|---|---|---|---|---|---|
| S01 | Tanzania | Mwanakianga TTC Dispensary | node/6153926591 "MWANAKIANGA TTC Dispensary" (source OpenData-NBS 2014), 6 m | Name identical; Nominatim: Mpwapwa, Dodoma = WHO Admin1 Dodoma | Correct |
| S02 | Kenya | Kali Dispensary | way/797899694 "Kali Dispensary", 22 m | WHO point in Kali village, Makueni = Admin1. OSM tags are wrong: `amenity=hospital` + `healthcare=counselling` for a dispensary | Correct (OSM tag fix needed) |
| S03 | Madagascar | Nosiarina Health Centre | node/9334663709 "CSB II Nosiarina" (`health_facility:MG=CSB2`), 210 m | Nosiarina commune, Sambava, Sava = Admin1; CSB II = health centre | Correct |
| S04 | Niger | Dan Badé Health Hut | node/11641868485 "Dan Badé" (source MSFsurvey), 700 m | Dan Badi, Dungass, Zinder = Admin1; WHO coordinate is whole-ish (13.15, 9.11) | Correct |
| S05 | Namibia | Otjomuise Clinic | way/1057852239 "Otjomuise Clinic", 59 m | Otjomuise suburb, Windhoek, Khomas = Admin1 | Correct |
| S06 | Somalia | Midow Health Post | node/8497502083 "Midow Health Post", 8 m | Midow village, Baidoa, Bay = Admin1 | Correct |

### Misplaced pairs (10 correct, 1 uncertain, 1 wrong)
| Case | Country | WHO facility (Admin1, LL source) | OSM object, distance | Where each point is (Nominatim / place nodes) | Same facility? | Wrong side |
|---|---|---|---|---|---|---|
| M01 | Malawi | Kawamba Health Centre (Central, GPS) | way/460602207 "Kawamba Health Center", 8.8 km | WHO point is 0.2 km from Kawamba village node; OSM point only "Kasungu" | Yes | **OSM** |
| M02 | Lesotho | Tebellong Hospital (Qacha's Nek, Google Earth) | way/459513609 "Tebellong Hospital", 23.0 km | OSM way is among the Tebellong airstrip, Tebellong schools and Tebellong neighbourhood nodes; WHO point is near Qacha's Nek town | Yes | **WHO** (auto-hint said OSM: wrong) |
| M03 | Congo | Tchiniambi CSI (Pointe-Noire, Encarta, 3-decimal coords) | node/8098112535 "CSI de Tchiniambi 2", 2.3 km | Tchiniambi suburb node is in Loandjili (where OSM is); WHO point is in Tié-Tié | **Uncertain**: OSM name carries "2", so this may be a different CSI | (WHO, if same) |
| M04 | Eritrea | Adobha Health Centre (NRS, GPS) | node/12734115101 "Adobha health center", 7.3 km | OSM node is beside "Adobha sub zone admin" office in Adobaha; WHO point has no locality | Yes | **WHO** |
| M05 | Sierra Leone | Songo Community Health Centre (Western Area, GPS) | way/307899070 "Songo Community Health Centre" (building), 6.0 km | OSM point reverse-geocodes to "Songo", Koya; WHO point to Masantigi. Both are in Port Loko District, not Western Area | Yes | **WHO** |
| M06 | Gabon | Nkoltang Dispensaire (Estuaire, Geonames) | node/10739885364 "Dispensaire Nkoltang" (`addr:city=Nkoltang`), 3.6 km | OSM is in Nkoltang village; WHO point is in Nkok | Yes | **WHO** (auto-hint right) |
| M07 | Benin | Kpanroun Centre de santé (Atlantique, Geonames) | way/787464505 "Centre de Santé de KPANROUN", 18.9 km | OSM is at Kpanroun village; WHO point is at Kansounkpa | Yes | **WHO** |
| M08 | Madagascar | Andranovory Health Post (Amoron'i Mania, "GPS" but coords are whole arc-minutes) | node/13460017325 "CSB 1 Andranovory", 2.4 km | Both in Ambatofinandrahana; no place node found | Yes (CSB 1 = health post) | Undetermined (WHO coordinate looks rounded) |
| M09 | Zambia | Kamiza Rural Health Centre (Eastern, GPS) | node/12235773178 "Kamiza Rural Health Centre", 8.4 km | WHO point is in Kasenengwa District, OSM in Katete District; both in Eastern | Yes | Undetermined |
| M10 | Tanzania | Kilimatinde Hospital (Singida, GPS) | way/510572246 `name=CCT fish project`, `name:en=Kilimatinde Hospital`, 3.3 km | WHO point is ~1 km from the Kilimatinde village node; OSM way is at Solya | Yes | **OSM** (name and position both suspect) |
| M11 | DR Congo | Aigle Medical Centre de Santé (Kinshasa, GPS) | node/9066272608 "Centre de Santé Aigle", 28.1 km | WHO point in Nsele; OSM in Mont-Ngafula, plus a second "kn Africa Aigle Centre de Santé" node at identical coordinates | **No**: "Aigle" in a 15-million city is not unique enough; probably two facilities | – |
| M12 | Burundi | Sabunda Centre de Santé (Ngozi, GPS) | way/789771843 "CDS SABUNDA", 12.2 km | Both in Gashikanwa commune, Ngozi | Yes | Undetermined |

### Missing in OSM (13 correct, 1 wrong)
| Case | Country | WHO facility | What OSM has nearby / under other names | Verdict |
|---|---|---|---|---|
| X01 | Seychelles | Mont Fleuri Health Centre | Victoria Hospital is 600 m away in Mont Fleuri; no "Mont Fleuri" health feature | Missing (low confidence: the centre may be inside the hospital complex) |
| X02 | Mauritius | Flacq Regional Hospital | OSM has way/1119833608 "ex Dr Bruno Cheong Hospital (closed)" (building only) and "Sir Anerood Jugnauth Hospital" (way/1309021467, `building=hospital` only, no amenity) 1.8 km away | **Wrong**: not missing. The WHO record is outdated (hospital closed/replaced), and the replacement is invisible to health queries for lack of `amenity`/`healthcare` |
| X03 | Togo | Avassikpe USP | Nothing named Avassikpe in OSM; WHO coords 6.45, 0.833333 (rounded minutes) | Missing |
| X04 | Cape Verde | Milho Branco Postos Sanitários | Nothing; ("postos sanitarios" not stripped, no effect) | Missing |
| X05 | Burundi | Nyange Centre de Santé | Nyange village node 60 m from the WHO point; nearest similar is "CDS KIYANGE" 9.9 km away (different place) | Missing |
| X06 | DR Congo | Plamedi Centre Médical | 8 other named clinics within 0.8 km in Barumbu; "Plamedi" in OSM is only a pharmacy in N'djili, 7 km away | Missing |
| X07 | Ghana | Galo-Sota Health Centre | Nothing named Galo/Sota | Missing |
| X08 | Sudan | Kaboshiya Hospital | Nothing; WHO point in El Hamadab, Shendi, River Nile = Admin1 | Missing |
| X09 | Madagascar | Antanimasaka Health Centre | Only Antanimasaka villages in Analamanga, 300+ km away; WHO coords are whole arc-minutes | Missing (WHO location also doubtful) |
| X10 | Botswana | UB (FET) Clinic | Several Gaborone clinics within 1 km; no University of Botswana clinic | Missing |
| X11 | Eritrea | Endagergs Health Station | Nothing | Missing |
| X12 | Mauritania | Vrea Health Post | Nothing | Missing |
| X13 | Zanzibar | Fuoni Kibondeni PHCU | "Kibondeni Primary School" 30 m from the WHO point; "Afya Fuoni" hospital 4.9 km away (different place) | Missing |
| X14 | Guinea-Bissau | Hospital Regional de Mansoa | Nothing health-related in Mansoa sector; no Nominatim hit | Missing (striking: a regional hospital) |

### OSM duplicate groups (3/4 correct)
| Case | Country | Members | Verdict |
|---|---|---|---|
| D01 | Liberia | node/7724549941 + way/519532365 "Cavalla Rubber Plantation clinic", 12 m apart, same MoH source | Duplicate (node + building): merge |
| D02 | Burkina Faso | node/6479353091 "Medecine" + node/7409952413 "Médecine" (`healthcare=yes`), 12 m, Banfora | Duplicate (low value: ward/department labels) |
| D03 | Guinea | 5 nodes "Poste/centre de santé Sokouranin" within 160 m, two at identical coordinates | Duplicate: merge into one |
| D04 | Mauritius | "Pharmacie de Mahebourg" vs "Pharmacity Mahebourg", 129 m | **Wrong**: two different pharmacies (brand-name near-collision, similarity 0.92) |

### WHO anomalies (3/4 correct)
| Case | Country | Record | Anomaly | Evidence | Verdict |
|---|---|---|---|---|---|
| A01 | Ethiopia | Zalambesa Health Centre | Outside country, 3.5 km into Eritrea (NE border) | OSM boundaries put the point in Gheleba, Eastern Tigray, Ethiopia | **Wrong**: border-line artefact of NE 10m at a disputed border |
| A02 | Liberia | Picnicess (Clinic) | In sea, 24.6 km offshore | No address at all at zoom 17 | Correct |
| A03 | Nigeria | Okigwe General Hospital | Shares exact coordinates (to 1e-9) with Okigwe PHC | Two different facilities, identical 9-decimal coordinates: copied coordinate | Correct |
| A04 | Somalia | Jole MCH Centre | Admin1 "Mudug" vs all neighbours "Galgaduud" | OSM puts the point in El Dher District, Galgaduud | Correct (Admin1 label or point wrong) |

## What the errors teach
- **Misplaced:** the remaining false positives are common or generic names in megacities (M11). The guards (uniqueness within 50 km, level conflict, numeral conflict) removed most of them; before the guards were added, DR Congo produced 224 "misplaced" pairs (57 after). M03 shows that a numeral on only one side ("Tchiniambi" vs "Tchiniambi 2") still slips through.
- **Missing:** the one false "missing" was a *closed and renamed* hospital whose successor is tagged only `building=hospital`. Matching on name could not catch that, and it is a WHO-list staleness problem as much as an OSM one.
- **Duplicates:** pharmacy brand names collide (D04). The 143 pharmacy-only groups should be triaged before being published as tasks.
- **Anomalies:** the "outside country" test inherits NE 10m border error at disputed borders (Ethiopia–Eritrea, the Ilemi triangle). Flags within roughly 5 km of such borders should be read as "check", not "error".
