# Stage 3, indicators: from 02_clean to 03_indicators (I1-I8, T1, T2 of the report).
# Run from the replication folder: python code/03_indicators.py   (or python run.py)
# Every number in the report comes from a file written here; nothing is typed by hand (decisions.md, D5-D13).
import pandas as pd

from config import CLEAN, IND, ORIGIN_GROUPS, PERIODS, RAW, TOP_N_REMOVED, VIEWS, YEARS

P1, P2 = PERIODS                                   # "2015-2019", "2020-2023"
N1, N2 = len(PERIODS[P1]), len(PERIODS[P2])        # 5 and 4 years: growth uses yearly averages (D5)


def period_of(year):
    return next((p for p, rng in PERIODS.items() if year in rng), None)


counts = pd.read_csv(CLEAN / "lens_counts_tidy.csv")
yearly = counts[counts.role == "core-yearly"]
if yearly.empty:
    raise SystemExit("no Lens counts typed in 01_raw/lens_counts.csv yet: no indicators")


def ui(series, view, a, b):
    """Families from the Lens counts: one period row if it exists, else the sum of the yearly rows."""
    row = counts[(counts.series == series) & (counts.view == view) & (counts.year_from == a) & (counts.year_to == b)]
    if len(row):
        return float(row.families.iloc[0])
    y = yearly[(yearly.series == series) & (yearly.view == view) & yearly.year_from.between(a, b)]
    return float(y.families.sum()) if len(y) == b - a + 1 else float("nan")


def growth(series, view):
    """Yearly average 2020-2023 over yearly average 2015-2019."""
    return (ui(series, view, 2020, 2023) / N2) / (ui(series, view, 2015, 2019) / N1)


# I1. relative growth: the field against the two benchmarks, three views (D3-D5) ------------------------------------
i1 = []
for v in VIEWS:
    g_field, g_bench = growth("field", v), growth("bench", v)
    g_f24f = growth("f24f", v) if v != "xcnprio" else float("nan")
    i1.append({"view": v, "field_avg_2015_2019": ui("field", v, 2015, 2019) / N1,
               "field_avg_2020_2023": ui("field", v, 2020, 2023) / N2, "field_growth": g_field,
               "bench_growth": g_bench, "f24f_growth": g_f24f,
               "relative_to_bench": g_field / g_bench, "relative_to_f24f": g_field / g_f24f})
i1 = pd.DataFrame(i1).round(3)
i1.to_csv(IND / "I1_relative_growth.csv", index=False)
print(f"I1 relative growth vs other electronics cooling: "
      + ", ".join(f"{r.view} x{r.relative_to_bench:.2f}" for r in i1.itertuples()))

# I2. yearly index 2015 = 100 and the field's share of electronics cooling; the break year is read, not assumed -----
i2 = pd.DataFrame({"year": YEARS})
for v in VIEWS:
    for s in ["field", "bench"]:
        col = yearly[(yearly.series == s) & (yearly.view == v)].set_index("year_from").families
        i2[f"{s}_{v}"] = i2.year.map(col)
        i2[f"{s}_index_{v}"] = (100 * i2[f"{s}_{v}"] / i2[f"{s}_{v}"].iloc[0]).round(1)
    i2[f"relative_index_{v}"] = (100 * i2[f"field_index_{v}"] / i2[f"bench_index_{v}"]).round(1)
    i2[f"field_share_pct_{v}"] = (100 * i2[f"field_{v}"] / (i2[f"field_{v}"] + i2[f"bench_{v}"])).round(2)
i2.to_csv(IND / "I2_index_by_year.csv", index=False)
jumps = {v: int(i2.year[i2[f"field_share_pct_{v}"].diff().idxmax()]) for v in VIEWS
         if i2[f"field_share_pct_{v}"].notna().sum() > 1}
print(f"I2 largest one-year rise in the field's share of electronics cooling: {jumps}")

# Families from the export: I3-I7 ------------------------------------------------------------------------------------
fam_file = CLEAN / "families.csv"
if not fam_file.exists():
    raise SystemExit("no 02_clean/families.csv yet (no Lens export): I1-I2 written, I3-I8 skipped")
