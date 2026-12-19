#!/usr/bin/env python3
"""Build the ESWA (double-anonymized) submission package of paper A.

Run from A-Journal/ after the supplement has been compiled at least once
(supplementary.aux is needed to resolve the cross-references into the supplement):

    python3 make_eswa_submission.py [outdir]

What it does, in submission-eswa/ (or outdir):
  * copies main.tex, en/*.tex, the tables and figures actually used, the bibliography
    and the Elsevier class files;
  * switches double-anonymized mode on (\\anonymoustrue) in main.tex and supplementary.tex;
  * strips every LaTeX comment from the copied .tex files (sources are visible to the
    journal, and the comments hold working notes and earlier targets);
  * replaces \\ref{...} into the supplement with the resolved numbers and drops xr-hyper,
    so the manuscript compiles on its own in Editorial Manager;
  * removes the authors' own Zenodo record from the copied bibliography;
  * copies the title page, highlights and cover letter, which are separate items.
The PDFs are then built with build_eswa_submission.sh (or by hand, xelatex/bibtex).
"""
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "submission-eswa"
SWITCH = "%ANONYMOUS-SWITCH%"
SELF_BIB_KEYS = {"warpechowski2026zenodo"}


def strip_comments(text: str) -> str:
    out = []
    for line in text.splitlines():
        i, cut = 0, None
        while i < len(line):
            if line[i] == "%":
                j, bs = i - 1, 0
                while j >= 0 and line[j] == "\\":
                    bs += 1
                    j -= 1
                if bs % 2 == 0:
                    cut = i
                    break
            i += 1
        if cut is None:
            out.append(line)
        elif line[:cut].strip() == "":
            continue  # comment-only line: drop it
        else:
            out.append(line[:cut].rstrip() + "%")  # keep % to preserve spacing
    return "\n".join(out) + "\n"


def resolve_anonymous(text: str) -> str:
    """Resolve \\ifanonymous blocks as if \\anonymoustrue, so that the non-anonymous
    branch (author names, CRediT, the Zenodo citation) is absent from the uploaded sources."""
    text = re.sub(r"^\\newif\\ifanonymous\s*$", "", text, flags=re.M)
    fi, el = r"\\fi(?![A-Za-z])", r"\\else(?![A-Za-z])"
    text = re.sub(r"\\ifanonymous" + el + r".*?" + fi, "", text, flags=re.S)
    text = re.sub(r"\\ifanonymous(?![A-Za-z])(.*?)" + el + r".*?" + fi, lambda m: m.group(1), text, flags=re.S)
    text = text.replace(SWITCH, "")
    assert "anonymous" not in text.replace("anonymized", ""), "unresolved anonymity switch"
    return text


def supp_labels() -> dict:
    aux = HERE / "supplementary.aux"
    if not aux.exists():
        sys.exit("supplementary.aux missing: compile supplementary.tex first")
    labels = {}
    for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", aux.read_text(encoding="utf-8")):
        labels[m.group(1)] = m.group(2)
    return labels


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "en").mkdir(parents=True)
    (OUT / "tables").mkdir()
    (OUT / "figures").mkdir()
    labels = supp_labels()

    def fix_refs(t: str) -> str:
        def r(m):
            key = m.group(1)
            if key in labels and (key.startswith("stab:") or key.startswith("sfig:") or key.startswith("supp")):
                return labels[key]
            return m.group(0)
        return re.sub(r"\\ref\{([^}]+)\}", r, t)

    # main.tex
    t = (HERE / "main.tex").read_text(encoding="utf-8")
    assert SWITCH in t
    t = resolve_anonymous(strip_comments(t))
    t = re.sub(r"^\\usepackage\{xr-hyper\}\s*$", "", t, flags=re.M)
    t = re.sub(r"^\\externaldocument\{supplementary\}\s*$", "", t, flags=re.M)
    t = strip_comments(fix_refs(t))
    (OUT / "main.tex").write_text(t, encoding="utf-8")

    # sections
    used_tex = [t]
    for f in sorted((HERE / "en").glob("*.tex")):
        s = strip_comments(fix_refs(f.read_text(encoding="utf-8")))
        (OUT / "en" / f.name).write_text(s, encoding="utf-8")
        used_tex.append(s)

    # supplement
    s = (HERE / "supplementary.tex").read_text(encoding="utf-8")
    assert SWITCH in s
    s = resolve_anonymous(strip_comments(s))
    (OUT / "supplementary.tex").write_text(s, encoding="utf-8")
    used_tex.append(s)

    # tables actually \input
    alltex = "\n".join(used_tex)
    tabs = re.findall(r"\\input\{tables/([^}]+)\}", alltex)
    tabs += re.findall(r"@@input\\endcsname\s+tables/([A-Za-z0-9_.-]+)", alltex)
    for name in sorted(set(tabs)):
        src = HERE / "tables" / (name if name.endswith(".tex") else name + ".tex")
        txt = strip_comments(src.read_text(encoding="utf-8"))
        (OUT / "tables" / src.name).write_text(txt, encoding="utf-8")
        used_tex.append(txt)
    alltex = "\n".join(used_tex)

    # figures actually included
    for name in sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", alltex))):
        base = pathlib.Path(name).name
        cands = [HERE / "figures" / base] + [HERE / "figures" / (base + e) for e in (".pdf", ".png", ".jpg")]
        src = next((c for c in cands if c.is_file()), None)
        if src is None:
            sys.exit(f"figure not found: {name}")
        shutil.copy2(src, OUT / "figures" / src.name)

    # bibliography without the authors' own record
    bib = (HERE / "bibliography.bib").read_text(encoding="utf-8")
    entries = re.split(r"(?m)^(?=@)", bib)
    kept = [e for e in entries if not any(re.match(r"@\w+\{" + k + ",", e) for k in SELF_BIB_KEYS)]
    bib_out = "".join(kept)
    # drop comment lines (working notes) that sit outside the entries
    bib_out = "\n".join(l for l in bib_out.splitlines() if not l.lstrip().startswith("%")) + "\n"
    (OUT / "bibliography.bib").write_text(bib_out, encoding="utf-8")

    for f in ("cas-sc.cls", "cas-common.sty", "cas-model2-names.bst"):
        shutil.copy2(HERE / f, OUT / f)

    # separate items (not anonymized; not sent to reviewers)
    sep = OUT / "separate-items"
    sep.mkdir()
    for f in ("title_page.tex", "cover_letter_eswa.md", "highlights.txt", "abstract_plain.txt", "orcid_information.md"):
        shutil.copy2(HERE / f, sep / f)

    print(f"package written to {OUT}")


if __name__ == "__main__":
    main()
