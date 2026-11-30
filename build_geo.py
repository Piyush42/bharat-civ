"""Build the hex grid for India: state assignment, real elevation, terrain, coast, rivers."""
import json, math, os, sys, time, urllib.request
from shapely.geometry import shape, Point, LineString
from shapely.prepared import prep
from shapely.strtree import STRtree

RAW = os.path.join(os.path.dirname(__file__), "raw")
OUT = os.path.join(os.path.dirname(__file__), "build")
os.makedirs(OUT, exist_ok=True)

HEX_KM = float(os.environ.get("HEX_KM", "20"))  # center-to-center distance
LAT0 = 22.0
KM_PER_DEG = 111.32
KX = KM_PER_DEG * math.cos(math.radians(LAT0))

def to_xy(lon, lat):
    return lon * KX, lat * KM_PER_DEG

def to_ll(x, y):
    return x / KX, y / KM_PER_DEG

states = json.load(open(os.path.join(RAW, "states.geojson")))
polys, names = [], []
for f in states["features"]:
    g = shape(f["geometry"]).buffer(0)
    polys.append(g.simplify(0.01)); names.append(f["properties"]["ST_NM"])
prepped = [prep(p) for p in polys]
tree = STRtree(polys)

# pointy-top axial hexes. size s: width = sqrt3*s = HEX_KM
s = HEX_KM / math.sqrt(3)
def hex_center(q, r):
    return (math.sqrt(3) * s * (q + r / 2), 1.5 * s * r)

minlon, maxlon, minlat, maxlat = 67.5, 98.0, 6.5, 37.2
x0, y0 = to_xy(minlon, minlat); x1, y1 = to_xy(maxlon, maxlat)
rmin, rmax = int(y0 / (1.5 * s)) - 1, int(y1 / (1.5 * s)) + 1
hexes = []
for r in range(rmin, rmax + 1):
    qmin = int(x0 / (math.sqrt(3) * s) - r / 2) - 1
    qmax = int(x1 / (math.sqrt(3) * s) - r / 2) + 1
    for q in range(qmin, qmax + 1):
        x, y = hex_center(q, r)
        lon, lat = to_ll(x, y)
        p = Point(lon, lat)
        found = -1
        for i in tree.query(p):
            if prepped[i].contains(p):
                found = int(i); break
        if found < 0:
            # small islands / thin coasts: accept if within ~8 km of land
            near = tree.query(p.buffer(0.07))
            for i in near:
                if polys[i].distance(p) < 0.07:
                    found = int(i); break
        if found >= 0:
            hexes.append({"q": q, "r": r, "lon": round(lon, 3), "lat": round(lat, 3), "st": names[found]})
print("hexes", len(hexes), file=sys.stderr)

# make sure tiny UTs get at least one hex
have = {h["st"] for h in hexes}
for i, n in enumerate(names):
    if n not in have:
        c = polys[i].representative_point()
        x, y = to_xy(c.x, c.y)
        rr = round(y / (1.5 * s)); qq = round(x / (math.sqrt(3) * s) - rr / 2)
        for h in hexes:
            if h["q"] == qq and h["r"] == rr:
                h["st"] = n; break
        else:
            lon, lat = to_ll(*hex_center(qq, rr))
            hexes.append({"q": qq, "r": rr, "lon": round(lon, 3), "lat": round(lat, 3), "st": n})
        print("forced", n, file=sys.stderr)

# elevation from OpenTopoData (SRTM 90 m), cached in raw/elev_cache.json.
# The committed cache also holds points fetched earlier from Open-Meteo (Copernicus DEM 90 m);
# a rebuild from an empty cache uses SRTM only.
cache_f = os.path.join(RAW, "elev_cache.json")
cache = json.load(open(cache_f)) if os.path.exists(cache_f) else {}
todo = [h for h in hexes if f'{h["lat"]},{h["lon"]}' not in cache]
print("elevation todo", len(todo), file=sys.stderr)
for i in range(0, len(todo), 100):
    chunk = todo[i:i + 100]
    url = "https://api.opentopodata.org/v1/srtm90m?locations=" + "|".join(f'{h["lat"]},{h["lon"]}' for h in chunk)
    d = None
    for attempt in range(8):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "indiaciv/1.0"}), timeout=60)); break
        except Exception as e:
            print("retry", e, file=sys.stderr); time.sleep(3 + attempt * 5)
    for h, r in zip(chunk, d["results"]):
        cache[f'{h["lat"]},{h["lon"]}'] = r["elevation"] if r["elevation"] is not None else 0
    json.dump(cache, open(cache_f, "w"))
    time.sleep(1.1)
for h in hexes:
    h["elev"] = cache[f'{h["lat"]},{h["lon"]}']

# coast: any neighbour missing
key = {(h["q"], h["r"]) for h in hexes}
NB = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
for h in hexes:
    h["coast"] = int(any((h["q"] + a, h["r"] + b) not in key for a, b in NB))

