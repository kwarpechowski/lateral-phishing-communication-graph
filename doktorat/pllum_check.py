import os, re, json, time, glob, urllib.request, urllib.error, sys

KEY = open(os.path.expanduser("~/.secrets/nask-api-key")).read().strip()
URL = "https://api.ai.nask.pl/p/ezd-spinacz/dev/pllum-70b/v1/chat/completions"
OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "raport_jezykowy_pllum.md"
)

PROMPT = (
    "Jesteś doświadczonym redaktorem języka polskiego. Poniżej znajduje się fragment rozprawy doktorskiej "
    "(przed chwila usunięto z niego znaczniki LaTeX; mogą pozostać pojedyncze polecenia typu \\ref, \\emph, liczby zapisane jako $0{,}73$ — te POMIJAJ). "
    "Zadanie: znajdź BŁĘDY JĘZYKOWE I GRAMATYCZNE (gramatyka, ortografia, interpunkcja, odmiana, szyk, zgodność rodzajów/liczby, powtórzenia leksykalne w jednym zdaniu, kolokwializmy, błędy typograficzne). "
    "NIE oceniaj merytoryki, nie komentuj treści, nie przepisuj stylu, jeśli jest poprawny. "
    "Format odpowiedzi — lista pozycji, każda w formacie:\n"
    "FRAGMENT: <zacytuj dokładnie błędny fragment max 15 słów>\n"
    "BŁĄD: <rodzaj błędu>\n"
    "POPRAWKA: <poprawiona wersja>\n---\n"
    "Jeśli fragment nie zawiera żadnych błędów, odpowiedz dokładnie: BRAK BŁĘDÓW.\n\n"
    "TEKST:\n"
)


def strip_latex(t):
    t = re.sub(r"(?m)^%.*$", "", t)  # komentarze
    t = re.sub(r"\\(label|ref|cite[pt]?\*?|citealp|citet|eqref)\{[^}]*\}", "[odn]", t)
    t = re.sub(
        r"\\(chapter|section|subsection|subsubsection|paragraph)\*?\{([^}]*)\}",
        r"\2",
        t,
    )
    t = re.sub(r"\\(emph|textbf|texttt|textit|mbox|text)\{([^}]*)\}", r"\2", t)
    t = re.sub(r"\\begin\{[^}]*\}|\\end\{[^}]*\}", "", t)
    t = re.sub(
        r"\\(item|noindent|smallskip|medskip|bigskip|hline|centering|caption)\b", "", t
    )
    t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", "", t)
    t = t.replace("~", " ").replace("---", " — ").replace("--", "–")
    t = re.sub(r"\$\$?[^$]*\$\$?", "[liczba]", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def chunks(text, target_words=1200):
    paras = [p.strip() for p in text.split("\n\n") if len(p.strip().split()) > 3]
    out, cur = [], []
    n = 0
    for p in paras:
        w = len(p.split())
        if n + w > target_words and cur:
            out.append("\n\n".join(cur))
            cur, n = [], 0
        cur.append(p)
        n += w
    if cur:
        out.append("\n\n".join(cur))
    return out


def askpllum(text, retries=3):
    body = json.dumps(
        {
            "model": "pllum-70b",
            "messages": [{"role": "user", "content": PROMPT + text}],
            "max_tokens": 2048,
            "temperature": 0.1,
        }
    ).encode("utf8")
    for i in range(retries):
        try:
            req = urllib.request.Request(
                URL,
                data=body,
                headers={
                    "Authorization": "Bearer " + KEY,
                    "Content-Type": "application/json",
                },
            )
            return json.load(urllib.request.urlopen(req, timeout=300))["choices"][0][
                "message"
            ]["content"]
        except Exception as e:
            sys.stderr.write(f"retry {i + 1}: {e}\n")
            time.sleep(10)
    return f"[BŁĄD POŁĄCZENIA]"


files = sorted(
    glob.glob(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "rozdzial_*.tex")
    )
)
report = [
    "# Raport językowy rozprawy (PLLuM-70B, %s)" % time.strftime("%Y-%m-%d %H:%M"),
    "",
]
total_errors = 0
for f in files:
    name = os.path.basename(f)
    text = strip_latex(open(f, encoding="utf8").read())
    cs = chunks(text)
    report.append(f"## {name} ({len(cs)} fragmentów)")
    print(f"{name}: {len(cs)} chunków", flush=True)
    for i, c in enumerate(cs, 1):
        r = askpllum(c)
        has_err = "BRAK BŁĘDÓW" not in r and "[BŁĄD" not in r
        n_err = r.count("FRAGMENT:") if has_err else 0
        total_errors += n_err
        report.append(
            f"### {name} [{i}/{len(cs)}] — {'%d uwag' % n_err if has_err else 'brak błędów'}"
        )
        if has_err:
            report.append(r.strip())
        report.append("")
        print(f"  chunk {i}/{len(cs)}: {n_err} uwag", flush=True)
report.append(f"---\n**SUMA uwag: {total_errors}**")
open(OUT, "w", encoding="utf8").write("\n".join(report))
print("RAPORT:", OUT, "| uwag:", total_errors)
