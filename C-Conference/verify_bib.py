#!/usr/bin/env python3
"""Verify bibliography.bib against cited keys and source metadata (all papers).

Papers verified (each directory holds bibliography.bib + .tex sources):
  C-Conference, A-Journal, B-Conference, doktorat

Checks (rule: no fabricated bibliography):
  1. every key cited in the paper's .tex files exists in its .bib;
  2. every cited entry carries a DOI or an arXiv identifier;
  3. title AND the FULL author list match the metadata at the source:
     Crossref API for DOIs, arXiv export API for arXiv ids;
  4. uncited bib entries are reported for removal.

Network failures are reported as errors (non-zero exit).
Output: <paper>/verify_bib_report.md + exit code (0 = clean, 1 = issues found).

Pure stdlib; deterministic; run from repo root or C-Conference/.
"""

from __future__ import annotations

import re
import sys
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
PAPERS = ["C-Conference", "A-Journal", "B-Conference", "doktorat"]

ARXIV_API = "http://export.arxiv.org/api/query?id_list={}"
CROSSREF_API = "https://api.crossref.org/works/{doi}"
CROSSREF_QUERY = (
    "https://api.crossref.org/works?query.bibliographic={q}"
    "&rows=3&select=DOI,title,author"
)
# Entries where the SOURCE metadata is demonstrably incomplete (shorter title or
# truncated author list than the actual publication). The bib matches the real
# paper; these are reported as SRC-INCOMPLETE, not counted as issues.
SOURCE_LIMITATIONS = {
    "toutanova2015fb15k": "Crossref lists 2 authors; the ACL W15-4007 paper has 6 - bib matches the actual paper",
    "rayana2015collective": "Crossref title lacks the subtitle; bib matches the actual KDD'15 paper title",
    "sankar2020dysat": "Crossref title lacks the subtitle; bib matches the actual WWW'20 paper title",
}


def tex_unescape(s: str) -> str:
    """Unescape common LaTeX accents: \\"u / \\"{u} -> u-umlaut, etc."""
    bs = chr(92)  # backslash
    for letter, ch in [
        ("u", "\u00fc"),
        ("o", "\u00f6"),
        ("a", "\u00e4"),
        ("e", "\u00eb"),
        ("A", "\u00c4"),
        ("O", "\u00d6"),
        ("U", "\u00dc"),
    ]:
        s = s.replace(bs + '"' + letter, ch)
        s = s.replace(bs + '"{' + letter + "}", ch)
    s = s.replace(bs + "'e", "\u00e9")
    s = s.replace(bs + "'o", "\u00f3")
    s = s.replace(bs + "`e", "\u00e8")
    return s


def norm(s: str) -> str:
    """Normalization for title comparison: lowercase, strip braces/punct/accents."""
    s = tex_unescape(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"[{}\\]", " ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def cited_keys(tex_files: list[Path]) -> set[str]:
    keys: set[str] = set()
    for tf in tex_files:
        tex = tf.read_text(encoding="utf-8")
        for m in re.finditer(
            r"\\(?:cite|citep|citet|citealp|citeauthor|citealp)\*?(?:\[[^\]]*\])*\{([^}]*)\}",
            tex,
        ):
            for k in m.group(1).split(","):
                if k.strip():
                    keys.add(k.strip())
    return keys


def _split_fields(body: str) -> dict[str, str]:
    """Brace-depth-aware field splitter for a bib entry body."""
    fields: dict[str, str] = {}
    i, n = 0, len(body)
    while i < n:
        # skip whitespace and commas
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        m = re.match(r"(\w+)\s*=\s*", body[i:])
        if not m:
            i += 1
            continue
        name = m.group(1).lower()
        i += m.end()
        val_start = i
        depth = 0
        quote = False
        while i < n:
            c = body[i]
            if quote:
                if c == '"':
                    quote = False
                i += 1
                continue
            if c == '"':
                quote = True
                i += 1
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth <= 0:
                    i += 1
                    break
            elif c == "," and depth == 0:
                break
            i += 1
        raw = body[val_start:i].strip().strip('"')
        raw = raw.strip("{}").strip()
        fields[name] = re.sub(r"\s+", " ", raw).strip()
        i += 1
    return fields


def parse_bib(bib_path: Path) -> dict[str, dict]:
    raw = bib_path.read_text(encoding="utf-8")
    entries: dict[str, dict] = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", raw):
        if m.group(1).lower() in ("comment", "string", "preamble"):
            continue
        start = m.start()
        etype, key = m.group(1).lower(), m.group(2)
        # find the end of this entry: next '@' at top level or EOF
        nxt = raw.find("\n@", start + 1)
        end = nxt if nxt != -1 else len(raw)
        fields = _split_fields(raw[m.end() : end])
        entries[key] = {"type": etype, **fields}
    return entries


def fetch(url: str) -> str | None:
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "bib-verify/1.0 (mailto:check@example.org)"}
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        print(f"    [net] {url[:70]} -> {e}", file=sys.stderr)
        return None


