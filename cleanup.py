"""Normalize free-text columns for the public dataset (case, spelling, synonyms).

Only presentation is changed; no value is invented. Anything not recognized is kept
(with its first letter capitalized if it was all lowercase) and listed in the build
report so a person can review it. The model's original output stays in the pipeline
repo and is never edited.
"""
import re
import pandas as pd

SEP = " | "

# --- plastic types: canonical label -> aliases (lowercase, parenthetical acronym stripped) ---
PLASTICS = {
    "Polyethylene (PE)": ["pe", "polyethylene", "polythene"],
    "Low-density polyethylene (LDPE)": ["ldpe", "lpde", "low-density polyethylene", "low density polyethylene"],
    "High-density polyethylene (HDPE)": ["hdpe", "high-density polyethylene", "high density polyethylene"],
    "Polypropylene (PP)": ["pp", "polypropylene", "ipp"],
    "Polyethylene terephthalate (PET)": ["pet", "pete", "polyethylene terephthalate", "poly(ethylene terephthalate)"],
    "Polystyrene (PS)": ["ps", "polystyrene"],
    "Polyvinyl chloride (PVC)": ["pvc", "polyvinyl chloride", "polyvinylchloride"],
    "Polyamide (PA, nylon)": ["pa", "polyamide", "polyamides", "nylon", "nylon 6", "nylon 66", "nylon 6,6", "nylon-6", "nylon-66", "nylon-6,6", "polyamide 6", "polyamide 6 (nylon 6)"],
    "Poly(methyl methacrylate) (PMMA)": ["pmma", "polymethylmethacrylate", "poly(methyl methacrylate)", "polymethyl methacrylate"],
    "Polyester (PES)": ["pes", "pest", "polyester", "polyesters"],
    "Acrylonitrile butadiene styrene (ABS)": ["abs", "acrylonitrile butadiene styrene"],
    "Polyurethane (PU)": ["pu", "pur", "polyurethane", "polyurethanes"],
    "Ethylene-vinyl acetate (EVA)": ["eva", "evac", "peva", "ethylene-vinyl acetate", "ethylene vinyl acetate"],
    "Polytetrafluoroethylene (PTFE)": ["ptfe", "polytetrafluoroethylene"],
    "Polycarbonate (PC)": ["pc", "polycarbonate", "polycarbonates"],
    "Polyvinyl alcohol (PVA)": ["pva", "pvoh", "polyvinyl alcohol"],
    "Polyacrylonitrile (PAN)": ["pan", "polyacrylonitrile"],
    "Polyacrylamide (PAM)": ["pam", "polyacrylamide"],
    "Polybutylene terephthalate (PBT)": ["pbt", "polybutylene terephthalate"],
    "Polylactic acid (PLA)": ["pla", "polylactic acid"],
    "Polyoxymethylene (POM)": ["pom", "polyoxymethylene"],
    "Cellulose acetate (CA)": ["ca", "cellulose acetate"],
    "Ethylene vinyl alcohol (EVOH)": ["evoh", "ethylene vinyl alcohol"],
    "Polyvinyl acetate (PVAc)": ["pvac", "polyvinyl acetate"],
    "Polysulfone (PSU)": ["psu", "polysulfone"],
    "Polydimethylsiloxane (PDMS)": ["pdms", "polydimethylsiloxane"],
    "Polyphenylene sulfide (PPS)": ["pps", "polyphenylene sulfide"],
    "Polyethylene glycol (PEG)": ["peg", "polyethylene glycol"],
    "Polypropylene glycol (PPG)": ["ppg", "polypropylene glycol"],
    "Polymethylpentene (PMP)": ["pmp", "polymethylpentene"],
    "Polyether ether ketone (PEEK)": ["peek", "polyether ether ketone"],
    "Polyacrylic acid (PAA)": ["paa", "polyacrylic acid"],
    "Ethylene propylene diene monomer (EPDM)": ["epdm", "ethylene propylene diene monomer"],
    "Styrene-butadiene rubber (SBR)": ["sbr", "styrene-butadiene rubber"],
    "Polyvinylidene fluoride (PVDF)": ["pvdf", "polyvinylidene fluoride"],
    "Polyhydroxybutyrate (PHB)": ["phb", "polyhydroxybutyrate"],
    "Thermoplastic elastomer (TPE)": ["tpe", "thermoplastic elastomer"],
    "Linear low-density polyethylene (LLDPE)": ["lldpe", "pe-lld", "linear low-density polyethylene"],
    "Rayon (viscose)": ["rayon", "viscose"],
    "Acrylic": ["acrylic", "acrylics"],
    "Cellulose": ["cellulose"],
    "Cellophane": ["cellophane"],
    "Rubber": ["rubber"],
    "Polyisoprene": ["polyisoprene"],
}
# NOT merged on purpose (ambiguous): PI, PAC, PB, PBA, TPV, SEBS ...-> kept as written, listed for review.

