# Stage 1, patents (Lens.org): from 01_raw to 02_clean.
# Run from the replication folder: python code/01_patents.py   (or python run.py for every stage)
# Reads:  01_raw/lens_counts.csv (counts typed from the Lens results page, one row per query)
#         01_raw/lens_field_*.csv (the export of the field, all documents, priority 2010-2023)
#         02_clean/applicant_rules.csv and 02_clean/applicant_manual_labels.csv (written by hand, D9-D10)
# Writes: 02_clean/lens_counts_tidy.csv, families.csv, family_applicants.csv, applicants_to_label.csv,
#         check_export_vs_ui.csv
# Choices are in decisions.md (D1-D12); nothing in 01_raw is ever changed.
import re
import sys

import pandas as pd

from config import (AIR, CLEAN, EU, FIELD, LENS_COLS, LENS_FAMILY_COL, LENS_SEP, LIQUID, LOOKBACK_FROM, RAW,
                    THERMAL, VIEWS, YEARS)

# 1. the counts typed from the Lens results page ------------------------------------------------------------
counts = pd.read_csv(RAW / "lens_counts.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
for col in ["families", "records", "rerun_families", "pilot_families", "year_from", "year_to"]:
    counts[col] = pd.to_numeric(counts[col].str.replace(",", ""), errors="coerce")
done = counts[counts.families.notna()]
print(f"lens_counts.csv: {len(counts)} queries, {len(done)} with a count "
      f"({', '.join(f'{r}: {n}' for r, n in done.role.value_counts().items())})")
missing = counts[counts.families.isna() & counts.role.str.startswith("core")]
if len(missing):
    print(f"  still to run: {len(missing)} core queries, e.g. {', '.join(missing.count_id.head(5))}")

#    two-person rule (D14): a re-run that differs by more than 1 percent is listed
rr = counts[counts.rerun_families.notna() & counts.families.notna()].copy()
rr["diff_pct"] = 100 * (rr.rerun_families - rr.families) / rr.families
if len(rr):
    bad = rr[rr.diff_pct.abs() > 1]
    print(f"  re-runs: {len(rr)} done, {len(bad)} differ by more than 1% {list(bad.count_id) if len(bad) else ''}")
need = counts[(counts.rerun_required == "yes") & counts.rerun_families.isna()]
if len(need):
    print(f"  re-runs still to do: {len(need)} ({', '.join(need.count_id.head(6))}{' ...' if len(need) > 6 else ''})")

#    the period rows must equal the sum of the yearly rows (a lost or doubled year shows here)
for (s, v), g in done[done.role == "check-sum"].groupby(["series", "view"]):
    yearly = done[(done.role == "core-yearly") & (done.series == s) & (done.view == v) & done.year_from.between(2015, 2019)]
    if len(yearly) == 5:
        print(f"  check {s}/{v}: years 2015-2019 sum to {yearly.families.sum():.0f}, period count {g.families.iloc[0]:.0f}")
pil = done[done.pilot_families.notna()]
if len(pil):
    gap = (100 * (pil.families - pil.pilot_families) / pil.pilot_families).abs().max()
    print(f"  largest gap with the 10-11 Nov pilot: {gap:.1f}% (pilot numbers are never used in the report)")
done.to_csv(CLEAN / "lens_counts_tidy.csv", index=False)

# 2. the export: one row per document, read as text -------------------------------------------------------
files = sorted(RAW.glob("lens_field_*.csv"))
if not files:
    print("no 01_raw/lens_field_*.csv yet: stage 1 stops after the counts")
    sys.exit(0)
docs = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False, encoding="utf-8-sig") for f in files],
                 ignore_index=True)
missing_cols = [c for c in LENS_COLS.values() if c not in docs.columns]
if missing_cols:
    sys.exit(f"columns not found in the export: {missing_cols}\ncolumns in the file: {list(docs.columns)}\n"
             f"set the right names in LENS_COLS in code/config.py (and add a row to decisions.md)")
docs = docs.rename(columns={v: k for k, v in LENS_COLS.items()})
n_files_rows = len(docs)
docs = docs.drop_duplicates("lens_id")
print(f"export: {len(files)} file(s), {n_files_rows} rows, {len(docs)} distinct documents")


