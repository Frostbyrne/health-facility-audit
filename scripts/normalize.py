import re
from unidecode import unidecode

# Generic facility-level words (EN / FR / PT / Swahili + common abbreviations).
# Specialty words (maternity, eye, dental, pharmacy, lab, ...) are deliberately KEPT as distinctive.
GENERIC = set("""
hospital hospitals hosp hopital hopitaux hospitalier hospitaliere hospitali
health healthcare care sante saude afya
centre center centres centers centro centr ctr
clinic clinics clinique cliniques clinica polyclinic polyclinique policlinica
dispensary dispensaries dispensaire dispensario zahanati kituo cha
post posts poste posto hut huts case
unit unite unidade station facility facilities establishment
primary secondary tertiary basic comprehensive integrated integre integree integrado
district sub subdistrict county subcounty regional region provincial province prefectoral prefecture
municipal municipality communal commune urban urbain urbaine urbano rural rurale
community communautaire comunitario general generale geral reference referral referencia
national state govt government gouvernement public publique
medical medicale medicaux medico medicosocial social sociale sanitaire sanitaria sanitario
promotion arrondissement antenne chirurgicale avec
satellite model cottage mission level type
mch phc phcc phcu chc chps compound cbhps planning services based
hc hp hf cs csi csps csb csr csu csc cscom cma cmc cmu cm csa cmi chr chd chu chp hd hgr hr
us psr ps sp ds dh gh rhc bhc bhu cds cdsi bds cse cms hz hgr chdz chz chuz
zone departemental departmental villageoise soins peripherique peripheral infirmerie
the of and de du des la le les l d et do da dos das e em na no a au aux
""".split())

ROMAN = {"i", "ii", "iii", "iv", "v"}
_split = re.compile(r"[^a-z0-9]+")


ALIAS = {"st": "saint", "ste": "sainte", "sect": "secteur", "sec": "secteur", "mt": "mount", "mtakatifu": "saint", "sao": "saint", "santo": "saint", "santa": "sainte"}


def tokens(name):
    if not isinstance(name, str):
        return []
    s = unidecode(name).lower()
    s = s.replace("h/c", " hc ").replace("h/p", " hp ").replace("p.h.c", " phc ")
    return [ALIAS.get(t, t) for t in _split.split(s) if t]


def distinctive(name):
    """Sorted-free distinctive token string (order kept; token_sort_ratio handles order)."""
    raw = tokens(name)
    toks = []
    for i, t in enumerate(raw):
        if t in GENERIC:
            continue
        # roman level numerals are generic only after a generic word (HC II, CSB II, Rural II), not after a place name (Bubanza I)
        if t in ROMAN and (i == 0 or raw[i - 1] in GENERIC or raw[i - 1] in ROMAN):
            continue
        toks.append(t)
    # csb1 / csb2 / hcii style fused codes
    toks = [t for t in toks if not re.fullmatch(r"(csb|hc|cs|csr|csi|us)[0-9ivx]+", t)]
    return " ".join(toks)


def full_norm(name):
    return " ".join(tokens(name))


_NUM = re.compile(r"^(\d+|i|ii|iii|iv|v|vi|vii|viii|ix|x|[a-h])$")


def numerals(d):
    return {t for t in d.split() if _NUM.match(t)}


def num_conflict(a, b):
    """True when both names carry ordinal/number/letter tokens and they differ (Bubanza I vs II, secteur 7 vs 8, 'A' vs 'B')."""
    na, nb = numerals(a), numerals(b)
    return bool(na) and bool(nb) and na != nb
