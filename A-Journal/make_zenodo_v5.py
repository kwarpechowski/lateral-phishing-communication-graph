#!/usr/bin/env python3
"""Paczka powtarzalnosci pracy A, wersja 5 (IEEE TDSC). Wysylka na zenodo.org nalezy do autora.

Uzycie (z katalogu glownego repozytorium):  code/.venv-r18/bin/python A-Journal/make_zenodo_v5.py
Bierze wylacznie pliki z biezacego commita (git), z tymi samymi wylaczeniami co w wersji 4. README-ZENODO.md powstaje
z sekcji "Paper A" pliku README.md. Przed spakowaniem skanuje kazdy plik (takze archiwa i parquet) w poszukiwaniu
adresow e-mail z Enronu; jeden trafiony adres przerywa budowanie.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import pathlib
import re
import shutil
import subprocess
import tarfile
import zipfile

import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
VERSION = 5
STAGE = HERE / "zenodo_package"
NAME = f"A_reproducibility_package_v{VERSION}_{dt.date.today():%Y-%m-%d}"
ROOTS = ("code", "scripts", "LICENSE", "A-Journal/tnsm/make_figures.py", "A-Journal/tnsm/figures",
         "A-Journal/tdsc/make_figures.py", "A-Journal/tdsc/figures")
EXCLUDE = (
    r"^code/results/r\d+_logs/",
    r"^code/results/scores/enron_",
    r"^code/results/enron_oof_",
    r"^code/results/r15_enron\.tgz$",
    r"^code/results/R\d+_(CHANGES|PROPOSAL)\.md$",
    r"^code/data/realgraphs/",
)
ENRON = re.compile(rb"[A-Za-z0-9._%+'-]+@(?:[A-Za-z0-9-]+\.)*enron\.com", re.I)


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def blobs(path, data):
    """(etykieta, bajty) pliku oraz zawartosci archiwum lub tabeli."""
    yield path, data
    if path.endswith(".tgz"):
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
            for m in t.getmembers():
                if m.isfile():
                    yield from blobs(f"{path}:{m.name}", t.extractfile(m).read())
    elif path.endswith(".parquet"):
        d = pd.read_parquet(io.BytesIO(data))
        text = "\n".join(map(str, d.columns))
        for c in d.select_dtypes(include=["object", "string", "category"]).columns:
            text += "\n" + "\n".join(d[c].astype(str).unique())
        yield f"{path}:tekst", text.encode()


def paper_readme(commit):
    repo = (REPO / "README.md").read_text(encoding="utf-8")
    body = repo[repo.index("## Paper A: what produces what"):repo.index("## Papers B and C")]
    old = "**SNAP graphs** (in the repository under `code/data/realgraphs/`; not part of the reproducibility package).\nUnpack and rename:"
    assert body.count(old) == 1
    body = body.replace(old, "**SNAP graphs** (third-party, not included in this package). Create `code/data/realgraphs/`, download,\nunpack and rename:")
    sums = []
    for f in ("college.txt", "eu_temporal.txt", "eu.txt"):
        sums.append(f"{hashlib.sha256((REPO / 'code/data/realgraphs' / f).read_bytes()).hexdigest()}  {f}")
    mark = "**Enron** (not included)."
    body = body.replace(mark, "SHA-256 of the files used for the paper:\n\n```\n" + "\n".join(sums) + "\n```\n\n" + mark, 1)
    return f"""# Reproducibility package for: Testing Header-Only Lateral Phishing Detectors Before Deployment

Version {VERSION} ({dt.date.today():%Y-%m-%d}), built from git commit `{commit}`. Code, results and data files are those of
that commit; this file, `CHANGES-ZENODO.md` and `MANIFEST.sha256` were written for the package.

Authors: Kamil Warpechowski (ORCID 0009-0007-2538-3123), Bogdan Ksiezopolski (ORCID 0000-0003-1904-3222),
Paweł Kuraś (ORCID 0000-0002-8658-0821).

Licence: CC BY 4.0 (see `LICENSE`). Third-party data and software are not covered.

