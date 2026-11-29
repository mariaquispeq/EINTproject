# Stage 2, publications (OpenAlex): from the API to 01_raw, then to 02_clean.
# Run from the replication folder: python code/02_publications.py   (or python run.py)
# The download runs only if 01_raw has no openalex_dc_works_*.jsonl.gz yet. It needs a free API key
# (required by OpenAlex since February 2026; openalex.org/settings/api), read from an environment variable:
#   Windows PowerShell:  $env:OPENALEX_API_KEY="your_key"      macOS/Linux:  export OPENALEX_API_KEY=your_key
# Query, window and keyword lists: code/config.py and decisions.md (D13). The raw JSON is never edited.
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

from config import CLEAN, ENGINEERING_FIELD, EU, OPENALEX_QUERY, PAPER_AIR, PAPER_LIQUID, PUB_TYPES, PUB_YEARS, RAW

API = "https://api.openalex.org/works"
SELECT = "id,doi,display_name,publication_year,type,authorships,primary_topic,cited_by_count,abstract_inverted_index"


def get(params, tries=8):
    """One API call, with waits on rate limits (HTTP 429) and server errors."""
    params = {**params, "api_key": os.environ.get("OPENALEX_API_KEY", "")}
    url = API + "?" + urllib.parse.urlencode(params, safe=':,|()"*')
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(url, timeout=90) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code in (429, 500, 502, 503, 504) and attempt < tries:
                time.sleep(5 * attempt)
                continue
            raise
        except urllib.error.URLError:
            if attempt < tries:
                time.sleep(5 * attempt)
                continue
            raise


# 1. raw data: downloaded once, then reused --------------------------------------------------------------------
raw_files = sorted(RAW.glob("openalex_dc_works_*.jsonl.gz"))
if not raw_files:
    if not os.environ.get("OPENALEX_API_KEY"):
        sys.exit("no OpenAlex download in 01_raw and no OPENALEX_API_KEY set: see the top of this script")
    stamp = dt.date.today().isoformat()
    flt = f"{OPENALEX_QUERY},publication_year:{PUB_YEARS[0]}-{PUB_YEARS[1]}"
    path = RAW / f"openalex_dc_works_{stamp}.jsonl.gz"
    cursor, n, total = "*", 0, None
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        while cursor:
            page = get({"filter": flt, "per-page": 200, "cursor": cursor, "select": SELECT})
            total = page["meta"]["count"]
            for work in page["results"]:
                fh.write(json.dumps(work, ensure_ascii=False) + "\n")
                n += 1
            cursor = page["meta"].get("next_cursor") if page["results"] else None
            print(f"  downloaded {n} of {total}")
    norm = get({"filter": f"publication_year:{PUB_YEARS[0]}-{PUB_YEARS[1]},primary_topic.field.id:{ENGINEERING_FIELD}",
                "group_by": "publication_year"})
    pd.DataFrame([{"year": int(g["key"]), "engineering_works": g["count"]} for g in norm["group_by"]]) \
        .sort_values("year").to_csv(RAW / f"openalex_engineering_by_year_{stamp}.csv", index=False)
    print(f"downloaded {n} works (API count {total}) on {stamp}: add the query, date and count to sources.md")
    raw_files = [path]

works = [json.loads(line) for line in gzip.open(raw_files[-1], "rt", encoding="utf-8")]
norm = pd.read_csv(sorted(RAW.glob("openalex_engineering_by_year_*.csv"))[-1])
print(f"raw: {len(works)} works in {raw_files[-1].name}; normaliser for {len(norm)} years")


# 2. clean: one row per work ------------------------------------------------------------------------------------
def abstract(inv):
    """OpenAlex stores the abstract as word -> positions; rebuild the text."""
    if not inv:
        return ""
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


EU27 = set(EU) - {"EP"}
rows = []
for w in works:
    text = f"{w.get('display_name') or ''} {abstract(w.get('abstract_inverted_index'))}".lower()
    countries = {c for a in w.get("authorships", []) for c in a.get("countries", [])}
    inst = [i for a in w.get("authorships", []) for i in a.get("institutions", [])]
    rows.append({
        "id": w["id"], "doi": w.get("doi") or "", "year": w.get("publication_year"), "type": w.get("type"),
        "title": w.get("display_name") or "", "cited_by_count": w.get("cited_by_count", 0),
        "countries": ";".join(sorted(countries)),
        "author_cn": int("CN" in countries), "author_us": int("US" in countries),
        "author_eu": int(bool(countries & EU27)),
        "has_company": int(any(i.get("type") == "company" for i in inst)),
        "companies": ";".join(sorted({i.get("display_name", "") for i in inst if i.get("type") == "company"})),
        "liquid_kw": int(any(k in text for k in PAPER_LIQUID)),
        "air_kw": int(any(k in text for k in PAPER_AIR)),
        "has_abstract": int(bool(w.get("abstract_inverted_index"))),
    })
pubs = pd.DataFrame(rows)
n0 = len(pubs)
pubs = pubs.drop_duplicates("id")
pubs = pubs[pubs.type.isin(PUB_TYPES) & pubs.year.between(*PUB_YEARS)]
pubs.to_csv(CLEAN / "openalex_works.csv", index=False)
print(f"clean: {len(pubs)} works kept of {n0} ({n0 - len(pubs)} duplicates or other types); "
      f"{pubs.has_abstract.mean():.0%} with an abstract; {pubs.has_company.mean():.1%} with a company author")
norm.to_csv(CLEAN / "openalex_engineering_by_year.csv", index=False)

# 3. hand check (D13): 100 random works read by a person, relevant or not, liquid or air ----------------------------
check_file = CLEAN / "openalex_manual_check.csv"
if check_file.exists():
    chk = pd.read_csv(check_file, encoding="utf-8-sig")
    chk = chk[chk.relevant.isin([0, 1])]
    if len(chk):
        print(f"hand check: {len(chk)} works read; precision {chk.relevant.mean():.0%} relevant to data-centre cooling")
else:
    sample = pubs.sample(min(100, len(pubs)), random_state=2026)[["id", "year", "title", "liquid_kw", "air_kw"]]
    for col in ["relevant", "liquid_true", "air_true", "checked_by", "note"]:
        sample[col] = ""
    sample.to_csv(CLEAN / "openalex_sample_to_check.csv", index=False, encoding="utf-8-sig")
    print("wrote 02_clean/openalex_sample_to_check.csv: fill it (1/0) and save it as openalex_manual_check.csv")
