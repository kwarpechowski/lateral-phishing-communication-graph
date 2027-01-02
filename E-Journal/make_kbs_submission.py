#!/usr/bin/env python3
"""Builds the files for the Knowledge-Based Systems submission in E-Journal/submission-kbs/ (flat LaTeX source, as Editorial
Manager needs, plus supplement, highlights, cover letter and declaration of interest) and compiles the flat source as a check."""
import pathlib
import re
import shutil
import subprocess
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "submission-kbs"
SRC = OUT / "source"

DECLARATION = """---
title: Declaration of competing interest
---

**Manuscript:** Validating a knowledge store that writes to itself: Planted claims in retrieval-augmented loops

**Authors:** Kamil Warpechowski, Paweł Kuraś, Daniel Kleczyński, Bogdan Księżopolski

The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.
"""


def flatten(text: str) -> str:
    def inline(m):
        f = m.group(1)
        return (HERE / (f if f.endswith(".tex") else f + ".tex")).read_text(encoding="utf-8").rstrip() + "\n"

    text = re.sub(r"\\csname @@input\\endcsname\s+(tables/\w+)", inline, text)
    text = re.sub(r"\\input\{(tables/[\w.]+)\}", inline, text)
    return text


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    SRC.mkdir(parents=True)
    tex = flatten((HERE / "main.tex").read_text(encoding="utf-8"))
    figs = re.findall(r"\{figures/([\w.]+)\}", tex)
    tex = tex.replace("{figures/", "{")
    assert "tables/" not in tex.replace("\\texttt", ""), "unflattened input"
    (SRC / "main.tex").write_text(tex, encoding="utf-8")
    for f in figs:
        shutil.copy(HERE / "figures" / f, SRC / f)
    for f in ("bibliography.bib", "cas-sc.cls", "cas-common.sty"):
        shutil.copy(HERE / f, SRC / f)
    shutil.copytree(HERE / "thumbnails", SRC / "thumbnails")
    subprocess.run(["tectonic", "--keep-intermediates", "main.tex"], cwd=SRC, check=True, capture_output=True)
    shutil.copy(SRC / "main.pdf", OUT / "manuscript.pdf")
    keep = {"main.tex", "main.bbl", "bibliography.bib", "cas-sc.cls", "cas-common.sty", "thumbnails", *figs}
    for p in SRC.iterdir():
        if p.name not in keep:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    with zipfile.ZipFile(OUT / "latex_source.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(SRC.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(SRC))
    shutil.copy(HERE / "supplement.pdf", OUT / "supplementary_material.pdf")
    shutil.copy(HERE / "highlights.txt", OUT / "highlights.txt")
    subprocess.run(["pandoc", "-f", "markdown", str(HERE / "COVER_LETTER.md"), "-o", str(OUT / "cover_letter.docx")], check=True)
    subprocess.run(["pandoc", "-f", "markdown", "-o", str(OUT / "declaration_of_interest.docx")], input=DECLARATION, text=True, check=True)
    for p in sorted(OUT.iterdir()):
        if p.is_file():
            print(f"{p.name}\t{p.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
