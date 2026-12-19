#!/usr/bin/env python3
"""Buduje pakiet zgloszeniowy pracy B do JISA (Journal of Information Security and Applications).

Odpowiednik scripts/make_submission.sh (czesc B) + make_jisa_submission_zip.ps1, na macOS/Linux.
Nie dotyka B-Journal/submission/ (pakiet z 8.12.2026); pisze do B-Journal/submission-jisa/.

Co robi:
  * kopiuje main.tex i supplementary.tex bez komentarzy (scripts/strip_comments.py),
  * kopiuje bibliografie, klase CAS, tabele, rysunki, miniatury,
  * kopiuje list przewodni (.md + .docx), highlights, abstrakt (plain), biogramy (vitae/*.txt)
    i generuje vitae.docx ze wszystkich biogramow (pandoc),
  * buduje main.pdf i supplementary.pdf tectonikiem w pakiecie,
  * porownuje tekst PDF-ow pakietu z PDF-ami z B-Journal/ (pdftotext); rozny tekst = blad,
  * pakuje wszystko do B-Journal/JISA_submission_package_<data>.zip.

Uzycie:  python3 B-Journal/make_jisa_submission.py
Wymaga: tectonic, pandoc, pdftotext; aktualnych B-Journal/main.pdf i supplementary.pdf.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import shutil
import subprocess
import sys
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
OUT = HERE / "submission-jisa"
ZIP = HERE / f"JISA_submission_package_{dt.date.today():%Y-%m-%d}.zip"
COPY_FILES = ("bibliography.bib", "cas-sc.cls", "cas-common.sty", "cas-model2-names.bst",
              "cover_letter.md", "cover_letter.docx", "highlights.txt", "abstract_plain.txt")
COPY_DIRS = ("tables", "figures", "thumbnails", "vitae")
VITAE_ORDER = ("kw.txt", "bk.txt", "pk.txt")


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"BLAD: {' '.join(map(str, cmd))}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    return r.stdout


def pdf_text(p: pathlib.Path) -> str:
    return " ".join(run(["pdftotext", str(p), "-"]).split())


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for tex in ("main.tex", "supplementary.tex"):
        run([sys.executable, str(REPO / "scripts" / "strip_comments.py"), str(HERE / tex), str(OUT / tex)])
    for f in COPY_FILES:
        shutil.copy2(HERE / f, OUT / f)
    for d in COPY_DIRS:
        shutil.copytree(HERE / d, OUT / d)

    # vitae.docx ze wszystkich biogramow (kolejnosc autorow)
    md = "\n\n".join((HERE / "vitae" / f).read_text(encoding="utf-8").strip() for f in VITAE_ORDER)
    (OUT / "vitae" / "vitae.md").write_text("# Vitae\n\n" + md + "\n", encoding="utf-8")
    run(["pandoc", str(OUT / "vitae" / "vitae.md"), "-o", str(OUT / "vitae.docx")])

    for tex in ("supplementary.tex", "main.tex"):
        run(["tectonic", "-X", "compile", tex], cwd=OUT)
    for pdf in ("main.pdf", "supplementary.pdf"):
        a, b = pdf_text(HERE / pdf), pdf_text(OUT / pdf)
        if a != b:
            sys.exit(f"BLAD: tekst {pdf} w pakiecie rozni sie od B-Journal/{pdf}")
        print(f"tekst {pdf}: identyczny z B-Journal/{pdf}")

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(x for x in OUT.rglob("*") if x.is_file()):
            z.write(p, p.relative_to(OUT).as_posix())
    n = sum(1 for x in OUT.rglob("*") if x.is_file())
    print(f"OK: {ZIP} ({ZIP.stat().st_size / 2**20:.1f} MB, {n} plikow)")


if __name__ == "__main__":
    main()
