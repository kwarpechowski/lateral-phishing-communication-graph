"""Ch. 25: numbers in the text come from result files, never from memory.
A results CSV becomes LaTeX macros; a checker then scans the manuscript for literal
numbers that do not match any macro value (a common source of stale numbers)."""
import csv
import io
import re

RESULTS = """detector,regime,auc,sens1
volumetric,stealth_k1,0.49,0.000
context,stealth_k1,0.61,0.04
temporal,stealth_k1,0.52,0.05
"""
MANUSCRIPT = r"""At $K=1$ the volumetric detector reaches AUC \VolumetricStealthKOneAuc{}, while the
context detector keeps \ContextStealthKOneAuc{}. The temporal model stays at 0.53."""


def macro(*parts):
    names = {"1": "One", "2": "Two"}
    out = ""
    for p in parts:
        for w in re.split(r"[_\W]+", p):
            w = "".join(names.get(c, c) for c in w)
            out += w[:1].upper() + w[1:]
    return out


macros = {}
for r in csv.DictReader(io.StringIO(RESULTS)):
    macros[macro(r["detector"], r["regime"], "auc")] = r["auc"]
    macros[macro(r["detector"], r["regime"], "sens")] = r["sens1"]
tex = "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items())
print(tex)
literal = re.findall(r"(?<![\\\w])0\.\d+", MANUSCRIPT)
known = set(macros.values())
for x in literal:
    print(f"literal number {x} in text: {'matches a result' if x in known else 'NOT FOUND in results -- stale or typed by hand?'}")