fam = pd.read_csv(fam_file)
fam["period"] = fam.priority_year.map(period_of)
win = fam[fam.period.notna()]

# I3. direction: the liquid share of field families, hybrids counted in both groups (D6) ------------------------------
i3 = []
for v in VIEWS:
    d = win[win[f"in_{v}"] == 1]
    for key, g in list(d.groupby("priority_year")) + list(d.groupby("period")):
        i3.append({"view": v, "year_or_period": key, "families": len(g), "liquid": int(g.liquid.sum()),
                   "air": int(g.air.sum()), "thermal": int(g.thermal.sum()),
                   "liquid_share_pct": round(100 * g.liquid.mean(), 1),
                   "liquid_of_air_and_liquid_pct": round(100 * g.liquid.sum() / max(g.liquid.sum() + g.air.sum(), 1), 1)})
i3 = pd.DataFrame(i3)
#    check against the Lens counts of the liquid subgroups (same queries, same views)
for v in VIEWS:
    for p, (a, b) in {P1: (2015, 2019), P2: (2020, 2023)}.items():
        ui_share = 100 * ui("liquid", v, a, b) / ui("field", v, a, b)
        i3.loc[(i3.view == v) & (i3.year_or_period == p), "liquid_share_pct_lens_ui"] = round(ui_share, 1)
i3.to_csv(IND / "I3_liquid_share.csv", index=False)
per = i3[i3.year_or_period.isin(PERIODS)]
print("I3 liquid share 2015-19 -> 2020-23: " + ", ".join(
    f"{v} {per[(per.view == v) & (per.year_or_period == P1)].liquid_share_pct.iloc[0]:.0f}% -> "
    f"{per[(per.view == v) & (per.year_or_period == P2)].liquid_share_pct.iloc[0]:.0f}%" for v in VIEWS))


# I4. origin: the office of first filing, fractional when a family has several (D8) -----------------------------------
def origin(offices):
    groups = [g for p in str(offices).split(";") for g, codes in ORIGIN_GROUPS.items() if p in codes] or ["OTHER"]
    return {g: groups.count(g) / len(groups) for g in set(groups)}


rows = [{"family_key": r.family_key, "priority_year": r.priority_year, "period": r.period, "origin": o, "weight": w,
         **{f"in_{v}": getattr(r, f"in_{v}") for v in VIEWS}}
        for r in win.itertuples() for o, w in origin(r.priority_offices).items()]
orig = pd.DataFrame(rows)
i4 = []
for v in VIEWS:
    d = orig[orig[f"in_{v}"] == 1]
    t = d.pivot_table(index="origin", columns="period", values="weight", aggfunc="sum").fillna(0)
    for p in t.columns:
        for o in t.index:
            i4.append({"view": v, "period": p, "origin": o, "families": round(t.loc[o, p], 1),
                       "share_pct": round(100 * t.loc[o, p] / t[p].sum(), 1)})
i4 = pd.DataFrame(i4)
i4.to_csv(IND / "I4_origin_shares.csv", index=False)
a = i4[(i4.view == "all") & (i4.period == P2)].set_index("origin").share_pct
print("I4 origin shares 2020-23, all families: " + ", ".join(f"{o} {s:.1f}%" for o, s in a.sort_values(ascending=False).items()))

# Applicants: harmonised firms, fractional weights (D9-D12) ----------------------------------------------------------------
fa = pd.read_csv(CLEAN / "family_applicants.csv")
first_year = fa.groupby("firm").priority_year.min()                      # look-back from 2010 (D11)
fa["newcomer"] = fa.firm.map(first_year >= 2020).astype(int)
fa["period"] = fa.priority_year.map(period_of)
faw = fa[fa.period.notna()]
top_firms = (faw[(faw.period == P2) & (faw.in_all == 1)].groupby("firm").weight.sum()
             .sort_values(ascending=False))
top_removed = list(top_firms.head(TOP_N_REMOVED).index)
labelled = set(fa.loc[fa.settled_by.isin(["hand", "rule"]), "firm"])

