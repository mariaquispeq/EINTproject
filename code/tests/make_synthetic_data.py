# Rehearsal only: builds a COPY of this folder filled with FAKE data, so the pipeline can be tried before
# the real downloads exist. Never run it inside the real folder and never cite its numbers.
# Usage, from the replication folder:  python code/tests/make_synthetic_data.py ../dc_cooling_rehearsal
#                               then:  cd ../dc_cooling_rehearsal  and  python run.py
import gzip
import json
import random
import shutil
import sys
from pathlib import Path

import pandas as pd

SRC = Path(__file__).resolve().parents[2]
DST = Path(sys.argv[1] if len(sys.argv) > 1 else SRC.parent / "dc_cooling_rehearsal").resolve()
if DST == SRC:
    sys.exit("choose a folder other than the real one")
shutil.copytree(SRC, DST, dirs_exist_ok=True, ignore=shutil.ignore_patterns("lens_field_*", "openalex_*"))
sys.path.insert(0, str(DST / "code"))
from config import AIR, LIQUID, THERMAL   # noqa: E402

rng = random.Random(7)
firms = {"NVIDIA CORP": (2020, "US", 0.8), "INSPUR SUZHOU INTELLIGENT TECH CO LTD": (2015, "CN", 0.6),
         "ZHENGZHOU YUNHAI INFORMATION TECH CO LTD": (2016, "CN", 0.5), "HUAWEI TECH CO LTD": (2015, "CN", 0.6),
         "INTERNATIONAL BUSINESS MACHINES CORP": (2010, "US", 0.5), "INVENTEC PUDONG TECHNOLOGY CORP": (2018, "TW", 0.6),
         "WIWYNN CORP": (2019, "TW", 0.7), "GOOGLE LLC": (2012, "US", 0.6), "VERTIV CORP": (2012, "US", 0.4),
         "SCHNEIDER ELECTRIC IT CORP": (2010, "US", 0.3), "SUBMER TECHNOLOGIES SL": (2019, "ES", 0.9),
         "COOLIT SYSTEMS INC": (2014, "CA", 0.9), "DELL PRODUCTS LP": (2011, "US", 0.5),
         "SHENZHEN XYZ ENERGY SAVING TECH CO LTD": (2021, "CN", 0.5), "ZHANG WEI": (2010, "CN", 0.4),
         "TSINGHUA UNIVERSITY": (2012, "CN", 0.5)}
names = list(firms)
docs, fam_id = [], 0
for year in range(2010, 2024):
    n = int(300 * 1.18 ** (year - 2010) * (1.5 if year >= 2020 else 1))
    for _ in range(n):
        fam_id += 1
        app = rng.choice([a for a in names if firms[a][0] <= year] or names)
        cn = firms[app][1] == "CN" or rng.random() < 0.15
        liquid_p = min(0.9, 0.35 + 0.05 * max(0, year - 2018) + 0.2 * (firms[app][2] - 0.5))
        codes = (rng.sample(LIQUID, 1) if rng.random() < liquid_p else []) + (rng.sample(AIR, 1) if rng.random() < 0.5 else [])
        codes = codes or rng.sample(THERMAL + ["H05K7/20709"], 1)
        prio_cc = "CN" if cn else firms[app][1] if firms[app][1] != "ES" else "ES"
        prio = f"{prio_cc} {year}{fam_id:07d} A"
        offices = ["CN"] if (cn and rng.random() < 0.7) else sorted({prio_cc if prio_cc != "ES" else "EP", "US", rng.choice(["CN", "EP", "JP", "WO"])})
        for off in offices:
            docs.append({"#": len(docs) + 1, "Jurisdiction": off, "Kind": "A1", "Lens ID": f"{len(docs):03d}-{fam_id:06d}",
                         "Priority Numbers": prio, "Earliest Priority Date": f"{year}-{rng.randint(1, 12):02d}-15",
                         "Title": "Cooling device for server racks", "Applicants": app,
                         "CPC Classifications": ";;".join(codes + ["H05K7/20"]), "Simple Family Size": str(len(offices)),
                         "Cited by Patent Count": str(rng.randint(0, 20) if year < 2021 else rng.randint(0, 3))})
