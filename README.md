# Bharat Civ

A Civilization-style hex map of India built from real public data, inspired by Andrej Karpathy's [USA Civ](https://karpathy.ai/usaciv/).

- 10,112 hexes of 20 km, each with real SRTM elevation, terrain, rivers, state and Census 2011 district.
- 640 districts with 23 Census 2011 lenses (workforce, literacy, faith, household amenities, and more).
- State economy lenses: GSDP, per-capita NSDP, growth, HDI, life expectancy.
- 77 cities with Civ-style districts, 47 wonders (UNESCO sites + modern record-holders), 34 strategic resources.
- Opens on the Q2 FY2026-27 (Jul–Sep 2026) GDP release from MoSPI as the "turn report".
- Advisors and an Explorer (sortable table + scatter plot for states or districts).

## Run

The page is static. Serve the folder and open `index.html`:

```sh
python3 -m http.server 8000   # then open http://localhost:8000
```

## Rebuild the data

```sh
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt
./fetch_raw.sh
.venv/bin/python build_geo.py        # hex grid, elevation (cached), terrain, districts
.venv/bin/python build_data.py       # state statistics
.venv/bin/python build_districts.py  # Census 2011 district metrics
.venv/bin/python pack.py && cp build/data.json data.json
```

`HEX_KM` (default 20) sets the hex size. Elevation comes from OpenTopoData (SRTM 90 m) and is cached in `raw/elev_cache.json`.

## Sources

| Layer | Source |
|---|---|
| State boundaries | datameet `states.geojson` (2019-era; Ladakh shown inside J&K) |
| District boundaries | datameet `Districts/Census_2011` |
| District statistics | Census 2011 PCA + Houselisting tables (Kaggle "india-districts-census-2011" via a GitHub copy) |
| State GSDP, per capita, population, literacy, HDI | Wikipedia tables citing MoSPI, Census, Global Data Lab |
| Elevation | OpenTopoData SRTM 90 m; Open-Meteo (Copernicus DEM) for part of the cache |
| Rivers | Natural Earth 10m centerlines |
| Q2 FY27 GDP | MoSPI press note, 30 Nov 2026 |
| Cities, wonders, resources | Hand-curated (`curated.py`); rules in the file |

## Caveats

- District data is from Census 2011 (640 districts; there are about 780 today).
- No district GDP: no consistent national series exists.
- District literacy is % of all ages; the official rate uses age 7+.
- Terrain is derived from elevation plus simple biome rules.