# rivers from Natural Earth 10m centerlines
riv = json.load(open(os.path.join(RAW, "rivers.geojson")))
river_lines = []
for f in riv["features"]:
    g = shape(f["geometry"])
    nm = f["properties"].get("name") or f["properties"].get("name_en") or ""
    sr = f["properties"].get("scalerank", 9)
    geoms = getattr(g, "geoms", [g])
    for ln in geoms:
        cs = list(ln.coords)
        if any(minlon <= x <= maxlon and minlat <= y <= maxlat for x, y in cs):
            river_lines.append({"n": nm, "sr": sr, "c": [[round(x, 3), round(y, 3)] for x, y in cs[::2] + [cs[-1]]]})
# mark river hexes
rtree_lines = [LineString(r["c"]) for r in river_lines if len(r["c"]) > 1]
rt = STRtree(rtree_lines)
for h in hexes:
    p = Point(h["lon"], h["lat"])
    h["river"] = int(any(rtree_lines[i].distance(p) < 0.12 for i in rt.query(p.buffer(0.12))))

NE = {"Arunanchal Pradesh", "Assam", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Tripura", "Sikkim"}
GANGETIC = {"Uttar Pradesh", "Bihar", "West Bengal", "Punjab", "Haryana", "NCT of Delhi", "Chandigarh"}
CENTRAL_FOREST = {"Chhattisgarh", "Jharkhand", "Odisha"}

def terrain(h):
    e, lat, lon, st = h["elev"], h["lat"], h["lon"], h["st"]
    if e >= 4800: return "snow"
    if e >= 3000 and lon > 75.3 and lat > 32.3: return "colddesert"
    if e >= 2400: return "mountain"
    if st == "West Bengal" and lat < 22.4 and lon > 88.0: return "mangrove"
    if st == "Gujarat" and 23.0 < lat < 24.7 and lon < 71.3 and e < 40: return "rann"
    if (st == "Rajasthan" and lon < 74.2 and e < 600) or (st == "Gujarat" and lat > 24.1 and lon < 72.2): return "desert"
    if st in NE or st == "Andaman & Nicobar Island": return "jungle" if e < 2400 else "mountain"
    if st == "Kerala" or (lon < 77.2 and lat < 21 and 400 < e and h["coast"] == 0 and lon < 74.6 + (21 - lat) * 0.18): return "jungle"
    if e >= 900: return "hills"
    if st in CENTRAL_FOREST and e >= 250: return "forest"
    if st in {"Uttarakhand", "Himachal Pradesh"}: return "forest"
    if st in GANGETIC and e < 300: return "floodplain" if h["river"] else "grassland"
    if e >= 450: return "plateau"
    return "plains" if st in {"Rajasthan", "Gujarat", "Madhya Pradesh", "Maharashtra", "Karnataka", "Telangana", "Andhra Pradesh"} else "grassland"

for h in hexes:
    h["t"] = terrain(h)

import shapefile
sf = shapefile.Reader(os.path.join(RAW, "dist", "2011_Dist"))
dpolys, dcodes, dnames = [], [], []
for sr in sf.shapeRecords():
    g = shape(sr.shape.__geo_interface__).buffer(0)
    dpolys.append(g); dcodes.append(int(sr.record["censuscode"])); dnames.append(sr.record["DISTRICT"])
dprep = [prep(p) for p in dpolys]; dtree = STRtree(dpolys)
for h in hexes:
    p = Point(h["lon"], h["lat"]); h["dc"] = 0
    for i in dtree.query(p):
        if dprep[i].contains(p): h["dc"] = dcodes[i]; break
    if not h["dc"]:
        near = sorted(dtree.query(p.buffer(0.3)), key=lambda i: dpolys[i].distance(p))
        if near: h["dc"] = dcodes[near[0]]
# every district gets at least one hex: smallest districts claim nearest hex not already claimed by a forced district
from collections import Counter
cnt = Counter(h["dc"] for h in hexes)
forced = set()
missing = [i for i, c in enumerate(dcodes) if cnt[c] == 0 and c]
missing.sort(key=lambda i: dpolys[i].area)
for i in missing:
    c = dpolys[i].representative_point()
    cand = sorted((h for h in hexes if (h["q"], h["r"]) not in forced), key=lambda h: (h["lon"] - c.x) ** 2 + (h["lat"] - c.y) ** 2)
    for h in cand:
        if cnt[h["dc"]] > 1 or h["dc"] == 0:
            cnt[h["dc"]] -= 1; h["dc"] = dcodes[i]; cnt[dcodes[i]] += 1; forced.add((h["q"], h["r"])); break
still = [dnames[i] for i, c in enumerate(dcodes) if cnt[c] == 0 and c]
print("districts without hex:", still, file=sys.stderr)
dist_area = {}
for i, c in enumerate(dcodes):
    b = dpolys[i].bounds; lat = (b[1] + b[3]) / 2
    dist_area[c] = dist_area.get(c, 0) + dpolys[i].area * KM_PER_DEG * KM_PER_DEG * math.cos(math.radians(lat))
dist_centroid = {c: [round(dpolys[i].representative_point().x, 3), round(dpolys[i].representative_point().y, 3)] for i, c in enumerate(dcodes)}
print(Counter(h["t"] for h in hexes), file=sys.stderr)
json.dump({"dist_area": dist_area, "dist_pt": dist_centroid, "hex_km": HEX_KM, "s": s, "kx": KX, "hexes": hexes, "rivers": [r for r in river_lines if r["sr"] <= 8]},
          open(os.path.join(OUT, "geo.json"), "w"))