## Contents
- `code/experiments` - experiment scripts, run queues and preregistrations (`R*_PREREG.md`, in Polish).
- `code/results` - per-seed and part files, summaries, verdicts and result notes (`R*_RESULTS.md`, in Polish).
- `code/tool` - the three-gate acceptance test for a header log of your own.
- `code/analysis`, `code/cascadebench`, `code/gen_tables`, `code/tests` - analysis, the benchmark library, generated
  tables of earlier versions, unit and leak tests (`pytest` is needed and is not pinned).
- `code/data` - the synthetic organization (graph and 150 synthetic personas; all names, addresses and phone numbers
  in them are generated).
- `A-Journal/tdsc` - the script and the file of the figure of the current paper.
- `A-Journal/tnsm` - script and file of a figure that the current text no longer includes.
- `scripts` - helper scripts used in checking manuscripts (no manuscript is part of this package).

The code tree is shared with the authors' related papers, so it also holds scripts and results that paper A does not use.

Integrity: `MANIFEST.sha256` (SHA-256 of every file). Check with `shasum -a 256 -c MANIFEST.sha256`.

""" + body.rstrip() + "\n"


def changes(commit):
    return f"""# Changes in version {VERSION}

Version 4 (10.5281/zenodo.25596632) belongs to the version of the paper submitted to IEEE TNSM and was built from commit
`d8053b9`. Version {VERSION} belongs to the IEEE TDSC version and is built from commit `{commit}`.

- Added the preregistered runs R30 (Gate 3 with local features and on public graphs; attackers who mail in bulk, imitate
  the sender or keep the sender's weekly rhythm), R31 (windowed volume at Gate 3, time-matched evaluation, decoy mail
  against the rolling threshold, why the released script differs) and R32 (the public-graph alert study on five new
  draws): code, preregistrations, part files, summaries, verdicts and result notes.
- Added post hoc decompositions of earlier runs (`r29_local_decomp.py`, `r29_volume_artifacts.py`).
- The acceptance test `code/tool` now passes Gate 1 only if the whole interval of the time-only control lies near
  chance; its reports on two public logs are in `code/results/tool`.
- R32 overturned a recommendation: windowed volume kept the false-alarm budget in 7 of 10 new draws, not in all.
"""


def main():
    dirty = git("status", "--porcelain", "--untracked-files=no", "--", "code", "scripts").decode().strip()
    assert not dirty, f"niezacommitowane zmiany w code/ lub scripts/:\n{dirty}"
    commit = git("rev-parse", "--short=8", "HEAD").decode().strip()
    files = [f for f in git("ls-files", "-z", "--", *ROOTS).decode().split("\0") if f]
    files = [f for f in files if not any(re.search(p, f) for p in EXCLUDE)]

    if STAGE.exists():
        shutil.rmtree(STAGE)
    hits = []
    for f in files:
        data = (REPO / f).read_bytes()
        for label, b in blobs(f, data):
            found = ENRON.findall(b)
            if found:
                hits.append((label, len(set(found))))
        out = STAGE / f
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    (STAGE / "README-ZENODO.md").write_text(paper_readme(commit), encoding="utf-8")
    (STAGE / "CHANGES-ZENODO.md").write_text(changes(commit), encoding="utf-8")
    for f in ("README-ZENODO.md", "CHANGES-ZENODO.md"):
        if ENRON.search((STAGE / f).read_bytes()):
            hits.append((f, 1))
    assert not hits, f"adresy @enron.com w paczce: {hits[:10]} (razem plikow: {len(hits)})"

    every = sorted(p for p in STAGE.rglob("*") if p.is_file())
    (STAGE / "MANIFEST.sha256").write_text(
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(STAGE).as_posix()}\n" for p in every),
        encoding="utf-8")
    zpath = HERE / f"{NAME}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(p for p in STAGE.rglob("*") if p.is_file()):
            z.write(p, p.relative_to(STAGE).as_posix())
    sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
    print(f"commit {commit}: {len(every)} plikow + manifest, {zpath.stat().st_size / 1e6:.1f} MB\n{zpath}\nsha256 {sha}")


if __name__ == "__main__":
    main()