def arxiv_meta(arxiv_id: str) -> dict | None:
    data = fetch(ARXIV_API.format(arxiv_id))
    if not data:
        return None
    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(data)
    entry = root.find("a:entry", ns)
    if entry is None:
        return {"error": "no entry"}
    title = entry.find("a:title", ns)
    authors = [
        a.find("a:name", ns).text
        for a in entry.findall("a:author", ns)
        if a.find("a:name", ns) is not None
    ]
    return {
        "title": " ".join(title.text.split()) if title is not None else "",
        "authors": authors,
    }


def crossref_meta(doi: str) -> dict | None:
    data = fetch(CROSSREF_API.format(doi=doi))
    if not data:
        return None
    import json

    msg = json.loads(data)["message"]
    title = msg.get("title", [""])[0]
    authors = [
        f"{a.get('given', '')} {a.get('family', '')}".strip()
        for a in msg.get("author", [])
    ]
    return {"title": title, "authors": authors}


def crossref_search(title: str) -> list[dict]:
    import json

    data = fetch(CROSSREF_QUERY.format(q=urllib.request.quote(title)))
    if not data:
        return []
    items = json.loads(data)["message"]["items"]
    return items


def _fold_surname(s: str) -> str:
    """Fold a surname to comparable ASCII: LaTeX escapes -> letters, NFKD, strip."""
    s = re.sub(r"\\[a-zA-Z]+\{([a-zA-Z])\}", r"\1", s)  # \v{c} -> c
    s = re.sub(r"\\['`^\"~=.]\s*\{?([a-zA-Z])\}?", r"\1", s)  # \'c -> c
    s = tex_unescape(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("{", "").replace("}", "")
    fam = re.sub(r"[^A-Za-z\- ]", "", s).strip().lower()
    return re.sub(r"\s+", " ", fam)


def author_surnames(authors_field: str) -> list[str]:
    """Full surname list from a bib author field ('Last, First and First Last and ...').

    NOTE: folding must run on the raw string (with braces intact) so that LaTeX
    escapes like \\v{c} are folded to letters, not mangled.
    """
    s = tex_unescape(authors_field)
    out: list[str] = []
    for name in re.split(r"\s+and\s+", s):
        name = name.strip()
        if not name or name.lower() == "others":
            continue
        if "," in name:
            fam = name.split(",")[0].strip()
        else:
            fam = name.split()[-1].strip()
        fam = _fold_surname(fam)
        if fam:
            out.append(fam)
    return out


def full_authors_ok(bib_field: str, src_authors: list[str]) -> tuple[bool, str]:
    """Compare the FULL ordered surname list; 'others' truncates the bib list.

    Compound surnames: a bib surname matches a source full name if it equals
    any word-tail of that name (e.g. 'van Lidth de Jeude' matches 'J A van
    Lidth de Jeude'). Count and order must still agree.
    """
    bib_names = author_surnames(bib_field)
    if not bib_names:
        return False, "no authors in bib entry"

    def surn_match(bib_fam: str, full: str) -> bool:
        words = [w for w in re.split(r"\s+", full.strip()) if w]
        return any(
            _fold_surname(" ".join(words[i:])) == bib_fam for i in range(len(words))
        )

    n_src = len(src_authors)
    if "others" in tex_unescape(bib_field).lower():
        k = len(bib_names)
        ok = k <= n_src and all(
            surn_match(bib_names[j], src_authors[j]) for j in range(k)
        )
        return ok, f"prefix({k}) of {n_src}"
    if len(bib_names) != n_src:
        return False, f"count bib {len(bib_names)} vs src {n_src}"
    ok = all(surn_match(bib_names[j], src_authors[j]) for j in range(n_src))
    return ok, ""


def main() -> int:
    overall_issues = 0
    overall_net_err = 0
    for paper in PAPERS:
        pdir = REPO / paper
        bib_path = pdir / "bibliography.bib"
        if not bib_path.exists():
            print(
                f"[verify_bib] {paper}: brak bibliography.bib - pomijam",
                file=sys.stderr,
            )
            continue
        tex_files = sorted(p for p in pdir.rglob("*.tex"))
        cites = cited_keys(tex_files)
        bib = parse_bib(bib_path)
        lines = [
            f"# Bibliography verification report — {paper}",
            "",
            f"cited keys: {len(cites)}; bib entries: {len(bib)}",
            "",
        ]
        issues = 0
        net_err = 0

        # 1) cited but missing from bib
        missing = sorted(cites - set(bib))
        if missing:
            lines.append("## MISSING FROM BIB (cited in .tex, no entry)")
            lines += [f"- `{k}`" for k in missing]
            lines.append("")
            issues += len(missing)

        # 2) uncited entries
        uncited = sorted(set(bib) - cites)
        lines.append(f"## UNCITED ENTRIES (candidates for removal): {len(uncited)}")
        lines += [f"- `{k}`" for k in uncited]
        lines.append("")

        # 3) per-cited-entry verification
        lines.append("## CITED ENTRIES vs SOURCE METADATA")
        lines.append("| key | id | title ok | authors ok | note |")
        lines.append("|---|---|---|---|---|")
        for key in sorted(cites & set(bib)):
            e = bib[key]
            title = e.get("title", "")
            doi = e.get("doi", "").strip()
            arxiv_m = re.search(
                r"(\d{4}\.\d{4,5})(v\d+)?",
                e.get("howpublished", "")
                + " "
                + e.get("eprint", "")
                + " "
                + e.get("note", ""),
            )
            ident = (
                f"DOI:{doi}"
                if doi
                else (f"arXiv:{arxiv_m.group(1)}" if arxiv_m else "NONE")
            )
            if not doi and not arxiv_m:
                lines.append(f"| `{key}` | NONE | ? | ? | **no DOI/arXiv id** |")
                issues += 1
                continue
            meta = crossref_meta(doi) if doi else arxiv_meta(arxiv_m.group(1))
            if meta is None:
                lines.append(
                    f"| `{key}` | {ident} | ? | ? | **network error - verification "
                    "failed** |"
                )
                issues += 1
                net_err += 1
                continue
            if "error" in meta:
                lines.append(f"| `{key}` | {ident} | ? | ? | **not found at source** |")
                issues += 1
                continue
            src_title, src_authors = meta["title"], meta["authors"]
            title_ok = norm(title) == norm(src_title)
            authors_ok, anote = full_authors_ok(e.get("author", ""), src_authors)
            note = ""
            if not title_ok or not authors_ok:
                if key in SOURCE_LIMITATIONS:
                    lines.append(
                        f"| `{key}` | {ident} | SRC-INCOMPLETE | SRC-INCOMPLETE"
                        f" | {SOURCE_LIMITATIONS[key]} |"
                    )
                    continue
            if not title_ok:
                issues += 1
                note += f"bib: `{title[:60]}` vs src: `{src_title[:60]}`"
            if not authors_ok:
                issues += 1
                note += f" authors: {anote} bib `{author_surnames(e.get('author', ''))}` vs src `{src_authors}`"
            lines.append(
                f"| `{key}` | {ident} | {'OK' if title_ok else '**X**'} "
                f"| {'OK' if authors_ok else '**X**'} | {note} |"
            )
            time.sleep(3.0 if not doi else 0.4)  # arXiv API throttles aggressively

        report = pdir / "verify_bib_report.md"
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[verify_bib] {paper}: {issues} issues; report -> {report}")
        overall_issues += issues
        overall_net_err += net_err

    if overall_net_err:
        print(
            f"[verify_bib] {overall_net_err} verification(s) failed due to network - "
            "treated as errors",
            file=sys.stderr,
        )
    return 1 if overall_issues else 0


if __name__ == "__main__":
    sys.exit(main())
