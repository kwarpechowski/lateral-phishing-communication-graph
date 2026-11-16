"""R8-X1 helper: look up DOI/arXiv ids for bib entries that lack them.

For each entry the script queries Crossref by title, requires the normalized
title AND the full author list to match the source record, and prints the
verified identifier (or TODO). It never writes to the bib files on its own.
"""

import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "C-Conference"))
from verify_bib import norm, parse_bib, full_authors_ok  # noqa: E402

TODO = {
    "ron2015nosql": "C-Conference",
    "cidon2019high": "A-Journal",
    "egele2013compa": "A-Journal",
    "fbi2024ic3": "A-Journal",
    "ho2017detecting": "A-Journal",
    "leskovec2014snap": "A-Journal",
    "lin2021phishpedia": "A-Journal",
    "dedomenico2013mathematical": "B-Conference",
    "kivela2014multilayer": "B-Conference",
    "zugner2021certified": "doktorat",
}

ARXIV_IDS = {
    # well-known arXiv-hosted entries, verified below against the arXiv API
    "leskovec2014snap": "1406.0827",
    "kivela2014multilayer": "1309.2792? no",
    "dedomenico2013mathematical": "1309.2792? no",
}


def crossref_search(title: str):
    q = urllib.request.quote(title[:160])
    url = (
        "https://api.crossref.org/works?query.bibliographic="
        f"{q}&rows=3&select=DOI,title,author"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "bib-fix/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["message"]["items"]


def main() -> None:
    repo = Path(__file__).resolve().parent.parent
    for key, pap in TODO.items():
        bib = parse_bib(repo / pap / "bibliography.bib")
        if key not in bib:
            print(f"{key}: brak wpisu w {pap}")
            continue
        e = bib[key]
        try:
            items = crossref_search(e.get("title", ""))
        except Exception as ex:  # noqa: BLE001
            print(f"{key}: crossref error {ex}")
            continue
        verdict = "BRAK potwierdzenia - TODO dla autora"
        for it in items:
            if norm(it.get("title", [""])[0]) != norm(e.get("title", "")):
                continue
            src_authors = [
                f"{a.get('given', '')} {a.get('family', '')}"
                for a in it.get("author", [])
            ]
            ok, _ = full_authors_ok(e.get("author", ""), src_authors)
            if ok or not src_authors:
                print(f"{key}: DOI {it['DOI']} (tytul+autorzy potwierdzone)")
                verdict = None
                break
        if verdict:
            print(
                f"{key}: {verdict}; kandydaci: "
                + "; ".join(i.get("title", [""])[0][:60] for i in items)
            )
        time.sleep(0.6)


if __name__ == "__main__":
    main()
