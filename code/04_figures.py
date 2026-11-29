# Stage 4, figures and tables: from 03_indicators to 04_figures, named as in the report (F1-F4, T1-T2).
# Run from the replication folder: python code/04_figures.py   (or python run.py)
# Black and white on purpose (brief section 4): line styles, markers and hatches carry the meaning, not colour.
# Captions are written in the report, not in the image; captions.md lists the facts each caption needs.
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import CLEAN, DPI, FIG, FIG_WIDTH_IN, IND, PERIODS, VIEWS

plt.rcParams.update({"font.size": 8.5, "font.family": "DejaVu Sans", "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "savefig.bbox": "tight"})
LINES = {"all": dict(ls="-", marker="o"), "xcnonly": dict(ls="--", marker="s"), "xcnprio": dict(ls=":", marker="^")}
written = []


def save(fig, name):
    fig.savefig(FIG / name, dpi=DPI)
    plt.close(fig)
    written.append(name)


# F1. the field against other electronics cooling, index 2015 = 100, one panel per view ----------------------------------
for needed in ["I2_index_by_year.csv", "I3_liquid_share.csv", "I4_origin_shares.csv"]:
    if not (IND / needed).exists():
        raise SystemExit(f"no 03_indicators/{needed} yet: run code/03_indicators.py first (figures skipped)")
i2 = pd.read_csv(IND / "I2_index_by_year.csv")
fig, axes = plt.subplots(1, 3, figsize=(FIG_WIDTH_IN, 2.5), sharey=True)
TITLES = {"all": "(a) All families", "xcnonly": "(b) Excluding\nChina-only families",
          "xcnprio": "(c) Excluding\nChinese-priority families"}
for ax, v in zip(axes, VIEWS):
    ax.plot(i2.year, i2[f"field_index_{v}"], color="black", lw=1.3, marker="o", ms=3, label="Data-centre cooling")
    ax.plot(i2.year, i2[f"bench_index_{v}"], color="black", lw=1, ls="--", marker="s", ms=3, mfc="white",
            label="Other electronics cooling")
    ax.axvline(2019.5, color="0.6", lw=0.6, ls=":")
    ax.set_title(TITLES[v], fontsize=8)
    ax.set_xticks([2015, 2017, 2019, 2021, 2023])
axes[0].set_ylabel("Patent families, index 2015 = 100")
axes[0].legend(loc="upper left", fontsize=7)
save(fig, "F1_growth_index_three_views.png")

# F2. the direction of invention: liquid share of field families by year, three views --------------------------------------
i3 = pd.read_csv(IND / "I3_liquid_share.csv")
yrs = i3[~i3.year_or_period.astype(str).isin(PERIODS)].copy()
yrs["year"] = yrs.year_or_period.astype(int)
fig, ax = plt.subplots(figsize=(FIG_WIDTH_IN * 0.7, 2.6))
for v, label in VIEWS.items():
    d = yrs[yrs.view == v]
    ax.plot(d.year, d.liquid_share_pct, color="black", lw=1.1, ms=3.5, mfc="white", label=label, **LINES[v])
ax.set_ylim(0, 100)
ax.set_ylabel("Liquid-cooling families,\n% of field families")
ax.axvline(2019.5, color="0.6", lw=0.6, ls=":")
ax.legend(loc="lower right", fontsize=7)
save(fig, "F2_liquid_share_three_views.png")

# F3. where the inventions are first filed: origin shares by period, all families and without China-only families ---------
i4 = pd.read_csv(IND / "I4_origin_shares.csv")
order = ["CN", "US", "EU", "JP", "KR", "TW", "OTHER"]
hatch = {"CN": "", "US": "///", "EU": "..", "JP": "xx", "KR": "\\\\\\", "TW": "--", "OTHER": ""}
fill = {"CN": "0.25", "US": "white", "EU": "white", "JP": "white", "KR": "white", "TW": "white", "OTHER": "white"}
bars = [(v, p) for v in ["all", "xcnonly"] for p in PERIODS]
fig, ax = plt.subplots(figsize=(FIG_WIDTH_IN, 2.3))
for i, (v, p) in enumerate(bars):
    left = 0
    d = i4[(i4.view == v) & (i4.period == p)].set_index("origin").share_pct.reindex(order).fillna(0)
    for o in order:
        ax.barh(i, d[o], left=left, color=fill[o], edgecolor="black", lw=0.5, hatch=hatch[o],
                label=f"{o}-priority" if i == 0 else None)
        if d[o] >= 8:
            ax.text(left + d[o] / 2, i, f"{d[o]:.0f}", ha="center", va="center", fontsize=7,
                    color="white" if o == "CN" else "black",
                    bbox=None if o == "CN" else dict(facecolor="white", edgecolor="none", pad=0.6))
        left += d[o]
ax.set_yticks(range(len(bars)))
ax.set_yticklabels([f"{VIEWS[v].replace('Excluding', 'Excl.')}, {p}" for v, p in bars], fontsize=7.5)
ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xlabel("Share of field families by office of first filing (%)")
ax.legend(ncol=7, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.45, -0.3), handlelength=1.6)
save(fig, "F3_origin_shares.png")

# F4. patents and papers on one clock: index 2015 = 100 ---------------------------------------------------------------------
i8_file = IND / "I8_publications.csv"
if i8_file.exists():
    i8 = pd.read_csv(i8_file)
    fig, ax = plt.subplots(figsize=(FIG_WIDTH_IN * 0.7, 2.6))
    ax.plot(i2.year, i2.field_index_all, color="black", lw=1.2, marker="o", ms=3, label="Patent families, all (priority year)")
    ax.plot(i2.year, i2.field_index_xcnonly, color="black", lw=1, ls="--", marker="s", ms=3, mfc="white",
            label="Patent families, excl. China-only")
    ax.plot(i8.year, i8.index_2015, color="0.45", lw=1.2, ls="-.", marker="D", ms=3,
            label="Papers per 100k engineering papers (publication year)")
    ax.set_ylabel("Index 2015 = 100")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=6.5)
    save(fig, "F4_patents_vs_papers.png")


