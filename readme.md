# Data-centre cooling since 2020: redirection towards liquid cooling, or a measurement artefact?

Replication folder of the group report for Economics of Innovation and New Technologies (057046), Politecnico di Milano, a.y. 2026/27. This is the folder that Appendix A of the report links to.

**Question.** Since 2020, has inventive activity in data-centre cooling grown faster than in other electronics cooling, with a shift towards liquid cooling? Does the pattern hold once Chinese domestic-only filings, the inventions' country of origin and the most prolific applicants are accounted for, and is it mirrored in scientific publications?

**Unit and window.** One technology field: data-centre cooling, CPC H05K7/20709 and its 14 subgroups (5 air, 8 liquid, 1 thermal management), counted as simple patent families by earliest priority year, 2015-2023. Benchmarks: the rest of H05K7/20 (other electronics cooling) and F24F (air conditioning). Every patent indicator is computed in three views: all families; excluding China-only families; excluding Chinese-priority families. Publications: OpenAlex, 2015-2025.

**Sources.** Lens.org (patents: counts from the results page and one export of the field), OpenAlex (publications, API), optionally the EU Industrial R\&D Investment Scoreboard (R\&D of the leading firms, context only). Every download is in `sources.md`; every choice that changes a number is in `decisions.md`.

```
01_raw/          as downloaded, never edited: lens_counts.csv (counts typed from the Lens page, with the
                 exact query of each row), lens_field_*.csv (export), openalex_* (API download)
02_clean/        one tidy table per source, written by code/01 and code/02; two files written by hand:
                 applicant_rules.csv and applicant_manual_labels.csv (firm names, types, D9-D10), and
                 openalex_manual_check.csv (the hand check of 100 papers, D13)
03_indicators/   I1-I8, T1, T2: every number of the report
04_figures/      F1-F4 and T1-T2, named as in the report; captions.md lists the facts each caption needs
code/            config.py (all settings) and one script per stage: 01_patents, 02_publications,
                 03_indicators, 04_figures; tests/make_synthetic_data.py builds a rehearsal copy with fake data
sources.md       one row per download or count: query, window, date, records, who ran it, who re-ran it
decisions.md     one row per choice that changed a number: date, decision, reason
run.py           runs the four stages in order, printing the record count at every step
run_log.txt      written by every run of run.py: date, versions, fingerprints of inputs and outputs, counts
```

**How to run.** Python 3.12 with the exact versions pinned in `requirements.txt` (pandas 3.0.5, numpy 2.5.3, matplotlib 3.11.2), installed in a virtual environment kept outside the Drive folder (`pip install -r requirements.txt`). From this folder: `python run.py`. Every run writes `run_log.txt`. The OpenAlex download needs a free API key in the environment variable `OPENALEX_API_KEY` (see the top of `code/02_publications.py`). To rehearse before the data exist: `python code/tests/make_synthetic_data.py ../dc_rehearsal`, then run `python run.py` inside `../dc_rehearsal` (fake numbers, never to be cited).

**How to check that the numbers reproduce.** Copy `01_raw/`, the three files typed by people in `02_clean/` (`applicant_rules.csv`, `applicant_manual_labels.csv`, `openalex_manual_check.csv`), `code/`, `run.py` and `requirements.txt` into an empty folder; run `python run.py` there; compare the output fingerprints at the end of the new `run_log.txt` with those in this folder's `run_log.txt`. Identical fingerprints \= identical numbers.

**Who did what.** \[fill in at the end: name, student ID, role\]

| Role | Member | Did |
| :---- | :---- | :---- |
| M1 Part 1 owner: measure (S2, Appendix A, reference list) |  | Lens counts C001-C090 and the field export; 150 firm-name labels (applicant\_manual\_labels.csv); readme.md, sources.md, decisions.md; blind coding of 20 papers; clean re-run on Fri 4 Dec; 10% trace of S3; folder sharing |
| M2 Part 2 owner: show (S3; F1, F2, F3, T1 and captions) |  | code/, run.py, requirements.txt, applicant\_rules.csv, 03\_indicators, 04\_figures, run\_log.txt; the key-numbers note; re-runs of the 22 marked counts; blind check of 20 firm labels; 10% trace of S1, S4, S5 |
| M3 Part 3 owner: explain and final report (S1, S4, S5; T2, F4; final PDF) |  | OpenAlex download; openalex\_manual\_check.csv (100 papers); fact sheet; REPORT MASTER; assembly, defence pack and upload; 10% trace of S2 and Appendix A |

**Rules for whoever works on this folder.**

- Read this file, `sources.md` and `decisions.md` before anything else.  
- `01_raw` is never edited, with one exception: `lens_counts.csv` is filled in while the counts are run, until the evidence freeze (Fri 4 Dec 2026), and then frozen; a later correction needs a row in `decisions.md` first. Never open a raw CSV in Excel and save it (dates and long numbers change).  
- Each script reads one stage and writes the next, and prints its record counts.  
- A choice that changes a number gets a row in `decisions.md`, with the reason, before the change.  
- One owner per file: code/, run.py, requirements.txt and applicant\_rules.csv belong to M2; readme.md, sources.md, decisions.md and applicant\_manual\_labels.csv to M1; openalex\_manual\_check.csv to M3; others propose a change (file, line, why).  
- Propose, do not decide: a change of question, field, window, view or benchmark is for the group.  
- No number or reference enters the report without a file in this folder or a source behind it.  
- Pilot numbers retrieved with Claude on 6-11 Nov 2026 are planning material only: they are never cited.

**Code reviewed by.** Each reviewer reads every script in `code/` and `run.py` and can explain each step (the brief allows an oral check of any number). Name and date:

- M2: \[name, date\]  
- M1 (clean re-run, Fri 4 Dec): \[name, date\]

**AI use (source for Appendix A.5).** One line per use: date, tool, what it did, who checked it.

- 6-11 Nov 2026 · Claude (Anthropic) · pilot counts on Lens, Google Patents and OpenAlex for planning only; never cited · \[who checked\]  
- 18-19 Nov 2026 · Claude (Anthropic) · wrote `code/`, `run.py`, the synthetic test, the templates in this folder and the team roadmap · reviewed by \[names\]  
- \[add every later use: date, tool, what it did, who checked it\]  
- &nbsp;  
- &nbsp;