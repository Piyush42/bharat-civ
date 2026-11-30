"""Pack geo + state stats + curated layers into one compact data.json for the page."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from curated import CITIES, WONDERS, RESOURCES, RULES, GDP_Q2

B = os.path.join(os.path.dirname(__file__), "build")
geo = json.load(open(os.path.join(B, "geo.json")))
states = json.load(open(os.path.join(B, "states.json")))
states["Telangana"]["literacy"] = 66.5  # Census 2011 figure for the districts that became Telangana

s, KX = geo["s"], geo["kx"]
def ll_to_hex(lon, lat):
    x, y = lon * KX, lat * 111.32
    r = y / (1.5 * s); q = x / (math.sqrt(3) * s) - r / 2
    # cube round
    cx, cz = q, r; cy = -cx - cz
    rx, ry, rz = round(cx), round(cy), round(cz)
    dx, dy, dz = abs(rx - cx), abs(ry - cy), abs(rz - cz)
    if dx > dy and dx > dz: rx = -ry - rz
    elif dy > dz: ry = -rx - rz
    else: rz = -rx - ry
    return rx, rz

hexes = geo["hexes"]
idx = {(h["q"], h["r"]): i for i, h in enumerate(hexes)}
def nearest_land(lon, lat):
    q, r = ll_to_hex(lon, lat)
    if (q, r) in idx: return idx[(q, r)]
    best, bd = None, 1e9
    for i, h in enumerate(hexes):
        d = (h["lon"] - lon) ** 2 + (h["lat"] - lat) ** 2
        if d < bd: best, bd = i, d
    return best

snames = sorted(states)
sidx = {n: i for i, n in enumerate(snames)}
TER = ["snow", "colddesert", "mountain", "hills", "jungle", "forest", "mangrove", "rann", "desert", "floodplain", "grassland", "plains", "plateau"]
tidx = {t: i for i, t in enumerate(TER)}

DD = json.load(open(os.path.join(B, "districts.json")))
dcodes = sorted(int(c) for c in DD["districts"])
didx = {c: i for i, c in enumerate(dcodes)}
H = [[h["q"], h["r"], sidx[h["st"]], int(h["elev"]), tidx[h["t"]], h["river"], didx.get(h["dc"], -1)] for h in hexes]
from collections import Counter
districts = []
for c in dcodes:
    d = dict(DD["districts"][str(c)]); d["code"] = c
    hs = [h for h in H if h[6] == didx[c]]
    d["hexes"] = len(hs)
    st = Counter(h[2] for h in hs).most_common(1)
    d["st"] = st[0][0] if st else None
    area = geo["dist_area"].get(str(c))
    d["area"] = round(area) if area else None
    d["dens"] = round(d["pop"] / area) if area else None
    d["pt"] = geo["dist_pt"].get(str(c))
    districts.append(d)
CENSUS_ALIAS = {"Jammu And Kashmir": "Jammu & Kashmir", "Nct Of Delhi": "NCT of Delhi", "Arunachal Pradesh": "Arunanchal Pradesh",
                "Andaman And Nicobar Islands": "Andaman & Nicobar Island", "Dadra And Nagar Haveli": "Dadara & Nagar Havelli", "Daman And Diu": "Daman & Diu",
                "Orissa": "Odisha", "Pondicherry": "Puducherry"}
for d in districts:
    cs = CENSUS_ALIAS.get(d["census_state"], d["census_state"])
    # census state is authoritative, except 2011 Andhra Pradesh, which is split between today's AP and Telangana
    if cs in sidx and cs != "Andhra Pradesh":
        d["st"] = sidx[cs]
    elif cs not in sidx and cs != "Andhra Pradesh":
        print("unmatched census state", cs)
for d in districts:
    if d["st"] is None and d["pt"]:
        # district with no hex: use nearest hex's state
        lon, lat = d["pt"]; i = nearest_land(lon, lat); d["st"] = H[i][2]

rivers = []
for rv in geo["rivers"]:
    run = []
    for lon, lat in rv["c"]:
        if ll_to_hex(lon, lat) in idx: run.append([round(lon, 2), round(lat, 2)])
        else:
            if len(run) > 1: rivers.append({"n": rv["n"], "sr": rv["sr"], "c": run})
            run = []
    if len(run) > 1: rivers.append({"n": rv["n"], "sr": rv["sr"], "c": run})

taken = {}
def place(lat, lon):
    i = nearest_land(lon, lat)
    return i

cities = []
for name, st, lat, lon, pop, dist, nick, note in CITIES:
    hi = place(lat, lon)
    cities.append({"n": name, "st": st, "h": hi, "lat": lat, "lon": lon, "pop": pop, "d": dist, "nick": nick, "note": note})
wonders = [{"n": n, "h": place(la, lo), "lat": la, "lon": lo, "k": k, "y": y, "rule": rule, "note": note} for n, la, lo, k, y, rule, note in WONDERS]
res = [{"n": n, "h": place(la, lo), "k": k, "note": note} for n, la, lo, k, note in RESOURCES]

# per-state counts
for n in snames:
    st = states[n]
    st["hexes"] = sum(1 for h in H if h[2] == sidx[n])
    st["cities"] = sum(1 for c in cities if c["st"] == n)
    st["wonders"] = sum(1 for w in wonders if hexes[w["h"]]["st"] == n)
    if st.get("pop_2024") and st.get("area_km2"):
        st["density"] = round(st["pop_2024"] / st["area_km2"])
    elev = [h[3] for h in H if h[2] == sidx[n]]
    st["mean_elev"] = round(sum(elev) / len(elev)) if elev else None

out = {"districts": districts, "national": DD["national"], "q2": GDP_Q2, "rules": RULES, "terrain": TER, "states": [states[n] for n in snames], "hex": H,
       "rivers": rivers, "cities": cities, "wonders": wonders, "res": res, "s": s, "kx": KX}
json.dump(out, open(os.path.join(B, "data.json"), "w"), separators=(",", ":"))
print(os.path.getsize(os.path.join(B, "data.json")), "bytes;", len(rivers), "river runs")
