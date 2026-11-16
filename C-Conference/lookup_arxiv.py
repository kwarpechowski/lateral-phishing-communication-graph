"""R8-X1 helper: arXiv title search for no-id entries (verified, then reported)."""

import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_bib import norm, parse_bib, full_authors_ok  # noqa: E402

CAND = {
    "leskovec2014snap": "A-Journal",
    "lin2021phishpedia": "A-Journal",
    "kivela2014multilayer": "B-Conference",
    "dedomenico2013mathematical": "B-Conference",
    "zugner2021certified": "doktorat",
    "ron2015nosql": "C-Conference",
    "ho2017detecting": "A-Journal",
}


def arxiv_search(title: str):
    q = urllib.parse.quote(f'ti:"{title[:120]}"')
    url = f"http://export.arxiv.org/api/query?search_query={q}&max_results=3"
    req = urllib.request.Request(url, headers={"User-Agent": "bib-fix/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read().decode("utf-8", errors="replace")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(data)
    out = []
    for e in root.findall("a:entry", ns):
        t = e.find("a:title", ns)
        authors = [
            a.find("a:name", ns).text
            for a in e.findall("a:author", ns)
            if a.find("a:name", ns) is not None
        ]
        iid = e.find("a:id", ns).text.split("/abs/")[-1]
        out.append(
            {
                "title": " ".join(t.text.split()) if t is not None else "",
                "authors": authors,
                "id": iid,
            }
        )
    return out


def main() -> None:
    repo = Path(__file__).resolve().parent.parent
    for key, pap in CAND.items():
        bib = parse_bib(repo / pap / "bibliography.bib")
        if key not in bib:
            continue
        e = bib[key]
        try:
            items = arxiv_search(e.get("title", ""))
        except Exception as ex:  # noqa: BLE001
            print(f"{key}: arxiv error {ex}")
            continue
        verdict = "BRAK potwierdzenia - TODO dla autora"
        for it in items:
            if norm(it["title"]) != norm(e.get("title", "")):
                continue
            ok, note = full_authors_ok(e.get("author", ""), it["authors"])
            if ok:
                print(f"{key}: arXiv {it['id']} (tytul+autorzy potwierdzone)")
                verdict = None
                break
        if verdict:
            print(
                f"{key}: {verdict}; kandydaci: "
                + "; ".join(i["title"][:50] for i in items)
            )
        time.sleep(3.0)


if __name__ == "__main__":
    main()
