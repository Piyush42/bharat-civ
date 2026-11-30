"""District metrics from Census 2011 (640 districts, Primary Census Abstract + Houselisting tables)."""
import json, os
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "raw", "dist")
d = pd.read_csv(os.path.join(RAW, "pct.csv"))
d = d[[c for c in d.columns if not c.endswith("_%") and not c.startswith("Unnamed")]]

def pct(a, b):
    return None if not b else round(100.0 * a / b, 2)

REL = ["Hindus", "Muslims", "Christians", "Sikhs", "Buddhists", "Jains", "Others_Religions"]
out = {}
for _, r in d.iterrows():
    pop, hh, w = r["Population"], r["Households"], r["Workers"]
    rel = {k: r[k] for k in REL}
    top = max(rel, key=rel.get)
    farm = r["Cultivator_Workers"] + r["Agricultural_Workers"]
    pp = r["Total_Power_Parity"]
    out[int(r["District code"])] = {
        "name": r["District name"], "census_state": r["State name"].title(),
        "pop": int(pop),
        "sex_ratio": round(1000 * r["Female"] / r["Male"]),
        "lit": pct(r["Literate"], pop),
        "flit": pct(r["Female_Literate"], r["Female"]),
        "grad": pct(r["Graduate_Education"], r["Total_Education"]),
        "urban_hh": pct(r["Urban_Households"], hh),
        "wpr": pct(w, pop), "fwpr": pct(r["Female_Workers"], r["Female"]),
        "farm": pct(farm, w), "cult": pct(r["Cultivator_Workers"], w), "aglab": pct(r["Agricultural_Workers"], w),
        "hhind": pct(r["Household_Workers"], w), "other": pct(r["Other_Workers"], w),
        "sc": pct(r["SC"], pop), "st": pct(r["ST"], pop),
        "faith": top.replace("_Religions", "").rstrip("s") if top != "Others_Religions" else "Other",
        "faith_share": pct(rel[top], pop),
        "muslim": pct(r["Muslims"], pop), "christian": pct(r["Christians"], pop), "sikh": pct(r["Sikhs"], pop), "buddhist": pct(r["Buddhists"], pop),
        "elec": pct(r["Housholds_with_Electric_Lighting"], hh), "lpg": pct(r["LPG_or_PNG_Households"], hh),
        "latrine": pct(r["Having_latrine_facility_within_the_premises_Total_Households"], hh),
        "tap": pct(r["Main_source_of_drinking_water_Tapwater_Households"], hh),
        "tv": pct(r["Households_with_Television"], hh), "phone": pct(r["Households_with_Telephone_Mobile_Phone"], hh),
        "twowheeler": pct(r["Households_with_Scooter_Motorcycle_Moped"], hh), "car": pct(r["Households_with_Car_Jeep_Van"], hh),
        "computer": pct(r["Households_with_Computer"], hh), "internet": pct(r["Households_with_Internet"], hh),
        "young": pct(r["Age_Group_0_29"], pop),
        "rich": pct(r["Power_Parity_Above_Rs_545000"] + r["Power_Parity_Rs_330000_545000"], pp),
        "poor": pct(r["Power_Parity_Less_than_Rs_45000"], pp),
    }
nat = d.sum(numeric_only=True)
national = {"lit": pct(nat["Literate"], nat["Population"]), "farm": pct(nat["Cultivator_Workers"] + nat["Agricultural_Workers"], nat["Workers"]),
            "other": pct(nat["Other_Workers"], nat["Workers"]), "hhind": pct(nat["Household_Workers"], nat["Workers"]),
            "grad": pct(nat["Graduate_Education"], nat["Total_Education"]), "car": pct(nat["Households_with_Car_Jeep_Van"], nat["Households"]),
            "computer": pct(nat["Households_with_Computer"], nat["Households"]), "internet": pct(nat["Households_with_Internet"], nat["Households"]),
            "pop": int(nat["Population"])}
json.dump({"districts": out, "national": national}, open(os.path.join(os.path.dirname(__file__), "build", "districts.json"), "w"))
print(len(out), national)
print(pd.Series([v["faith"] for v in out.values()]).value_counts().to_dict())
