# Settings shared by every script in code/. Change a value here only together with a new row in
# decisions.md (the decision number is given next to each setting).
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # the replication folder
RAW, CLEAN, IND, FIG = (ROOT / d for d in ("01_raw", "02_clean", "03_indicators", "04_figures"))
for _folder in (RAW, CLEAN, IND, FIG):
    _folder.mkdir(exist_ok=True)                    # the stage folders exist even in a fresh copy

# D2. The field: CPC H05K7/20709 and its 14 subgroups (frozen). Hybrid families count as air and as liquid.
AIR = ["H05K7/20718", "H05K7/20727", "H05K7/20736", "H05K7/20745", "H05K7/20754"]
LIQUID = ["H05K7/20763", "H05K7/20772", "H05K7/20781", "H05K7/2079",
          "H05K7/208", "H05K7/20809", "H05K7/20818", "H05K7/20827"]
THERMAL = ["H05K7/20836"]
FIELD = ["H05K7/20709"] + AIR + LIQUID + THERMAL     # 15 codes

# D1. Window: priority years 2015-2023, two periods; 2010-2014 only for the newcomer look-back (D11).
YEARS = list(range(2015, 2024))
LOOKBACK_FROM = 2010
PERIODS = {"2015-2019": range(2015, 2020), "2020-2023": range(2020, 2024)}

# D4. The three views, applied to the field and to the benchmark alike.
VIEWS = {"all": "All families",
         "xcnonly": "Excluding China-only families",
         "xcnprio": "Excluding Chinese-priority families"}

# D8. Origin groups by priority country (labelled "X-priority", never "X firms").
EU = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV",
      "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE", "EP"]
ORIGIN_GROUPS = {"CN": ["CN"], "US": ["US"], "EU": EU, "JP": ["JP"], "KR": ["KR"], "TW": ["TW"]}

# D12. How many leading firms the robustness test removes.
TOP_N_REMOVED = 5

# D7. Lens export columns: our name -> the column name in the CSV export.  [VERIFY on the first export:
# run python code/01_patents.py once; it lists the columns it found if one is missing.]
LENS_COLS = {
    "lens_id": "Lens ID",
    "jurisdiction": "Jurisdiction",
    "priority_numbers": "Priority Numbers",
    "priority_date": "Earliest Priority Date",
    "applicants": "Applicants",
    "cpc": "CPC Classifications",
    "family_size": "Simple Family Size",
    "cited_by": "Cited by Patent Count",
    "title": "Title",
}
# Optional: if the export has a family identifier or member list, name its column here and the script
# uses it instead of the priority numbers to build families (D7).
LENS_FAMILY_COL = None          # e.g. "Simple Family Members"
LENS_SEP = ";;"                 # Lens separates several values in one cell with ";;"

# D13. Publications (OpenAlex): the frozen query, the window and the normaliser.
OPENALEX_QUERY = ('title_and_abstract.search:("data center" OR "data centre" OR "data centers" OR "data centres") '
                  'AND (cooling OR "liquid cooling" OR "immersion cooling" OR "thermal management")')
PUB_YEARS = (2015, 2025)
ENGINEERING_FIELD = "fields/22"
PUB_TYPES = ["article", "review", "preprint", "book-chapter"]
# keyword classes for papers, searched in title + abstract (lower case)
PAPER_LIQUID = ["liquid cool", "liquid-cool", "immersion", "cold plate", "cold-plate", "two-phase", "two phase",
                "direct-to-chip", "direct to chip", "direct liquid", "water-cooled", "water cooled", "dielectric fluid",
                "rear door heat exchanger", "rear-door heat exchanger"]
PAPER_AIR = ["air cool", "air-cool", "airflow", "air flow", "hot aisle", "cold aisle", "aisle containment",
             "free cooling", "economizer", "economiser", "evaporative", "crac", "crah", "raised floor"]

# Figures: black and white, readable when printed (brief section 4).
FIG_WIDTH_IN = 6.3
DPI = 300
