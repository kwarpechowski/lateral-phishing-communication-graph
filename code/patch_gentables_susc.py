# -*- coding: utf-8 -*-
"""Patch gen_tables.py: replace susc() with the BJ1/M2 version (channel-filtered
rows + seniority-calibrated threshold, CI from per-seed)."""

import io

p = "analysis/gen_tables.py"
src = io.open(p, encoding="utf-8").read()
start = src.find("def susc():")
end = src.find("def _fmt3(")
assert start != -1 and end != -1 and start < end

BS = chr(92)  # backslash
NL = chr(10)  # newline
DQ = chr(34)  # double quote

hdr = (
    "    hdr = "
    + repr(BS)
    + ' + "multicolumn{4}{l}{" + '
    + repr(BS)
    + ' + "emph{%s}}" + '
    + repr(BS + BS)
)

body = '''def susc():
    """Tab. V (B): susceptibility z bootstrap CI z per-seed.
    BJ1/M2: wiersze z FILTREM KANALU (lateral = seniority:X|compromised),
    globalny prog + prog kalibrowany w grupie seniority; CI z per-seed."""
    rows = _load("exp_susceptibility.csv")
    ci = _ci("exp_susceptibility", ["group"], metric="recall_fpr1")
    by = {r["group"]: r for r in rows}
    lines = []

    def cell(k):
        r = by.get(k)
        if not r:
            return None
        c = ci.get((k,))
        rec = _fmt_pm(c) if c else _fmt(r["recall_fpr1"])
        return rec, _fmt(r["susc"])

HDRPLACEHOLDER
    lines.append(hdr % "By attack channel (global threshold)")
    for k, lab in [
        ("channel:bec_off", "External impersonation (cold BEC)"),
        ("channel:compromised", "Compromised account (lateral)"),
        ("overall", "Overall"),
    ]:
        c = cell(k)
        if c:
            lines.append(row_tpl % ("", lab, c[0], c[1]))

    lines.append(hdr % "Lateral channel by victim seniority (global threshold)")
    for sv, lab in [
        ("executive", "Executive"),
        ("senior", "Senior manager"),
        ("mid", "Mid-level"),
        ("junior", "Junior"),
    ]:
        c = cell("seniority:" + sv + "|compromised")
        if c:
            lines.append(row_tpl % ("", lab, c[0], c[1]))

    lines.append(hdr % "Seniority-calibrated threshold (both channels)")
    for sv, lab in [
        ("executive", "Executive"),
        ("senior", "Senior manager"),
        ("mid", "Mid-level"),
        ("junior", "Junior"),
    ]:
        c = cell("seniority:" + sv + "|per_group_thr")
        if c:
            lines.append(row_tpl % ("", lab, c[0], c[1]))

    (OUT / "tab_susc.tex").write_text(NL.join(lines), encoding="utf-8")
    print("ok: tab_susc.tex")


'''
body = body.replace("HDRPLACEHOLDER", hdr)
body = body.replace(
    "    lines = []\n",
    '    lines = []\n    row_tpl = " & %s & %s & %s " + ' + repr(BS + BS) + "\n",
    1,
)
src = src[:start] + body + src[end:]
io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("susc() rewritten OK")
