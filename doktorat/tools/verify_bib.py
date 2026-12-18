# -*- coding: utf-8 -*-
"""Etap D runda 2: weryfikacja bibliography.bib u zrodla.

Dla kazdego wpisu:
- jesli ma DOI: GET https://doi.org/<DOI> z Accept: application/x-bibtex
  (crossref/datacite) i porownaj autorow/tytul/rok,
- jesli nie ma DOI a ma arXiv ID (howpublished/note arXiv:XXXX.XXXXX):
  GET https://arxiv.org/bibtex/<id> i porownaj,
- inaczej: status MANUAL (weryfikacja reczna).

Wyjscie: doktorat/verify_bib_report.md + krotkie podsumowanie na stdout.
Uwaga na limity: ~1-2 req/s do crossref (uprzejmy user-agent).
"""

import re
import sys
import time
import unicodedata
from pathlib import Path

try:
    import requests
except ImportError:
    sys.exit("Brak 'requests' w venv — uruchom z venv doktorata")

HERE = Path(__file__).resolve().parent
DOK = HERE.parent
BIB = DOK / "bibliography.bib"
OUT = DOK / "verify_bib_report.md"

HDRS = {"Accept": "application/x-bibtex", "User-Agent": "bib-verify/1.0 (mailto:local)"}


def parse_entries(text):
    """Prosty parser wpisow bib (poziom klamer)."""
    entries = []
    i = 0
    n = len(text)
    while i < n:
        m = re.search(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text[i:])
        if not m:
            break
        start = i + m.start()
        typ, key = m.group(1).lower(), m.group(2)
        j = i + m.end()
        depth = 1
        while j < n and depth > 0:
            if text[j] == "{":
                depth += 1
            elif text[j] == "}":
                depth -= 1
            j += 1
        body = text[i + m.end() : j - 1]
        entries.append((typ, key, body))
        i = j
    return entries


def fields(body):
    out = {}
    # parsuj pola "klucz = {wartosc}" z zagniezdzeniem klamer
    i = 0
    n = len(body)
    while i < n:
        m = re.compile(r"(\w+)\s*=\s*").search(body, i)
        if not m:
            break
        k = m.group(1).lower()
        j = m.end()
        if j < n and body[j] == "{":
            depth = 1
            j += 1
            vstart = j
            while j < n and depth > 0:
                if body[j] == "{":
                    depth += 1
                elif body[j] == "}":
                    depth -= 1
                j += 1
            val = body[vstart : j - 1]
        elif body[j] == '"':
            j += 1
            vstart = j
            while j < n and body[j] != '"':
                j += 1
            val = body[vstart:j]
        else:
            vstart = j
            while j < n and body[j] not in ",\n}":
                j += 1
            val = body[vstart:j]
        out.setdefault(k, val)
        i = j
        while i < n and body[i] in ", \n\t":
            i += 1
    return out


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return s.strip()


def authors_list(s):
    return [a for a in re.split(r"\s+and\s+", s or "") if a.strip()]


def surnames(s):
    out = []
    for a in authors_list(s):
        a = a.strip().replace("{", "").replace("}", "")
        if "," in a:
            out.append(norm(a.split(",")[0]))
        else:
            parts = a.split()
            out.append(norm(parts[-1] if parts else ""))
    return out


def fetch(url, timeout=25):
    try:
        r = requests.get(url, headers=HDRS, timeout=timeout, allow_redirects=True)
        if r.status_code == 200:
            return r.text
    except Exception as e:
        return None
    return None


def cmp_entry(local, remote):
    """Porownaj tytul/rok/nazwiska; zwroc liste roznice."""
    probs = []
    lt, rt = norm(local.get("title")), norm(remote.get("title"))
    if lt and rt and lt[:60] != rt[:60]:
        # toleruj krótkie roznice formatowania: porownaj tokeny
        if set(lt.split()) & set(rt.split()) != set(lt.split()) and set(
            rt.split()
        ) - set(lt.split()):
            probs.append(
                f"tytul lokalny: {local.get('title')!r} vs zdalny: {remote.get('title')!r}"
            )
    la, ra = surnames(local.get("author", "")), surnames(remote.get("author", ""))
    if la and ra:
        missing = [x for x in la if x not in ra]
        extra = [x for x in ra if x not in la]
        if missing:
            probs.append(f"autorzy tylko lokalnie: {missing}")
        if extra and len(extra) > len(ra) / 2:
            probs.append(f"autorzy tylko zdalnie: {extra[:6]}")
        elif extra and not missing and len(la) != len(ra):
            probs.append(
                f"liczba autorow rozna: {len(la)} vs {len(ra)} (zdalnie dodatkowi: {extra[:4]})"
            )
    ly, ry = local.get("year", ""), remote.get("year", "")
    if ly and ry and ly.strip() != ry.strip():
        probs.append(f"rok {ly} vs {ry}")
    return probs


