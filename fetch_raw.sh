#!/usr/bin/env bash
# Download the public source files into raw/. Elevation is fetched by build_geo.py (cached in raw/elev_cache.json).
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p raw/dist; cd raw
curl -sL -o states.geojson https://raw.githubusercontent.com/datameet/maps/master/website/docs/data/geojson/states.geojson
curl -sL -o rivers.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson
for p in List_of_Indian_states_and_union_territories_by_GDP List_of_Indian_states_and_union_territories_by_GDP_per_capita \
         List_of_states_and_union_territories_of_India_by_population List_of_Indian_states_and_union_territories_by_Human_Development_Index; do
  curl -sL -A "indiaciv-research/1.0" -o "$p.html" "https://en.wikipedia.org/wiki/$p"
done
curl -sL -A "indiaciv-research/1.0" -o literacy.html https://en.wikipedia.org/wiki/Literacy_in_India
cd dist
for ext in shp dbf shx prj; do curl -sL -O "https://raw.githubusercontent.com/datameet/maps/master/Districts/Census_2011/2011_Dist.$ext"; done
curl -sL -o pct.csv https://raw.githubusercontent.com/mrbansal0001/IndiadataHub/HEAD/districtwise_data_percentages11_incsv.csv