# I5. concentration: top-10 share and HHI on fractional families; leave the top 5 out --------------------------------------
i5 = []
for v in VIEWS:
    for p in PERIODS:
        w = faw[(faw.period == p) & (faw[f"in_{v}"] == 1)].groupby("firm").weight.sum().sort_values(ascending=False)
        s = w / w.sum()
        i5.append({"view": v, "period": p, "families": round(w.sum()), "firms": len(w),
                   "top10_share_pct": round(100 * s.head(10).sum(), 1), "hhi": round(10000 * (s ** 2).sum(), 1),
                   "top10": "; ".join(f"{k} ({x:.0f})" for k, x in w.head(10).items())})
i5 = pd.DataFrame(i5)
i5.to_csv(IND / "I5_concentration.csv", index=False)
print(f"I5 top-10 share, all families: {P1} {i5.top10_share_pct.iloc[0]}%, {P2} {i5.top10_share_pct.iloc[1]}%; "
      f"removed in T2: {', '.join(top_removed)}")

# I6. who: shares by type of applicant and the weight of newcomers (first field family in 2020 or later) ---------------------
i6 = []
for v in VIEWS:
    for p in PERIODS:
        d = faw[(faw.period == p) & (faw[f"in_{v}"] == 1)]
        row = {"view": v, "period": p}
        row.update({f"type_{t}_pct": round(100 * x / d.weight.sum(), 1) for t, x in d.groupby("type").weight.sum().items()})
        if p == P2:
            row["newcomer_pct_all_applicants"] = round(100 * d[d.newcomer == 1].weight.sum() / d.weight.sum(), 1)
            lab = d[d.firm.isin(labelled)]
            row["newcomer_pct_labelled_firms"] = round(100 * lab[lab.newcomer == 1].weight.sum() / max(lab.weight.sum(), 1e-9), 1)
        i6.append(row)
i6 = pd.DataFrame(i6)
i6.to_csv(IND / "I6_types_newcomers.csv", index=False)

# T1. the ten leading firms of 2020-2023 (all families) ---------------------------------------------------------------------
fk = fam.set_index("family_key")
t1 = []
for firm in top_firms.head(10).index:
    d = faw[(faw.firm == firm) & (faw.in_all == 1)]
    keys2 = d[d.period == P2].family_key
    t1.append({"firm": firm, "type": d.type.iloc[0], "hq_country": d.hq_country.iloc[0],
               f"families_{P1}": int((d.period == P1).sum()), f"families_{P2}": int((d.period == P2).sum()),
               f"share_{P2}_pct": round(100 * top_firms[firm] / top_firms.sum(), 1),
               "first_field_year": int(first_year[firm]), "newcomer": "yes" if first_year[firm] >= 2020 else "no",
               f"liquid_share_{P2}_pct": round(100 * fk.loc[keys2, "liquid"].mean(), 1),
               f"international_{P2}_pct": round(100 * fk.loc[keys2, "international"].mean(), 1)})
t1 = pd.DataFrame(t1)
t1.insert(0, "rank", range(1, len(t1) + 1))
sb_file = RAW / "scoreboard_extract.csv"           # optional R&D context (D15): firm, year, rd_eur_m, ...
if sb_file.exists():
    sb = pd.read_csv(sb_file).sort_values("year").groupby("firm").last()
    t1["rd_eur_bn_latest"] = t1.firm.map((sb.rd_eur_m / 1000).round(1))
t1.to_csv(IND / "T1_top_applicants.csv", index=False)
print(f"T1 leaders 2020-23: {', '.join(t1.firm)}")

# I7. quality: share of families filed in two or more offices, mean family size ---------------------------------------------
i7 = []
for v in VIEWS:
    for p in PERIODS:
        d = win[(win.period == p) & (win[f"in_{v}"] == 1)]
        i7.append({"view": v, "period": p, "families": len(d), "international_pct": round(100 * d.international.mean(), 1),
                   "mean_family_size": round(d.family_size.mean(), 2),
                   "cited_at_least_once_pct": round(100 * (d.cited_by > 0).mean(), 1)})
pd.DataFrame(i7).to_csv(IND / "I7_quality.csv", index=False)