docs = pd.DataFrame(docs)
docs.to_csv(DST / "01_raw" / "lens_field_2010-2023_SYNTHETIC.csv", index=False)

# fake UI counts consistent with the fake export, plus fake benchmarks
counts = pd.read_csv(DST / "01_raw" / "lens_counts.csv", dtype=str, keep_default_na=False)
fam = docs.groupby("Priority Numbers").agg(year=("Earliest Priority Date", lambda s: int(s.iloc[0][:4])),
                                           offices=("Jurisdiction", lambda s: set(s) - {"WO"}),
                                           cpc=("CPC Classifications", "first"))
fam["xcnonly"] = fam.offices.map(lambda o: o != {"CN"})
fam["xcnprio"] = ~fam.index.str.startswith("CN")
def field_count(view, a, b, codes=None):
    d = fam[(fam.year >= a) & (fam.year <= b)]
    if view != "all":
        d = d[d[view]]
    if codes:
        d = d[d.cpc.map(lambda c: any(x in c.split(";;") for x in codes))]
    return len(d)
for i, r in counts.iterrows():
    a, b, v, s = int(r.year_from), int(r.year_to), r.view, r.series
    if s == "field":
        val = field_count(v, a, b)
    elif s == "liquid":
        val = field_count(v, a, b, LIQUID)
    elif s == "air":
        val = field_count(v, a, b, AIR)
    elif s == "bench":
        val = sum(int(3000 * 1.12 ** (y - 2015) * {"all": 1, "xcnonly": 0.45, "xcnprio": 0.38}[v]) for y in range(a, b + 1))
    elif s == "f24f":
        val = sum(int(13000 * 0.97 ** (y - 2015) * {"all": 1, "xcnonly": 0.37}[v]) for y in range(a, b + 1))
    elif s == "keyword_bridge":
        val = int(field_count("all", a, b) * 0.4)
    else:
        val = field_count("all", a, b) // 6
    counts.loc[i, ["families", "records", "retrieved_on", "run_by"]] = [str(val), str(val * 3), "2026-11-20", "TEST"]
counts.to_csv(DST / "01_raw" / "lens_counts.csv", index=False)

# fake OpenAlex download and normaliser
words = ["data", "center", "cooling", "liquid cooling", "airflow", "immersion", "hot aisle", "energy"]
with gzip.open(DST / "01_raw" / "openalex_dc_works_SYNTHETIC.jsonl.gz", "wt", encoding="utf-8") as fh:
    k = 0
    for year in range(2015, 2026):
        for _ in range(int(250 * (1.0 if year < 2022 else 1.6 ** (year - 2021)))):
            k += 1
            text = " ".join(rng.sample(words, 4))
            fh.write(json.dumps({"id": f"https://openalex.org/W{k}", "doi": None, "display_name": f"Study of {text}",
                                 "publication_year": year, "type": rng.choice(["article", "article", "review", "dataset"]),
                                 "cited_by_count": rng.randint(0, 50),
                                 "authorships": [{"countries": [rng.choice(["CN", "US", "DE", "IT", "IN"])],
                                                  "institutions": [{"type": rng.choice(["education", "company", "education"]),
                                                                    "display_name": "X"}]}],
                                 "abstract_inverted_index": {w: [i] for i, w in enumerate(text.split())}}) + "\n")
pd.DataFrame({"year": range(2015, 2026), "engineering_works": [900000 + 40000 * i for i in range(11)]}) \
    .to_csv(DST / "01_raw" / "openalex_engineering_by_year_SYNTHETIC.csv", index=False)
print(f"rehearsal folder with FAKE data: {DST}\nnext: cd there and run  python run.py")
