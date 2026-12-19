#!/usr/bin/env python3
"""Pakuje pakiet powtarzalnosci pracy A do nowej wersji depozytu Zenodo.

Odpowiednik make_zenodo_archive.ps1 (Windows), przeniesiony na Pythona, zeby dzialal
na macOS/Linux bez PowerShella. Pakuje tylko pliki sledzone przez git (bez smieci
z drzewa roboczego), wiec wynik zalezy wylacznie od commita.

Co pakuje (zgodnie z sekcja Data availability w main.tex):
  - generator populacji syntetycznej (code/graph, code/data: 150 person + realgraphs),
  - caly kod eksperymentow i analizy (code/experiments, code/analysis, code/cascadebench,
    code/tests, code/rhythm_est.py), w tym fuzje detektorow (R15: exp_r15.py,
    exp_r15_real.py, r15_analysis*.py, preregistracja code/experiments/R15_PREREG.md),
  - wyniki, z ktorych powstaja tabele i figury (code/results/: CSV, ci/, scores/ z rangami
    OOF fuzji, archiwa r15_*.tgz), wygenerowane tabele code/gen_tables/,
  - skrypty pomocnicze (scripts/),
  - README-ZENODO.md, CHANGES-ZENODO.md i MANIFEST.sha256.
Czego NIE pakuje: zrodel prac (A-Journal itd.), .git, __pycache__, logow, logs_r9/.

Uzycie (z dowolnego katalogu):  python3 A-Journal/make_zenodo_archive.py [katalog_wyjsciowy]
Wynik: A-Journal/zenodo_package/ i A-Journal/A_reproducibility_package_v<N>_<data>.zip
(oba w .gitignore). Wysylka na zenodo.org nalezy do autora.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import pathlib
import shutil
import subprocess
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
VERSION = "3"
OUT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
STAGE = OUT / "zenodo_package"
ZIP = OUT / f"A_reproducibility_package_v{VERSION}_{dt.date.today():%Y-%m-%d}.zip"
INCLUDE = ("code", "scripts")
SKIP_PARTS = {"__pycache__", "logs_r9"}
SKIP_SUFFIX = {".log", ".pyc"}

README = """# Reproducibility package for: Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation

Version {version} ({date}), built from git commit `{commit}`.

## Contents
- `code/graph`, `code/data` - synthetic population generator and the generated
  population of 150 personas; real-graph inputs (`code/data/realgraphs`).
- `code/experiments` - all experiments. Detector fusion (Sec. 5.6 and Supplementary S9):
  `exp_r15.py` (synthetic regimes), `exp_r15_real.py` (SNAP topologies and Enron);
  the pre-registration `R15_PREREG.md` was committed before the first fusion run.
- `code/analysis` - analysis and table/figure generation: `gen_tables.py`,
  `plot_cascade.py`, fusion verdicts `r15_analysis.py` (synthetic) and
  `r15_analysis_real.py` (real graphs), incident budget `a_incident.py`.
- `code/results` - every computed result from which a table or figure is produced:
  `*.csv` (per-seed and summary), bootstrap CIs in `ci/`, out-of-fold detector scores of
  the fusion runs in `scores/*.parquet`, and the fusion run outputs packed in `r15_*.tgz`.
- `code/gen_tables` - the LaTeX tables as generated from `code/results`.
- `code/tests` - unit and leak tests (causality, evaluation split, weekly protocol).
- `scripts` - helper scripts used in the authors' verification of the manuscripts
  (the manuscript sources themselves are not part of this package).

## Requirements
Python 3.10+; exact versions used in the paper are pinned in `code/requirements.txt`
(numpy, pandas, scikit-learn, lightgbm, torch, scipy, matplotlib, pyarrow).

## Reproduce
    pip install -r code/requirements.txt
    python code/analysis/r15_analysis.py         # fusion verdicts, synthetic regimes
    python code/analysis/r15_analysis_real.py    # fusion verdicts, real graphs
    python code/analysis/gen_tables.py           # all tables -> code/gen_tables/
    python code/analysis/plot_cascade.py         # figures
    python -m pytest code/tests                  # leak and unit tests

Every number in the paper traces to a file in `code/results/`.
Integrity: `MANIFEST.sha256` (SHA-256 of every file in the package).
See `CHANGES-ZENODO.md` for what this version contains beyond versions 1 and 2.

Licence: as stated on the Zenodo record.
"""

CHANGES = """# Changes in version {version}

Version 1 (10.5281/zenodo.24708875) and version 2 (10.5281/zenodo.24785740) predate the
changes below. This version is built from the same commit as the ESWA manuscript.

- Added the detector fusion of Sec. 5.6 and Supplementary Sec. S9: pre-registered
  supervised fusion (logistic regression on out-of-fold percentile ranks) and the
  parameter-free rank fusion (mean of the three ranks), with the incident-level budget.
  Code: `code/experiments/exp_r15.py`, `exp_r15_real.py`, `R15_PREREG.md`;
  analysis: `code/analysis/r15_analysis.py`, `r15_analysis_real.py`, `a_incident.py`;
  results: `code/results/r15_*`, `code/results/scores/`, `code/results/a_incident.csv`;
  table: `code/gen_tables/tab_fusion.tex`, `tab_incident.tex`.
- `code/results/r15_verdicts.csv` recomputed from the out-of-fold score dumps in
  `code/results/scores/`: the incident-level hypothesis H5 holds in 9 of 11 synthetic
  regimes (an earlier internal count of 10 of 11 did not reproduce from these dumps,
  most likely because the stealth dumps were regenerated later; see
  `code/results/R17_CHANGES.md`).
- All other results and tables regenerated from the same commit as the manuscript;
  pinned package versions in `code/requirements.txt`.
"""


def tracked_files() -> list[pathlib.Path]:
    out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "--", *INCLUDE],
                         capture_output=True, check=True).stdout.decode().split("\0")
    files = []
    for rel in filter(None, out):
        p = pathlib.PurePosixPath(rel)
        if SKIP_PARTS & set(p.parts) or p.suffix in SKIP_SUFFIX:
            continue
        files.append(pathlib.Path(rel))
    return files


def main() -> None:
    dirty = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", *INCLUDE],
                           capture_output=True, text=True, check=True).stdout.strip()
    if dirty:
        sys.exit("BLAD: niezacommitowane zmiany w code/ lub scripts/; najpierw commit.\n" + dirty)
    commit = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"],
                            capture_output=True, text=True, check=True).stdout.strip()

    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for rel in tracked_files():
        dst = STAGE / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, dst)

    fmt = dict(version=VERSION, date=f"{dt.date.today():%Y-%m-%d}", commit=commit)
    (STAGE / "README-ZENODO.md").write_text(README.format(**fmt), encoding="utf-8")
    (STAGE / "CHANGES-ZENODO.md").write_text(CHANGES.format(**fmt), encoding="utf-8")

    files = sorted(p for p in STAGE.rglob("*") if p.is_file())
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(STAGE).as_posix()}"
             for p in files]
    (STAGE / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(p for p in STAGE.rglob("*") if p.is_file()):
            z.write(p, p.relative_to(STAGE).as_posix())
    n = len(files) + 1
    print(f"OK: {ZIP} ({ZIP.stat().st_size / 2**20:.1f} MB, {n} plikow, commit {commit})")
    print("Nastepny krok (autor): New version rekordu na zenodo.org -> upload zip -> Publish -> nowy DOI.")


if __name__ == "__main__":
    main()