# T2. robustness: does the pattern hold in every view, without the leaders, against the second benchmark? -------------------
def export_counts(view, drop_firms=()):
    d = win[win[f"in_{view}"] == 1]
    if drop_firms:
        d = d[~d.family_key.isin(fa[fa.firm.isin(drop_firms)].family_key)]
    n1, n2 = (d.period == P1).sum(), (d.period == P2).sum()
    l1, l2 = d[d.period == P1].liquid.mean(), d[d.period == P2].liquid.mean()
    return (n2 / N2) / (n1 / N1), 100 * l1, 100 * l2


#    growth of the field: from the Lens counts (as in I1 and F1); without the leaders, from the export (D7, D12)
t2 = []
for v in VIEWS:
    for label, drop in [("", ()), (f" without the top {TOP_N_REMOVED} firms", top_removed)]:
        g, l1, l2 = export_counts(v, drop)
        g = g if drop else growth("field", v)
        t2.append({"specification": VIEWS[v] + label, "benchmark": "other electronics cooling",
                   "relative_growth": g / growth("bench", v), "liquid_share_2015_2019_pct": l1,
                   "liquid_share_2020_2023_pct": l2})
for v in ["all", "xcnonly"]:
    _, l1, l2 = export_counts(v)
    t2.append({"specification": VIEWS[v], "benchmark": "air conditioning (F24F)",
               "relative_growth": growth("field", v) / growth("f24f", v),
               "liquid_share_2015_2019_pct": l1, "liquid_share_2020_2023_pct": l2})
t2.append({"specification": "Keyword definition (title and abstract)", "benchmark": "CPC field, all families",
           "relative_growth": growth("keyword_bridge", "all") / growth("field", "all")})
t2 = pd.DataFrame(t2)
t2["change_pp"] = t2.liquid_share_2020_2023_pct - t2.liquid_share_2015_2019_pct
t2["pattern_holds"] = ((t2.relative_growth > 1) & (t2.change_pp > 0)).map({True: "yes", False: "no"})
t2.loc[t2.change_pp.isna(), "pattern_holds"] = "definition check: about 1 means the same trend"
t2 = t2.round({"relative_growth": 2, "liquid_share_2015_2019_pct": 1, "liquid_share_2020_2023_pct": 1, "change_pp": 1})
t2.to_csv(IND / "T2_robustness.csv", index=False)
print(f"T2 robustness: pattern holds in {(t2.pattern_holds == 'yes').sum()} of {t2.change_pp.notna().sum()} specifications")

# I8. publications: works per year, normalised by engineering works; liquid, company and country shares (D13) -----------------
pub_file = CLEAN / "openalex_works.csv"
if pub_file.exists():
    pubs = pd.read_csv(pub_file)
    eng = pd.read_csv(CLEAN / "openalex_engineering_by_year.csv").set_index("year").engineering_works
    i8 = pubs.groupby("year").agg(works=("id", "size"), liquid=("liquid_kw", "sum"), air=("air_kw", "sum"),
                                  company=("has_company", "sum"), cn=("author_cn", "sum"), us=("author_us", "sum"),
                                  eu=("author_eu", "sum"))
    i8["per_100k_engineering"] = (1e5 * i8.works / eng.reindex(i8.index)).round(1)
    i8["index_2015"] = (100 * i8.per_100k_engineering / i8.per_100k_engineering.iloc[0]).round(1)
    i8["liquid_of_air_and_liquid_pct"] = (100 * i8.liquid / (i8.liquid + i8.air).clip(lower=1)).round(1)
    for c in ["company", "cn", "us", "eu"]:
        i8[f"{c}_pct"] = (100 * i8[c] / i8.works).round(1)
    i8.reset_index().to_csv(IND / "I8_publications.csv", index=False)
    print(f"I8 publications: {int(i8.works.sum())} works; per 100k engineering works {i8.per_100k_engineering.iloc[0]} "
          f"({i8.index[0]}) -> {i8.per_100k_engineering.iloc[-1]} ({i8.index[-1]})")
else:
    print("no 02_clean/openalex_works.csv yet: I8 skipped")