def split(cell):
    """The several values Lens puts in one cell, as a list."""
    sep = LENS_SEP if LENS_SEP in cell else ";"
    return [v.strip() for v in str(cell).split(sep) if v.strip()]


def office_of_priority(number):
    """The office of a priority application: its first two letters; for a PCT priority, the receiving office (D8)."""
    n = re.sub(r"[\s/-]", "", number.upper())
    m = re.match(r"(?:WO|PCT)\d{0,4}([A-Z]{2})", n)
    return m.group(1) if m and n[:2] in ("WO", "PC") else n[:2]


# 3. families (D1, D7): the documents of one invention collapse into one row ---------------------------------
if LENS_FAMILY_COL and LENS_FAMILY_COL in docs.columns:
    docs["family_key"] = docs[LENS_FAMILY_COL].map(lambda c: "|".join(sorted(split(c))))
else:
    docs["family_key"] = docs.priority_numbers.map(lambda c: "|".join(sorted({re.sub(r"\s", "", p.upper()) for p in split(c)})))
docs["family_key"] = docs.family_key.where(docs.family_key != "", "LENS:" + docs.lens_id)
docs["year"] = pd.to_datetime(docs.priority_date, errors="coerce").dt.year

rows = []
for key, g in docs.groupby("family_key", sort=False):
    cpcs = {c.replace(" ", "").upper() for cell in g.cpc for c in split(cell)}
    offices = set(g.jurisdiction.str.upper()) - {"WO", ""}
    prio = {office_of_priority(p) for cell in g.priority_numbers for p in split(cell)}
    rows.append({
        "family_key": key,
        "priority_year": g.year.min(),
        "offices": ";".join(sorted(offices)),
        "n_offices": len(offices),
        "priority_offices": ";".join(sorted(prio)),
                "cn_only": int(set(g.jurisdiction.str.upper()) - {""} == {"CN"}),
        "cn_priority": int("CN" in prio),
        "liquid": int(bool(cpcs & set(LIQUID))),
        "air": int(bool(cpcs & set(AIR))),
        "thermal": int(bool(cpcs & set(THERMAL))),
        "in_field": int(bool(cpcs & set(FIELD))),
        "applicants": LENS_SEP.join(sorted({a for cell in g.applicants for a in split(cell)})),
        "family_size": pd.to_numeric(g.family_size, errors="coerce").max(),
        "cited_by": pd.to_numeric(g.cited_by, errors="coerce").max(),
        "documents": len(g),
        "title": next((t for t in g.title if t), ""),
    })
fam = pd.DataFrame(rows)
print(f"families: {len(fam)} from {len(docs)} documents; {int((fam.in_field == 0).sum())} without a field code "
      f"(dropped); {int(fam.priority_year.isna().sum())} without a priority date (dropped)")
fam = fam[(fam.in_field == 1) & fam.priority_year.between(LOOKBACK_FROM, max(YEARS))].copy()
fam["priority_year"] = fam.priority_year.astype(int)
fam["international"] = (fam.n_offices >= 2).astype(int)
#    the three views (D4): which families each view keeps
fam["in_all"] = 1
fam["in_xcnonly"] = 1 - fam.cn_only
fam["in_xcnprio"] = 1 - fam.cn_priority
fam = fam.drop(columns="in_field").sort_values(["priority_year", "family_key"])
fam.to_csv(CLEAN / "families.csv", index=False)
print(f"families.csv: {len(fam)} families, priority {fam.priority_year.min()}-{fam.priority_year.max()}; "
      f"in {min(YEARS)}-{max(YEARS)}: {fam.priority_year.between(min(YEARS), max(YEARS)).sum()}")

# 4. check: the families built here against Lens's own family counts (D7, tolerance 2 percent) -----------------
ui = done[(done.role == "core-yearly") & (done.series == "field")]
check = []
for view in VIEWS:
    for y in YEARS:
        ours = int(fam[(fam.priority_year == y) & (fam[f"in_{view}"] == 1)].shape[0])
        theirs = ui[(ui.view == view) & (ui.year_from == y)].families
        theirs = float(theirs.iloc[0]) if len(theirs) else float("nan")
        check.append({"view": view, "year": y, "families_export": ours, "families_lens_ui": theirs,
                      "diff_pct": round(100 * (ours - theirs) / theirs, 2) if theirs == theirs and theirs else None})
