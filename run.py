# The whole pipeline, from 01_raw to 04_figures: python run.py   (from this folder)
# Each stage prints its record counts; a count that changes without a reason is a lost or doubled record.
# Every run also writes run_log.txt: date, versions, a fingerprint (SHA-256) of every input file and of
# every output in 03_indicators, and everything the stages print. Two runs on the same inputs must give
# the same output fingerprints: that is how we prove the numbers reproduce (brief section 5).
# Stages can also be run one at a time: python code/01_patents.py, and so on (no log is written then).
import hashlib
import platform
import runpy
import sys
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CODE = ROOT / "code"
LOG = ROOT / "run_log.txt"
STAGES = ["01_patents.py", "02_publications.py", "03_indicators.py", "04_figures.py"]
HAND_FILES = ["applicant_rules.csv", "applicant_manual_labels.csv", "openalex_manual_check.csv"]  # typed by people
TEXT = {".csv", ".md", ".txt", ".json"}


class Tee:
    """Sends everything that is printed both to the screen and to run_log.txt."""
    def __init__(self, *streams):
        self.streams = streams

    def write(self, text):
        for s in self.streams:
            s.write(text)

    def flush(self):
        for s in self.streams:
            s.flush()


def fingerprint(path):
    """First 16 characters of the SHA-256 of a file. Text files are read with Windows line endings turned
    into Unix ones, so the same numbers give the same fingerprint on Windows, macOS and Linux."""
    data = path.read_bytes()
    if path.suffix.lower() in TEXT:
        data = data.replace(b"\r\n", b"\n")
        lines = data.count(b"\n")
        return hashlib.sha256(data).hexdigest()[:16], f"{lines} lines"
    return hashlib.sha256(data).hexdigest()[:16], f"{len(data):,} bytes"


def list_files(title, paths):
    print(f"\n--- {title}")
    if not paths:
        print("  (none yet)")
    for p in paths:
        digest, size = fingerprint(p)
        print(f"  {p.relative_to(ROOT).as_posix():58s} {digest}  {size}")


def versions():
    out = []
    for name in ("pandas", "numpy", "matplotlib"):
        try:
            out.append(f"{name} {__import__(name).__version__}")
        except ImportError:
            out.append(f"{name} MISSING")
    return ", ".join(out)


def main():
    with open(LOG, "w", encoding="utf-8") as log:
        sys.stdout = Tee(sys.__stdout__, log)
        try:
            print(f"run.py started {datetime.now().isoformat(timespec='seconds')} "
                  f"on {platform.system()} {platform.release()}")
            print(f"Python {platform.python_version()}; {versions()} (requirements.txt pins the tested versions)")
            raw = sorted(p for p in (ROOT / "01_raw").glob("*") if p.is_file())
            hand = [ROOT / "02_clean" / n for n in HAND_FILES if (ROOT / "02_clean" / n).is_file()]
            list_files("inputs: 01_raw (as downloaded; lens_counts.csv frozen after 2 Dec)", raw)
            list_files("inputs: files typed by people in 02_clean", hand)
            sys.path.insert(0, str(CODE))
            for stage in STAGES:
                print(f"\n=== {stage}")
                try:
                    runpy.run_path(str(CODE / stage), run_name="__main__")
                except SystemExit as stop:      # a stage stops early when its input is not there yet
                    if stop.code not in (None, 0):
                        print(f"[stopped early] {stop.code}")
            outputs = sorted(p for p in (ROOT / "03_indicators").glob("*") if p.is_file())
            list_files("outputs: 03_indicators (compare these fingerprints between two runs)", outputs)
            print(f"\nrun.py finished {datetime.now().isoformat(timespec='seconds')}; log saved to run_log.txt")
        except Exception:
            traceback.print_exc(file=sys.stdout)   # the error goes into the log too
            raise
        finally:
            sys.stdout = sys.__stdout__


if __name__ == "__main__":
    main()