def main():
    text = BIB.read_text(encoding="utf-8")
    entries = parse_entries(text)
    print(f"[verify_bib] {len(entries)} wpisow w bibliography.bib")
    rows = []
    n_ok = n_fix = n_unconf = n_manual = 0
    for typ, key, body in entries:
        f = fields(body)
        doi = re.sub(r"[{}]", "", f.get("doi", "")).strip()
        howp = f.get("howpublished", "") or ""
        note = f.get("note", "") or ""
        epr = f.get("eprint", "") or ""
        arx = re.search(
            r"arxiv[: ]*(\d{4}\.\d{4,5})", (howp + " " + note + " " + epr), re.I
        )
        src = None
        remote = None
        if doi:
            src = f"https://doi.org/{doi}"
            raw = fetch(src)
            if raw and "@" in raw:
                r_entries = parse_entries(raw)
                if r_entries:
                    remote = fields(r_entries[0][2])
            if remote is None:
                time.sleep(1.0)
        if remote is None and arx:
            src = f"https://arxiv.org/bibtex/{arx.group(1)}"
            raw = fetch(src)
            if raw and "@" in raw:
                r_entries = parse_entries(raw)
                if r_entries:
                    remote = fields(r_entries[0][2])
        if remote is None:
            # MANUAL: sprobuj arXiv API po dokladnym tytule
            t = re.sub(r"[{}\\]", "", f.get("title", "")).strip()
            if t:
                q = t.replace(" ", "%20")
                try:
                    r = requests.get(
                        f"http://export.arxiv.org/api/query?search_query=ti:%22{q}%22&max_results=1",
                        timeout=25,
                    )
                    m = re.search(r"<id>http://arxiv.org/abs/([^<v]+)", r.text)
                    if m and m.group(1):
                        cand = m.group(1)
                        raw = fetch(f"https://arxiv.org/bibtex/{cand}")
                        if raw and "@" in raw:
                            r_entries = parse_entries(raw)
                            if r_entries:
                                rmt = fields(r_entries[0][2])
                                probs = cmp_entry(f, rmt)
                                if not probs:
                                    src = f"https://arxiv.org/abs/{cand} (dopasowanie tytulem)"
                                    rows.append(
                                        (
                                            key,
                                            src,
                                            "OK",
                                            "zweryfikowano przez arXiv; wpisz DOI/arXiv we wpisie",
                                        )
                                    )
                                    n_ok += 1
                                    time.sleep(0.6)
                                    continue
                except Exception:
                    pass
                time.sleep(0.6)
            if doi or arx:
                status = "NIEPOTWIERDZONE"
                detail = f"zrodlo ({src}) nie odpowiada / nieparsowalne"
                n_unconf += 1
            else:
                status = "MANUAL"
                detail = "brak DOI/arXiv — weryfikacja reczna"
                n_manual += 1
            rows.append((key, src or "-", status, detail))
        else:
            probs = cmp_entry(f, remote)
            if not probs:
                status = "OK"
                detail = ""
                n_ok += 1
            else:
                status = "ROZNICE"
                detail = "; ".join(probs)
                n_fix += 1
            rows.append((key, src, status, detail))
        time.sleep(0.6)
    # raport
    lines = [
        "# Weryfikacja bibliografii (runda 2, auto)",
        "",
        f"Wygenerowano przez `tools/verify_bib.py`. Zrodlo: DOI content negotiation"
        f" (https://doi.org z Accept: application/x-bibtex) lub arXiv bibtex.",
        f"Wynik: OK={n_ok}, ROZNICE={n_fix}, NIEPOTWIERDZONE={n_unconf}, MANUAL={n_manual}.",
        "",
        "| Klucz | Zrodlo weryfikacji | Status | Uwagi |",
        "|---|---|---|---|",
    ]
    for key, src, status, detail in rows:
        detail = detail.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| `{key}` | {src} | {status} | {detail} |")
    lines += [
        "",
        "## Legenda",
        "- OK — autorzy/tytul/rok zgodne ze zrodlem.",
        "- ROZNICE — roznice do przegladania (wiele z nich to rozne konwencje zapisu,",
        "  np. pelne imiona vs inicjaly, pelny vs krotszy tytul, rok preprintu vs roku",
        "  publikacji) — kazda wymaga decyzji redakcyjnej.",
        "- NIEPOTWIERDZONE — zrodlo nie odpowiada; nie usuwac, oznaczyc do recznej weryfikacji.",
        "- MANUAL — brak DOI/arXiv we wpisie.",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"[verify_bib] OK={n_ok} ROZNICE={n_fix} NIEPOTWIERDZONE={n_unconf} MANUAL={n_manual}"
    )
    print(f"[verify_bib] raport -> {OUT}")
    for key, src, status, detail in rows:
        if status in ("ROZNICE", "NIEPOTWIERDZONE"):
            print(f"  [{status}] {key}: {detail[:120]}")


if __name__ == "__main__":
    main()
