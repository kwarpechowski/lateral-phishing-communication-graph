# -*- coding: utf-8 -*-
"""Patch gen_tables.py: susc() -> wersja cross-fit (BJ2/M1)."""

import io

p = "analysis/gen_tables.py"
src = io.open(p, encoding="utf-8").read()
start = src.find("def susc():")
end = src.find("def _fmt3(")
assert start != -1 and end != -1 and start < end

BS = chr(92)
NL = chr(10)

body = (
    '''def susc():
    """Tab. 7 (B): podatnosc CROSS-FIT (BJ2/M1) z results/exp_susceptibility_cf_agg.csv.
    Trzy bloki dla kanalu lateral + wiersze kanalow; format wartosc [lo, hi]
    (percentylowe CI po seedach); kolumna realized FPR dla progu globalnego."""
    import csv as _csv
    rows = list(_csv.DictReader(open(RESULTS / "exp_susceptibility_cf_agg.csv", encoding="utf-8")))
    by = {(r["group"], r["channel"]): r for r in rows if not r["group"].startswith("HOLM")}

    def cell(key):
        r = by.get(key)
        if not r or r["recall_mean"] == "":
            return "--- & ---"
        rec = float(r["recall_mean"])
        lo, hi = float(r["ci_lo"]), float(r["ci_hi"])
        return "$%.3f$ [$%.3f$, $%.3f$] & $%.2f$" % (rec, lo, hi, 1.0 - rec)

    def fprcell(key):
        r = by.get(key)
        if not r or r["recall_mean"] == "":
            return "---"
        return "$%.4f$" % float(r["fpr_mean"])

    HDR = '''
    + repr(BS)
    + """ + "multicolumn{3}{l}{" + """
    + repr(BS)
    + """ + "emph{%s}}" + """
    + repr(BS + BS)
    + """
    lines = []
    lines.append(HDR % "Global threshold: channels")
    lines.append(" & External impersonation (cold BEC) & " + cell(("overall", "bec_off")) + " " + """
    + repr(BS + BS)
    + """)
    lines.append(" & Lateral, overall & " + cell(("overall", "compromised")) + " " + """
    + repr(BS + BS)
    + """)
    lines.append(HDR % "Global threshold: lateral by seniority")
    for sv, lab in [("executive", "Executive"), ("senior", "Senior manager"), ("mid", "Mid-level"), ("junior", "Junior")]:
        k = ("seniority:" + sv, "compromised")
        lines.append(" & " + lab + " & " + cell(k) + " & " + fprcell(k) + " " + """
    + repr(BS + BS)
    + """)
    lines.append(HDR % "Per-group threshold (1%% in each seniority group): lateral")
    for sv, lab in [("executive", "Executive"), ("senior", "Senior manager"), ("mid", "Mid-level"), ("junior", "Junior")]:
        k = ("seniority:" + sv + "|per_group_thr", "compromised")
        lines.append(" & " + lab + " & " + cell(k) + " & $0.0100$ " + """
    + repr(BS + BS)
    + """)
    (OUT / "tab_susc.tex").write_text(NL.join(lines), encoding="utf-8")
    print("ok: tab_susc.tex (cross-fit)")


"""
)
body = body.replace("NL.join", repr("")[0:0] + "NL.join")
src = src[:start] + body + src[end:]
# definicje BS/NL na poziomie modulu (przed susc), jesli ich nie ma
if "NL = chr(10)" not in src:
    src = src.replace("def susc():", "NL = chr(10)\n\n\ndef susc():", 1)
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("susc() cross-fit OK")
