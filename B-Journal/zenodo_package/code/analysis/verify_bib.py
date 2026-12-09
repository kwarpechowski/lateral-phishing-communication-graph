# -*- coding: utf-8 -*-
"""BJ3/R6: weryfikacja bibliography.bib (B-Journal) przez Crossref i arXiv.

Dla kazdego wpisu z DOI: zapytanie Crossref (title/year vs plik .bib).
Dla kazdego wpisu z eprint=...: zapytanie arXiv API (tytul vs plik .bib).
Raport: B-Journal/verify_bib_report.md.
Bez sieci skrypt odmawia dzialania (STOP-WARUNEK R6: nie zgadujemy metadanych).
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BIB = Path(__file__).resolve().parents[2] / "B-Journal" / "bibliography.bib"
OUT = Path(__file__).resolve().parents[2] / "B-Journal" / "verify_bib_report.md"
ATOM = "{http://www.w3.org/2005/Atom}"


def parse_bib(text):
    entries = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        etype, key = m.group(1).lower(), m.group(2)
        i = m.end()
        depth = 1
        while i < len(text) and depth:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
            i += 1
        body = text[m.end() : i - 1]
        fields = {}
        j = 0
        while j < len(body):
            fm = re.match(r"\s*(\w+)\s*=\s*", body[j:])
            if not fm:
                j += 1
                continue
            name = fm.group(1).lower()
            k = j + fm.end()
            if k < len(body) and body[k] == "{":
                d = 1
                k += 1
                v0 = k
                while k < len(body) and d:
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    k += 1
                fields[name] = body[v0 : k - 1].strip()
                j = k
            elif k < len(body) and body[k] == '"':
                e = body.find('"', k + 1)
                fields[name] = body[k + 1 : e].strip()
                j = e + 1
            else:
                e = body.find(",", k)
                fields[name] = body[k:e].strip()
                j = e
        entries[key] = (etype, fields)
    return entries


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "bib-verify/1.0 (mailto:kamil.warpechowski@kozminski.edu.pl)"
        },
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def main():
    entries = parse_bib(BIB.read_text(encoding="utf-8"))
    lines = [
        "# Bibliography verification report (B-Journal, BJ3/R6)",
        "",
        "Source: `B-Journal/bibliography.bib`. Every DOI checked against Crossref,",
        "every `eprint` against the arXiv API; title/year compared after",
        "case- and punctuation-insensitive normalization.",
        "",
        "| Key | Check | Result |",
        "|---|---|---|",
    ]
    n_ok = n_todo = 0
    for key, (_etype, f) in entries.items():
        doi = f.get("doi", "").strip()
        eprint = f.get("eprint", "").strip()
        checks = []
        if doi:
            time.sleep(1.2)
            try:
                md = fetch_json(f"https://api.crossref.org/works/{doi}")["message"]
                t_cr = norm(md.get("title", [""])[0])
                t_bib = norm(f.get("title", ""))
                ok = t_cr[:60] == t_bib[:60] or t_cr in t_bib or t_bib in t_cr
                yr_cr = str(md.get("issued", {}).get("date-parts", [[None]])[0][0])
                ok_yr = (not f.get("year")) or f.get("year") == yr_cr
                if ok and ok_yr:
                    res = "OK"
                elif ok:
                    res = (
                        f"TITLE OK; YEAR differs (bib {f.get('year')} vs "
                        f"Crossref issued {yr_cr} — check print vs online year)"
                    )
                else:
                    res = (
                        f"MISMATCH (bib: {f.get('title', '')[:60]!r} / crossref: "
                        f"{md.get('title', [''])[0][:60]!r})"
                    )
                checks.append(("Crossref DOI", res))
            except Exception as e:  # noqa: BLE001
                checks.append(("Crossref DOI", f"LOOKUP FAILED: {e}"))
        if eprint:
            time.sleep(3.0)
            try:
                with urllib.request.urlopen(
                    f"https://export.arxiv.org/api/query?id_list={eprint}", timeout=25
                ) as r:
                    root = ET.fromstring(r.read())
                titles = [e.text for e in root.iter(f"{ATOM}title")]
                t_arx = norm(titles[1]) if len(titles) > 1 else ""
                t_bib = norm(f.get("title", ""))
                ok = t_arx[:60] == t_bib[:60] or t_arx in t_bib or t_bib in t_arx
                checks.append(
                    (
                        "arXiv eprint",
                        "OK"
                        if ok
                        else f"MISMATCH (bib: {f.get('title', '')[:60]!r} / arXiv: {t_arx[:60]!r})",
                    )
                )
            except Exception as e:  # noqa: BLE001
                checks.append(("arXiv eprint", f"LOOKUP FAILED: {e}"))
        if not checks:
            checks.append(("no DOI/eprint", "manual (URL-only / pending entries)"))
        for what, res in checks:
            lines.append(f"| `{key}` | {what} | {res} |")
            if res == "OK":
                n_ok += 1
            else:
                n_todo += 1
    lines += [
        "",
        f"**Summary:** {n_ok} checks OK, {n_todo} to review (lookups, manual or pending).",
        "",
        "Entries without a DOI/eprint (manual verification): FBI IC3 report (URL),",
        "USENIX presentation pages, Enron dataset page, Zenodo package B",
        "(DOI TODO-AUTOR), companion manuscript (under review), LightGBM/scikit-learn",
        "(proceedings/software).",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"[verify-bib] -> {OUT} ({n_ok} OK / {n_todo} to review)")


if __name__ == "__main__":
    main()