SHAPES = {
    "Fiber": ["fiber", "fibers", "fibre", "fibres", "fibrous", "microfiber", "microfibers", "microfibre", "microfibres", "sợi", "нити"],
    "Fragment": ["fragment", "fragments", "fragmented", "fragmen", "microfragment", "microfragments", "mảnh", "фрагменты"],
    "Film": ["film", "films", "пленка"],
    "Pellet": ["pellet", "pellets", "pelet", "nurdles", "micro-pellets"],
    "Foam": ["foam", "foams"],
    "Sphere": ["sphere", "spheres", "microsphere", "microspheres"],
    "Bead": ["bead", "beads", "microbead", "microbeads"],
    "Granule": ["granule", "granules", "granular"],
    "Filament": ["filament", "filaments", "filamen"],
    "Particle": ["particle", "particles"],
    "Flake": ["flake", "flakes"],
    "Sheet": ["sheet", "sheets"],
    "Foil": ["foil", "foils"],
    "Irregular": ["irregular", "irregularly shaped"],
    "Other": ["other", "others", "other forms"],
}
COLORS = {
    "Gray": ["gray", "grey"], "Transparent": ["transparent", "clear", "colorless", "colourless", "transparan", "bening", "trong suốt"],
    "Translucent": ["translucent", "translucid"], "Colored": ["colored", "coloured"],
    "Other": ["other", "others", "other colours", "other colors"],
    "Multicolor": ["multicolor", "multicoloured", "multicolored", "colorful"],
    "Black": ["black", "hitam"], "Blue": ["blue", "biru", "xanh dương"], "Green": ["green", "hijau", "xanh lá"],
    "Red": ["red", "merah", "đỏ"], "White": ["white", "putih", "trắng"], "Yellow": ["yellow", "kuning"],
    "Brown": ["brown", "coklat"], "Pink": ["pink", "merah jambu"], "Purple": ["purple"], "Orange": ["orange"],
    "Violet": ["violet"], "Silver": ["silver"], "Gold": ["gold"], "Beige": ["beige"], "Amber": ["amber"],
    "Cream": ["cream"], "Turquoise": ["turquoise"],
}

def _inverse(table):
    return {a: label for label, aliases in table.items() for a in aliases}
_P, _S, _C = _inverse(PLASTICS), _inverse(SHAPES), _inverse(COLORS)

def _cap(tok):  # capitalize only if the model gave all lowercase; leave acronyms/proper nouns
    return tok[:1].upper() + tok[1:] if tok.islower() else tok

def _norm_token(tok, table, unmapped, strip_paren=True):
    t = tok.strip()
    if not t:
        return None
    key = re.sub(r"\s+", " ", t.lower())
    if key in table:
        return table[key]
    for sep in ("/", "-"):  # "PE/PET", "PP-PE": split only if every part is a known term
        parts = [p.strip() for p in key.split(sep)]
        if len(parts) > 1 and all(p in table for p in parts) and table is _P:
            return SEP.join(sorted({table[p] for p in parts}))
    if strip_paren:
        k2 = re.sub(r"\s*\(.*?\)\s*$", "", key)
        if k2 in table:
            return table[k2]
    unmapped[t] = unmapped.get(t, 0) + 1
    return _cap(t)

def norm_list(value, table, unmapped, split_slash=False):
    if pd.isna(value):
        return value
    toks = []
    for part in str(value).split("|"):
        toks += part.split("/") if split_slash else [part]
    out = set()
    for t in toks:
        r = _norm_token(t, table, unmapped)
        if r:
            out.update(r.split(SEP))
    return SEP.join(sorted(out)) if out else None

