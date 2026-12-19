#!/usr/bin/env python3
"""Pakuje pakiet powtarzalnosci pracy B do nowej wersji depozytu Zenodo (wersja 2).

Wersja 1 (10.5281/zenodo.24949665, 7.12.2026) to katalog B-Journal/zenodo_package/ (sledzony
w gicie, nie nadpisujemy go). Tekst B po rundzie 19.12.2026 korzysta z nowych kolumn
(exp_multiplex.csv, exp_baselines.csv: metryka falszywych alarmow nowych nadawcow, pAUC),
ktorych v1 nie ma, wiec przed zgloszeniem do JISA potrzebna jest v2.

Pakuje tylko pliki sledzone przez git z code/ i scripts/ (jak archiwum A).
Uzycie:  python3 B-Journal/make_zenodo_archive.py [katalog_wyjsciowy]
Wynik: B-Journal/zenodo_package_v2/ i B-Journal/B_reproducibility_package_v2_<data>.zip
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
VERSION = "2"
OUT = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
STAGE = OUT / "zenodo_package_v2"
ZIP = OUT / f"B_reproducibility_package_v{VERSION}_{dt.date.today():%Y-%m-%d}.zip"
INCLUDE = ("code", "scripts")
SKIP_PARTS = {"__pycache__", "logs_r9"}
SKIP_SUFFIX = {".log", ".pyc"}

README = """# Reproducibility package for: Spear Phishing as a Violation of the Domain Knowledge Graph: Cross-Layer Inconsistency, Organizational Susceptibility, and the Rhythm-Leak Pitfall

Version {version} ({date}), built from git commit `{commit}`.

## Contents
- `code/graph`, `code/data` - synthetic population generator, the 150 synthetic personas
  (`code/data/twins/`, generated with GLM 5.2 at temperature 0), the organizational graph and
  the real Enron-derived graphs; text-corpus generator `code/data/twin_generator.py`.
- `code/experiments` - multiplex, fabrication, susceptibility, baselines, late-fusion and
  Enron experiments.
- `code/analysis` - table and figure generation (`gen_tables.py`, `plot_figures.py`,
  `plot_org_case.py`).
- `code/results` - every computed result from which a table or figure is produced
  (`*.csv`, bootstrap CIs in `ci/`), including the two text corpora of the content experiment
  (`benign_corpus.csv`, `generated_corpus.csv`).
- `code/gen_tables` - the LaTeX tables as generated from `code/results`.
- `code/tests` - anti-leak and unit tests.
- `scripts` - helper scripts used in the authors' verification of the manuscripts
  (the manuscript sources themselves are not part of this package).

## Requirements
Python 3.10+; exact versions used in the paper are pinned in `code/requirements.txt`.

## Reproduce
    pip install -r code/requirements.txt
    python code/analysis/gen_tables.py           # all tables -> code/gen_tables/
    python code/analysis/plot_figures.py         # figures
    python code/analysis/plot_org_case.py
    python -m pytest code/tests                  # anti-leak and unit tests

Every number in the paper traces to a file in `code/results/`.
Integrity: `MANIFEST.sha256` (SHA-256 of every file in the package).
See `CHANGES-ZENODO.md` for what changed against version 1.

Licence: as stated on the Zenodo record.
"""

CHANGES = """# Changes in version {version}

Version 1 (10.5281/zenodo.24949665) predates the changes below. This version is built from the
same commit as the manuscript submitted to the Journal of Information Security and Applications.

- `code/results/exp_multiplex.csv`: new columns with the false alarms on legitimate new senders
  (`fpx_newsender_*`, `fpshare_newsender_*` and their standard deviations).
- `code/results/exp_baselines.csv`: values recomputed after the partial-AUC correction.
- The tables `tab_inv1`, `tab_ablation` and `tab_fabrication` in `code/gen_tables/` are
  regenerated from these results.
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