check = pd.DataFrame(check)
check.to_csv(CLEAN / "check_export_vs_ui.csv", index=False)
if check.diff_pct.notna().any():
    worst = check.loc[check.diff_pct.abs().idxmax()]
    flag = "OK" if abs(worst.diff_pct) <= 2 else "CHECK THE FAMILY KEY (D7)"
    print(f"export vs Lens counts: largest gap {worst.diff_pct:+.2f}% ({worst.view}, {worst.year}) -> {flag}")

# 5. applicants (D9, D10): one row per family and applicant, with the firm and its type --------------------------
rules = pd.read_csv(CLEAN / "applicant_rules.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
rules = [(re.compile(r.pattern, re.I), r.firm, r.type, r.hq_country) for r in rules.itertuples()]
labels = pd.read_csv(CLEAN / "applicant_manual_labels.csv", dtype=str, keep_default_na=False, encoding="utf-8-sig")
labels = labels[labels.raw_name != ""].drop_duplicates("raw_name", keep="last").set_index("raw_name")
ACADEMIC = re.compile(r"UNIV|INST|COLLEGE|ACADEM|SCHOOL|LABORATOR|CNRS|FRAUNHOFER|NATIONAL LAB|HOSPITAL", re.I)


def norm_name(name):
    return re.sub(r"\s+", " ", name.upper()).strip(" .,;")


def label(raw):
    """firm, type, hq country and how it was settled: by hand first, then the rules, else unlabelled."""
    if raw in labels.index and labels.firm[raw]:
        return labels.firm[raw], labels.type[raw], labels.hq_country[raw], "hand"
    for pattern, firm, typ, hq in rules:
        if pattern.search(raw):
            return (firm or raw), typ, hq, "rule"
    return raw, ("ACADEMIC" if ACADEMIC.search(raw) else "OTHER"), "", "none"


long = [(r.family_key, r.priority_year, norm_name(a), r.in_all, r.in_xcnonly, r.in_xcnprio)
        for r in fam.itertuples() for a in split(r.applicants)]
fa = pd.DataFrame(long, columns=["family_key", "priority_year", "raw_name", "in_all", "in_xcnonly", "in_xcnprio"])
fa = fa.drop_duplicates(["family_key", "raw_name"])
settled = {n: label(n) for n in fa.raw_name.unique()}
fa[["firm", "type", "hq_country", "settled_by"]] = pd.DataFrame([settled[n] for n in fa.raw_name], index=fa.index)
#    one firm counts once per family even if two of its subsidiaries are co-applicants; weight = 1 / firms
fa = fa.drop_duplicates(["family_key", "firm"])
fa["weight"] = 1 / fa.groupby("family_key").firm.transform("size")
fa.to_csv(CLEAN / "family_applicants.csv", index=False)

#    the names to label by hand: the most frequent raw names in 2015-2023 that no hand label covers yet
win = fa[fa.priority_year.between(min(YEARS), max(YEARS))]
top = (win.groupby("raw_name").agg(families=("family_key", "nunique"),
                                   families_2015_2019=("priority_year", lambda s: int((s <= 2019).sum())),
                                   families_2020_2023=("priority_year", lambda s: int((s >= 2020).sum())))
       .sort_values("families", ascending=False))
first = fa.groupby("raw_name").priority_year.min().rename("first_field_year")
top = top.join(first).head(150)
top["suggested_firm"] = [settled[n][0] if settled[n][3] != "none" else "" for n in top.index]
top["suggested_type"] = [settled[n][1] for n in top.index]
top["suggested_hq"] = [settled[n][2] for n in top.index]
top["settled_by"] = [settled[n][3] for n in top.index]
todo = top[top.settled_by != "hand"]
todo.to_csv(CLEAN / "applicants_to_label.csv", encoding="utf-8-sig")
share_by = win.groupby("settled_by").weight.sum() / win.weight.sum()
print(f"applicants: {fa.raw_name.nunique()} names, {fa.firm.nunique()} firms after harmonisation; families settled "
      + ", ".join(f"by {k} {100 * v:.0f}%" for k, v in share_by.items())
      + f"; {len(todo)} of the top 150 names still to confirm by hand (applicants_to_label.csv)")
