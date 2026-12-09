# -*- coding: utf-8 -*-
"""BJ2/M2: gen_tables — inv1 (AUC+CI, sens+CI, FP), fabrication (CI), topo (CI).
Format komorek: wartosc [lo, hi] (percentylowe CI po 20 seedach)."""

import io

p = "analysis/gen_tables.py"
src = io.open(p, encoding="utf-8").read()

# ---------- helper: per-seed loader + bootstrap ----------
helper = '''
# ===== BJ2/M2: bootstrap CI z plikow per-seed =====
import csv as _csv2
import numpy as _np
from collections import defaultdict as _dd


def _ps_ci(csv_name, key_cols, metric_col, key, seed=0, n=5000):
    """Percentylowe CI (bootstrap po seedach) dla jednej grupy metryki."""
    try:
        rows = list(_csv2.DictReader(open(RESULTS / csv_name, encoding="utf-8")))
    except OSError:
        return None
    vals = []
    for r in rows:
        try:
            if tuple(str(r[c]) for c in key_cols) == tuple(str(k) for k in key):
                vals.append(float(r[metric_col]))
        except (KeyError, ValueError):
            continue
    if not vals:
        return None
    rng = _np.random.default_rng(seed)
    v = _np.asarray(vals)
    boots = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return float(v.mean()), float(_np.percentile(boots, 2.5)), float(_np.percentile(boots, 97.5))


def _ci_cell(ci3, fmt="%.3f"):
    if not ci3:
        return "---"
    m, lo, hi = ci3
    return "$%s$ [$%s$, $%s$]" % (fmt % m, fmt % lo, fmt % hi)

'''
anchor = "def susc():"
src = src.replace(anchor, helper + anchor, 1)

# ---------- inv1: AUC [CI] + sens [CI] + FP ----------
start = src.find("def inv1():")
end = src.find("def topo():")
new_inv1 = '''def inv1():
    """Tab. 2 (B): cross-layer grid (exp_multiplex 'default'), BJ2/M2: AUC [CI],
    sens.@FPR1% [CI] (z per-seed), new-sender FP; mux = BEZ rytmu,
    mux_est = + rytm estymowany, mux_orc = kontrola wyroczni."""
    rows = _load("exp_multiplex.csv")
    by = {r["config"]: r for r in rows}
    r = by.get("default")
    if not r:
        return

    def auc(key):
        return _ci_cell(_ps_ci("exp_multiplex_perseed.csv", ["config", "metric"],
                               "value", ("default", key)))

    def r1(key):
        c = _ps_ci("exp_multiplex_perseed.csv", ["config", "metric"],
                   "value", ("default", key), seed=1)
        if not c:
            return "---"
        m, lo, hi = c
        return "$%.2f$" % m

    def fp(key):
        return "%.0f\\\\%%" % (float(r[key]) * 100)

    lines = [
        "Contacts only & " + auc("contact_auc") + " & " + r1("contact_r1") + " & " + fp("fp_newsender_contact") + " " + "\\\\",
        "Multiplex (no rhythm) & " + auc("mux_auc") + " & " + r1("mux_r1") + " & " + fp("fp_newsender_mux") + " " + "\\\\",
        "Multiplex $+$ rhythm (estimated) & " + auc("mux_est_auc") + " & " + r1("mux_est_r1") + " & " + fp("fp_newsender_mux_est") + " " + "\\\\",
        "Multiplex $+$ rhythm (oracle control) & " + auc("mux_orc_auc") + " & " + r1("mux_orc_r1") + " & " + fp("fp_newsender_mux_orc") + " " + "\\\\",
        "Multiplex (shuffled) & " + auc("shuf_auc") + " & --- & --- " + "\\\\",
    ]
    (OUT / "tab_inv1.tex").write_text("\\n".join(lines), encoding="utf-8")
    print("ok: tab_inv1.tex (z CI)")


'''
src = src[:start] + new_inv1 + src[end:]

# ---------- fabrication: CI dla kolumny mux ----------
start = src.find("def fabrication():")
end = (
    src.find("def enronsplit():")
    if src.find("def enronsplit():") > start
    else src.find("def inv1():")
)
# zachowaj dotychczasowa strukture, dodaj [CI] do mux
old_fab = src[start:end]
if "_ci_cell" not in old_fab:
    new_fab = old_fab.replace(
        """        lines.append(
            f"{cfg.replace('fab', '').replace('default', '0')}\\\\% & "
            f"{_fmt(r['mux_auc'])} & {_fmt(r['shuf_auc'])} & "
            f"{_fmt(r['contact_auc'])} & "
            f"{_fmt(float(r['fp_newsender_contact']) * 100)} & "
            f"{_fmt(float(r['fp_newsender_mux']) * 100)} \\\\\\\\"
        )""",
        """        cfgp = cfg.replace('fab', '').replace('default', '0')
        ci = _ps_ci("exp_multiplex_perseed.csv", ["config", "metric"], "value", (cfg, "mux_auc"))
        mux_cell = _ci_cell(ci) if ci else _fmt(r['mux_auc'])
        lines.append(
            cfgp + "\\\\% & " + mux_cell + " & " + _fmt(r['shuf_auc']) + " & "
            + _fmt(r['contact_auc']) + " & "
            + _fmt(float(r['fp_newsender_contact']) * 100) + " & "
            + _fmt(float(r['fp_newsender_mux']) * 100) + " " + "\\\\\\\\"
        )""",
    )
    src = src[:start] + new_fab + src[end:]

# ---------- topo: CI dla indep. contrib + contact AUC ----------
start = src.find("def topo():")
end = src.find("NL = chr(10)") if src.find("NL = chr(10)") > start else start + 900
old_topo = src[start:end]
if "_ci_cell" not in old_topo:
    new_topo = old_topo.replace(
        """        lines.append(
            f"{lab} & {_fmt(r['jaccard_struct'])} & {_fmt(r['loo_struct'])} & "
            f"{_fmt(r['contact_auc'])} \\\\\\\\"
        )""",
        """        loo_ci = _ps_ci("exp_topology_perseed.csv", ["rho"], "loo_struct", (r["rho"],))
        ca_ci = _ps_ci("exp_topology_perseed.csv", ["rho"], "contact_auc", (r["rho"],))
        lines.append(
            f"{lab} & {_fmt(r['jaccard_struct'])} & " + _ci_cell(loo_ci) + " & " + _ci_cell(ca_ci) + " " + "\\\\\\\\"
        )""",
    )
    src = src[:start] + new_topo + src[end:]

io.open(p, "w", encoding="utf-8", newline="\n").write(src)
print("gen_tables: inv1/fabrication/topo z CI")