# --- countries: split multi-country lists, one spelling per country ---
COUNTRIES = {"usa": "United States", "us": "United States", "u.s.": "United States", "united states of america": "United States",
    "viet nam": "Vietnam", "czech republic": "Czechia", "turkey": "Türkiye", "turkiye": "Türkiye",
    "republic of korea": "South Korea", "the netherlands": "Netherlands", "england": "United Kingdom", "uk": "United Kingdom"}
# "Korea" alone is left as written: it is ambiguous (North/South), so a person should decide.

def norm_country(v):
    if pd.isna(v):
        return v
    out = set()
    for part in re.split(r"\s*[,;|]\s*", str(v).strip()):
        if part:
            out.add(COUNTRIES.get(part.lower(), part))
    return SEP.join(sorted(out)) if out else None

# --- source water ---
_GROUPS = [  # (group, regex) -- all matching groups are kept
    ("Groundwater", r"ground ?water|\bwells?\b|borehole|aquifer|\bsprings?\b"),
    ("Bottled water", r"bottled|mineral water"),
    ("Tap / drinking water", r"\btap\b|municipal|household|potable|drinking(?! water bottle)|piped|air minum"),
    ("Wastewater", r"waste ?water|sewage|effluent|influent|sludge|wwtp"),
    ("Marine / coastal", r"\bsea\b|seawater|ocean|marine|coastal|estuar|\bbay\b|harbo|brackish|\bgulf\b"),
    ("River / stream", r"river|stream|creek|canal"),
    ("Lake / reservoir", r"lake|pond|reservoir|lagoon"),
    ("Precipitation", r"\brain|snow|\bice\b|atmospheric"),
]
def source_water_groups(v):
    if pd.isna(v):
        return v
    s = str(v).lower()
    found = [g for g, rx in _GROUPS if re.search(rx, s)]
    if "Bottled water" in found and not re.search(r"\btap\b|municipal|household|piped", s):
        found = [g for g in found if g != "Tap / drinking water"]
    if not found:
        found = ["Surface water"] if re.search(r"surface|superficial|fresh ?water|inland", s) else ["Other"]
    return SEP.join(found)

def norm_source_water(v):
    if pd.isna(v):
        return v
    s = re.sub(r"\bwaters\b", "water", re.sub(r"\s+", " ", str(v).strip()), flags=re.I)
    words = [w for w in re.findall(r"[A-Za-z]+", s)]
    title_case = len(words) > 1 and all(w[0].isupper() for w in words if len(w) > 3)
    if s.islower():
        return s[:1].upper() + s[1:]
    if title_case and not any(w.isupper() and len(w) > 1 for w in words):
        return s[:1].upper() + s[1:].lower()   # "River Water" -> "River water"
    return s

_NR = {"not reported": "Not reported", "not stated": "Not stated", "not specified": "Not specified"}

def clean(df):
    """Returns (cleaned_df, report_lines)."""
    df, rep, un = df.copy(), [], {"plastic_type": {}, "shape": {}, "color": {}}
    for c, tbl, sl in [("plastic_type", _P, False), ("shape", _S, False), ("color", _C, True)]:
        if c in df:
            df[c] = df[c].map(lambda v: norm_list(v, tbl, un[c], sl))
    if "country" in df:
        before = df["country"].nunique()
        df["country"] = df["country"].map(norm_country)
        rep.append(f"country: {before} distinct strings -> {df['country'].dropna().str.split(' [|] ').explode().nunique()} distinct countries")
    if "source_water" in df:
        df["source_water_group"] = df["source_water"].map(source_water_groups)
        before = df["source_water"].nunique()
        df["source_water"] = df["source_water"].map(norm_source_water)
        rep.append(f"source_water: {before} -> {df['source_water'].nunique()} distinct values")
    for c in df.columns:  # unify capitalization of the explicit "not reported"-style values
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: _NR.get(v.strip().lower(), v) if isinstance(v, str) else v)
    for c, u in un.items():
        rep.append(f"{c}: {df[c].dropna().str.split(' [|] ').explode().nunique()} distinct values after cleanup; "
                   f"{len(u)} not in lookup table (kept as written): " +
                   ", ".join(f"{k} ({n})" for k, n in sorted(u.items(), key=lambda kv: -kv[1])))
    return df, rep
