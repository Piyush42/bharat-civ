"""Join state statistics (Wikipedia tables citing MoSPI / Census / Global Data Lab) onto geojson state names."""
import json, os, re
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "raw")
OUT = os.path.join(os.path.dirname(__file__), "build")

ALIAS = {
    "andaman and nicobar islands": "Andaman & Nicobar Island", "andaman & nicobar islands": "Andaman & Nicobar Island",
    "andaman and nicobar": "Andaman & Nicobar Island",
    "arunachal pradesh": "Arunanchal Pradesh", "jammu and kashmir": "Jammu & Kashmir", "jammu & kashmir": "Jammu & Kashmir",
    "delhi": "NCT of Delhi", "nct of delhi": "NCT of Delhi", "national capital territory of delhi": "NCT of Delhi",
    "dadra and nagar haveli and daman and diu": "Dadara & Nagar Havelli", "dadra and nagar haveli": "Dadara & Nagar Havelli",
    "daman and diu": "Daman & Diu", "pondicherry": "Puducherry", "orissa": "Odisha",
}
geo_names = {f["properties"]["ST_NM"] for f in json.load(open(os.path.join(RAW, "states.geojson")))["features"]}
low = {n.lower(): n for n in geo_names}

def norm(s):
    s = re.sub(r"\[.*?\]|\*|\(.*?\)", "", str(s)).strip().lower()
    s = re.sub(r"\s+", " ", s)
    return ALIAS.get(s) or low.get(s)

def num(v):
    s = re.sub(r"\[.*?\]", "", str(v))
    s = re.sub(r"[^0-9.\-]", "", s)
    try: return float(s)
    except ValueError: return None

S = {n: {"name": n} for n in geo_names}
def put(table, name_col, val_col, key, scale=1.0):
    for _, row in table.iterrows():
        n = norm(row.iloc[name_col] if isinstance(name_col, int) else row[name_col])
        v = num(row.iloc[val_col] if isinstance(val_col, int) else row[val_col])
        if n and v is not None and key not in S[n]:
            S[n][key] = round(v * scale, 3)

gdp = pd.read_html(os.path.join(RAW, "List_of_Indian_states_and_union_territories_by_GDP.html"))
put(gdp[2], 0, -1, "gsdp_bn")        # GSDP 2022-23, current prices, Rs billion (MoSPI)
put(gdp[3], 0, -1, "gsdp_growth")    # nominal GSDP growth 2022-23 %
pc = pd.read_html(os.path.join(RAW, "List_of_Indian_states_and_union_territories_by_GDP_per_capita.html"))
t = pc[3]
put(t, 1, "2023-24", "nsdp_pc")       # per-capita NSDP 2023-24, Rs (MoSPI)
put(t, 1, "2022-23", "nsdp_pc")
pop = pd.read_html(os.path.join(RAW, "List_of_states_and_union_territories_of_India_by_population.html"))[1]
pop.columns = [" ".join(map(str, c)) for c in pop.columns]
cols = list(pop.columns)
put(pop, 1, 2, "pop_2024")
urban_pct = [c for c in cols if "Urban" in c and "%" in c][0]
area_col = [c for c in cols if "Area" in c][0]
sex_col = [c for c in cols if "Sex ratio" in c][0]
put(pop, 1, urban_pct, "urban_pct")
put(pop, 1, area_col, "area_km2")
put(pop, 1, sex_col, "sex_ratio")
lit = pd.read_html(os.path.join(RAW, "literacy.html"))[5]
put(lit, 0, "2011", "literacy")
hdi = pd.read_html(os.path.join(RAW, "List_of_Indian_states_and_union_territories_by_Human_Development_Index.html"))
put(hdi[3], 1, 2, "hdi")
h6 = hdi[6]; h6.columns = [" ".join(map(str, c)) for c in h6.columns]
le = [c for c in h6.columns if "Life expectancy" in c and "Total" in c][0]
put(h6, 0, le, "life_exp")

for n, d in sorted(S.items()):
    print(f"{n:28s}", {k: v for k, v in d.items() if k != 'name'})
json.dump(S, open(os.path.join(OUT, "states.json"), "w"), indent=0)