# T1 and T2: tables stay tables in the report (editable); here as Markdown to paste ------------------------------------------
def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join("" if pd.isna(x) else (f"{x:.2f}" if isinstance(x, float) else str(x)) for x in r) + " |"
            for r in df.itertuples(index=False)]
    return "\n".join(out) + "\n"


for name in ["T1_top_applicants", "T2_robustness"]:
    f = IND / f"{name}.csv"
    if f.exists():
        (FIG / f"{name}.md").write_text(md(pd.read_csv(f)), encoding="utf-8")
        written.append(f"{name}.md")

# the facts each caption needs (brief section 4: number, source, query date; a note on how to read it) ----------------------
dates = pd.read_csv(CLEAN / "lens_counts_tidy.csv").retrieved_on.dropna()
lens_dates = f"{dates.min()} to {dates.max()}" if len(dates) else "[retrieval dates]"
captions = f"""# Caption facts (paste into the report and edit)
F1. Source: Lens.org, simple patent families by earliest priority year, CPC H05K7/20709 and subgroups vs rest of H05K7/20; counts retrieved {lens_dates}. Note: the three panels apply the same exclusion to field and benchmark.
F2. Source: Lens.org export (field families, priority 2015-2023), liquid = CPC H05K7/20763-20827 subgroups; hybrids counted in both groups; retrieved {lens_dates}.
F3. Source: Lens.org export; office of first filing (priority), fractional when several; "X-priority" is not the nationality of the firm.
F4. Source: Lens.org (families, priority year) and OpenAlex (works, publication year; query in Appendix A); papers normalised by OpenAlex engineering works.
T1. Source: Lens.org export, applicants harmonised by hand for the leading firms (Appendix A, cleaning); fractional shares.
T2. Source: Lens.org counts and export; relative growth = field growth / benchmark growth, yearly averages 2020-2023 vs 2015-2019.
"""
(FIG / "captions.md").write_text(captions, encoding="utf-8")
print(f"figures and tables: {', '.join(written)}; caption facts in 04_figures/captions.md")
