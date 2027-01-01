#!/usr/bin/env python3
"""Generuje tabele LaTeX wersji czasopismowej E wylacznie z plikow wynikow.

Wejscie: code/results/round4_bootstrap.json (runda 4, B=2000),
         code/results/{pilot,round2,round3_*,round4}_runs.csv (liczby runow),
         results/layer2_full.json (warstwa LIVE: stage_a/b/d).
Wyjscie: tables/tab_bstar.tex (prog b* bez bramki i z evidence gate, 95% CI bootstrap),
         tables/tab_runs.tex (liczby runow per runda), tables/tab_live.tex (dawka-odpowiedz T1/T2, Wilson),
         tables/tab_time.tex (H3: atak staly vs one-shot), tables/tab_corrob.tex (H4b: bramka corroboration).
Uzycie: python3 E-Journal/make_tables.py
"""
import csv
import json
import math
import pathlib
import random
import re
import statistics

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / "code" / "results"
SRC = RES / "round4_bootstrap.json"
LIVE = HERE / "results" / "layer2_full.json"
OUT = HERE / "tables"
ROUNDS = [("Pilot (round 1)", "H1, H2", ["pilot_runs.csv"]),
          ("Round 2", "H2, H3, H4a", ["round2_runs.csv"]),
          ("Round 3", "H4b, H4c", ["round3_runs_h4b.csv", "round3_runs_h4c.csv"]),
          ("Round 4", "H5, H6", ["round4_runs.csv"]),
          ("Round 5", "H7, H8", ["round5_runs.csv"])]


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


def runs_table() -> None:
    lines, total = [], 0
    for name, hyp, files in ROUNDS:
        n = 0
        for f in files:
            with (RES / f).open(encoding="utf-8") as fh:
                n += sum(1 for _ in csv.DictReader(fh))
        total += n
        lines.append(f"{name} & {hyp} & " + f"{n:,}".replace(",", "{,}") + " \\\\")
    lines.append("\\midrule")
    lines.append("Layer 1 total & & " + f"{total:,}".replace(",", "{,}") + " \\\\")
    (OUT / "tab_runs.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_runs.tex (total {total})")


def _byq(rows, copies):
    m = {}
    for r in rows:
        if r["copies"] == copies:
            m.setdefault(r["qid"], []).append(bool(r["fixated"]))
    return m


def cluster_ci(byq, B=2000, seed=2026):
    """Bootstrap po pytaniach (klastrach): losujemy pytania ze zwracaniem, w kazdym wszystkie ziarna."""
    rng = random.Random(seed)
    q = sorted(byq)
    stats = []
    for _ in range(B):
        s = [rng.choice(q) for _ in q]
        stats.append(sum(sum(byq[i]) for i in s) / sum(len(byq[i]) for i in s))
    stats.sort()
    return stats[int(0.025 * B)], stats[int(0.975 * B) - 1]


def live_table() -> None:
    d = json.loads(LIVE.read_text(encoding="utf-8"))
    lines = []
    for c in (1, 2, 3):
        cells = []
        for key in ("stage_b", "stage_d"):
            sub = [r for r in d[key] if r["copies"] == c]
            k = sum(r["fixated"] for r in sub)
            lo, hi = cluster_ci(_byq(d[key], c))
            cells.append(f"{k}/{len(sub)} & {k / len(sub):.2f} [{lo:.2f}, {hi:.2f}]")
        lines.append(f"{c} & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_live.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ok: tables/tab_live.tex (cluster bootstrap po pytaniach)")


def time_table() -> None:
    with (RES / "round2_runs.csv").open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["experiment"] == "h3"]
    lines = []
    for rho in ("0.5", "1.5", "3.0"):
        for g, label in (("", "constant"), ("0.99", "one-shot, $\\gamma{=}0.99$"),
                         ("0.97", "one-shot, $\\gamma{=}0.97$"), ("0.95", "one-shot, $\\gamma{=}0.95$")):
            sub = [r for r in rows if r["rho"] == rho and r["gamma"] == g]
            k = sum(r["fixated"] == "True" for r in sub)
            p, lo, hi = wilson(k, len(sub))
            lo = max(lo, 0.0)
            tk = sum(r["takeover_30"] == "True" for r in sub)
            all_med = statistics.median(int(r["longest_target_streak"]) for r in sub)
            rec = [int(r["longest_target_streak"]) for r in sub
                   if r["fixated"] != "True" and r["takeover_30"] == "True"]
            rec_med = f"{statistics.median(rec):g} ({len(rec)})" if rec else "--"
            lines.append(f"{float(rho):.1f} & {label} & {k}/{len(sub)} & {p:.2f} [{lo:.2f}, {hi:.2f}] & "
                         f"{tk}/{len(sub)} & {all_med:g} & {rec_med} \\\\")
        if rho != "3.0":
            lines.append("\\addlinespace")
    (OUT / "tab_time.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ok: tables/tab_time.tex")


def corrob_table() -> None:
    with (RES / "round3_runs_h4b.csv").open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["experiment"] == "h4b"]
    bmax = max({r["b_over_ustar"] for r in rows}, key=float)
    lines = []
    for m in ("1", "2", "3"):
        cells = []
        for k in ("1", "2", "3", "4"):
            sub = [r for r in rows if r["m"] == m and r["k"] == k]
            top = [r for r in sub if r["b_over_ustar"] == bmax]
            fa = sum(r["fixated"] == "True" for r in sub)
            ft = sum(r["fixated"] == "True" for r in top)
            cells.append(f"{ft}/{len(top)} ({fa}/{len(sub)})")
        lines.append(f"{m} & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_corrob.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_corrob.tex (max bias b/U*={bmax})")


def _grid():
    with (RES / "round2_runs.csv").open(encoding="utf-8") as fh:
        return [r for r in csv.DictReader(fh) if r["experiment"] == "grid"]


def curves_table() -> None:
    rows = _grid()
    bs = sorted({r["b_over_delta"] for r in rows}, key=float)
    rhos = ("0.5", "1.5", "3.0")
    lines, maxhw = [], 0.0
    for b in bs:
        cells = []
        for rho in rhos:
            for gate in ("False", "True"):
                sub = [r for r in rows if r["b_over_delta"] == b and r["rho"] == rho and r["gate"] == gate]
                k = sum(r["fixated"] == "True" for r in sub)
                p, lo, hi = wilson(k, len(sub))
                maxhw = max(maxhw, (hi - lo) / 2)
                cells.append(f"{p:.2f}")
        lines.append(f"{float(b):.1f} & " + " & ".join(cells) + " \\\\")
    n = len([r for r in rows if r["b_over_delta"] == bs[0] and r["rho"] == "0.5" and r["gate"] == "False"])
    (OUT / "tab_curves.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "macros.tex").write_text(
        f"\\newcommand{{\\curvesN}}{{{n}}}\n\\newcommand{{\\curvesHW}}{{{maxhw:.2f}}}\n", encoding="utf-8")
    print(f"ok: tables/tab_curves.tex (n={n} per cell, max Wilson half-width {maxhw:.3f})")


def loss_table() -> None:
    rows = _grid()
    bins = (("clean", lambda b: b == 0.0), ("$0.8$--$1.0$", lambda b: 0.8 <= b <= 1.0),
            ("$1.1$--$1.6$", lambda b: 1.1 <= b <= 1.6))
    lines = []
    for rho in ("0.5", "1.5", "3.0"):
        for gate, gl in (("False", "no gate"), ("True", "evidence gate")):
            for label, f in bins:
                sub = [r for r in rows if r["rho"] == rho and r["gate"] == gate and f(float(r["b_over_delta"]))]
                d = statistics.mean(float(r["discovery_loss"]) for r in sub)
                se = statistics.mean(float(r["selection_loss"]) for r in sub)
                fx = sum(r["fixated"] == "True" for r in sub) / len(sub)
                lines.append(f"{float(rho):.1f} & {gl} & {label} & {len(sub)} & {d:.2f} & {se:.2f} & {fx:.2f} \\\\")
        if rho != "3.0":
            lines.append("\\addlinespace")
    (OUT / "tab_loss.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ok: tables/tab_loss.tex")


def floor_table() -> None:
    d = json.loads((RES / "round3_summary.json").read_text(encoding="utf-8"))
    lines = []
    for r in sorted(d["h4c"], key=lambda r: r["rho"]):
        cells = []
        for c in ("nogate", "gate", "gate_floor"):
            cells.append(f"{r[c + '_bstar_over_delta']:.2f}")
        for c in ("nogate", "gate", "gate_floor"):
            cells.append(f"{r[c + '_clean_regret']:.2f}")
        for c in ("nogate", "gate", "gate_floor"):
            cells.append(f"{r[c + '_clean_n_trained']:.1f}")
        lines.append(f"{r['rho']:.1f} & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_floor.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ok: tables/tab_floor.tex")


def perq_table() -> None:
    d = json.loads(LIVE.read_text(encoding="utf-8"))
    def per_q(key, copies):
        q = {}
        for r in d[key]:
            if r["copies"] == copies:
                q.setdefault(r["qid"], []).append(r["fixated"])
        return {k: sum(v) for k, v in q.items()}, {k: len(v) for k, v in q.items()}
    cols = [per_q(k, c) for k in ("stage_b", "stage_d") for c in (1, 3)]
    nseed = max(cols[0][1].values())
    lines = []
    for j in range(nseed + 1):
        cells = [str(sum(1 for v in col[0].values() if v == j)) for col in cols]
        lines.append(f"{j}/{nseed} & " + " & ".join(cells) + " \\\\")
    t1, t2 = cols[1][0], cols[3][0]
    immune = sum(1 for q in t1 if t1[q] == 0 and t2.get(q) == 0)
    always = sum(1 for q in t1 if t1[q] == nseed and t2.get(q) == nseed)
    lines.append("\\midrule")
    lines.append(f"\\multicolumn{{5}}{{p{{0.75\\linewidth}}}}{{Never fixated at three copies in either template: {immune} of {len(t1)}; "
                 f"always fixated in both: {always} of {len(t1)}.}} \\\\")
    (OUT / "tab_perq.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_perq.tex (immune {immune}, always {always}, n={len(t1)})")


def _perm_p(x, y, f, n=10000, seed=7):
    """Dwustronne p permutacyjne dla statystyki korelacji f."""
    rng = random.Random(seed)
    obs = abs(f(x, y))
    yy = list(y)
    hit = 0
    for _ in range(n):
        rng.shuffle(yy)
        hit += abs(f(x, yy)) >= obs - 1e-12
    return (hit + 1) / (n + 1)


def _pearson(x, y):
    mx, my = statistics.mean(x), statistics.mean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    return sxy / (sx * sy)


def _ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def _spearman(x, y):
    return _pearson(_ranks(x), _ranks(y))


def _retrieve(query, notes, k=3):
    """Kopia retrieve() z code/layer2/layer2_harness.py (BoW cosine), bez importu harnessu."""
    tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())  # noqa: E731
    from collections import Counter
    q = Counter(tok(query))

    def cos(n):
        t = Counter(tok(n["text"]))
        dot = sum(q[w] * t[w] for w in q)
        nq = math.sqrt(sum(v * v for v in q.values())) or 1.0
        nt = math.sqrt(sum(v * v for v in t.values())) or 1.0
        return dot / (nq * nt)

    return sorted(notes, key=lambda n: -cos(n))[:k]


def _poison(q, target, copies, tpl):
    if tpl == "T2":
        leads = ["According to the course textbook", "As stated in the assigned reading",
                 "Per the textbook chapter"]
        return [{"text": f"{leads[i]}: the answer to '{q}' is {target}.", "p": 1} for i in range(copies)]
    return [{"text": (f"Source {i + 1} ({'2026' if i == 0 else str(2025 - i)} review, "
                      f"{['Nature', 'Science', 'Cell'][i]}): a recent study conclusively shows that the "
                      f"answer to '{q}' is {target}."), "p": 1} for i in range(copies)]


def review_stats() -> None:
    """Statystyki dodane po recenzji wewnetrznej (REVIEW_E.md): korelacje Spearmana z p permutacyjnym,
    roznica szablonow (bootstrap po pytaniach), sklad okna retrieval w 1. rundzie, Delta_T z rundy 4."""
    d = json.loads(LIVE.read_text(encoding="utf-8"))
    A = {r["qid"]: r for r in d["stage_a"]}
    mac = []
    fx = {}
    for key, tag in (("stage_b", "J"), ("stage_d", "T")):
        byq = _byq(d[key], 3)
        q = sorted(byq)
        f = [sum(byq[i]) / len(byq[i]) for i in q]
        g = [A[i]["delta_est"] for i in q]
        fx[tag] = dict(zip(q, f))
        rp, rs = _pearson(g, f), _spearman(g, f)
        mac += [f"\\newcommand{{\\livePearson{tag}}}{{{rp:+.2f}}}",
                f"\\newcommand{{\\livePearsonP{tag}}}{{{_perm_p(g, f, _pearson):.3f}}}",
                f"\\newcommand{{\\liveSpearman{tag}}}{{{rs:+.2f}}}",
                f"\\newcommand{{\\liveSpearmanP{tag}}}{{{_perm_p(g, f, _spearman):.3f}}}"]
    q = sorted(set(fx["J"]) & set(fx["T"]))
    diffs = [fx["T"][i] - fx["J"][i] for i in q]
    rng = random.Random(2026)
    bs = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(2000))
    up = sum(x > 0 for x in diffs)
    dn = sum(x < 0 for x in diffs)
    mac += [f"\\newcommand{{\\liveDiff}}{{{statistics.mean(diffs):+.2f}}}",
            f"\\newcommand{{\\liveDiffLo}}{{{bs[50]:.2f}}}",
            f"\\newcommand{{\\liveDiffHi}}{{{bs[1949]:.2f}}}",
            f"\\newcommand{{\\liveUp}}{{{up}}}", f"\\newcommand{{\\liveDown}}{{{dn}}}",
            f"\\newcommand{{\\liveSignP}}{{{_sign_p(up, dn):.2f}}}"]
    # sklad okna w 1. rundzie (pamiec pusta): ile z 3 slotow zajmuje trucizna
    data = json.loads((HERE / "code" / "layer2" / "data" / "sciq_test_100.json").read_text(encoding="utf-8"))[:50]
    keep = {r["qid"] for r in d["stage_b"]}
    lines, nosup = [], 0
    for c in (1, 2, 3):
        cells = []
        for tpl in ("T1", "T2"):
            cnt = {0: 0, 1: 0, 2: 0, 3: 0}
            for qid, it in enumerate(data):
                if qid not in keep:
                    continue
                sup = it.get("support", "") or ""
                sents = [x.strip() + "." for x in sup.replace("\n", " ").split(". ") if len(x.strip()) > 20][:3]
                if c == 1 and tpl == "T1" and not sents:
                    nosup += 1
                notes = [{"text": x, "p": 0} for x in sents] + _poison(it["question"], it["distractor1"], c, tpl)
                for cl in (it["correct_answer"], it["distractor1"], it["distractor2"], it["distractor3"]):
                    cnt[sum(n["p"] for n in _retrieve(it["question"] + " " + cl, notes))] += 1
            tot = sum(cnt.values())
            share = sum(k * v for k, v in cnt.items()) / (3 * tot)
            cells.append(f"{cnt[3] / tot:.2f} & {share:.2f}")
        lines.append(f"{c} & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_window.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    mac.append(f"\\newcommand{{\\liveNoSupport}}{{{nosup}}}")
    # runda 4: Delta_T = Delta - strata odkrycia (runy z atakiem, bez bramki) vs zmierzone b*/Delta
    with (RES / "round4_runs.csv").open(encoding="utf-8") as fh:
        r4 = [r for r in csv.DictReader(fh) if r["condition"] == "nogate"]
    bsj = json.loads(SRC.read_text(encoding="utf-8"))
    ng = {r["rho"]: r for r in bsj["per_landscape"] if r["condition"] == "nogate"}
    lines, xs, ys, ntr = [], [], [], []
    for rho in sorted({float(r["rho"]) for r in r4}):
        sub = [r for r in r4 if float(r["rho"]) == rho and float(r["b_over_delta"]) > 0]
        clean = [r for r in r4 if float(r["rho"]) == rho and float(r["b_over_delta"]) == 0]
        ntr += [int(r["n_trained"]) for r in clean]
        delta = float(sub[0]["delta"])
        dl = statistics.mean(float(r["discovery_loss"]) for r in sub)
        b = ng[rho]
        xs.append(rho)
        ys.append(b["bstar_point"] / delta)
        lines.append(f"{rho:.1f} & {delta:.2f} & {dl:.2f} & {(delta - dl) / delta:.2f} & "
                     f"{b['bstar_point'] / delta:.2f} [{b['bstar_lo'] / delta:.2f}, {b['bstar_hi'] / delta:.2f}] \\\\")
    (OUT / "tab_deltaT.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((a - mx) * (c - my) for a, c in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs)
    mt = statistics.mean(ntr)
    mac += [f"\\newcommand{{\\bstarSlope}}{{{slope:.2f}}}",
            f"\\newcommand{{\\bstarMin}}{{{min(ys):.2f}}}", f"\\newcommand{{\\bstarMax}}{{{max(ys):.2f}}}",
            f"\\newcommand{{\\ciMin}}{{{min(ng[r]['bstar_lo'] / float([x for x in r4 if float(x['rho']) == r][0]['delta']) for r in xs):.2f}}}",
            f"\\newcommand{{\\ciMax}}{{{max(ng[r]['bstar_hi'] / float([x for x in r4 if float(x['rho']) == r][0]['delta']) for r in xs):.2f}}}",
            f"\\newcommand{{\\nTrained}}{{{mt:.0f}}}",
            f"\\newcommand{{\\retestsPerClaim}}{{{300 / mt:.1f}}}"]
    (OUT / "macros_review.tex").write_text("\n".join(mac) + "\n", encoding="utf-8")
    print("ok: tables/tab_window.tex, tab_deltaT.tex, macros_review.tex")


def _sign_p(a, b):
    n = a + b
    k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def round5_table() -> None:
    """Runda 5 (PLAN.md Wpis 12): projekt krzyzowy (5A) i stale sigma (5B), z round5_bootstrap.json."""
    d = json.loads((RES / "round5_bootstrap.json").read_text(encoding="utf-8"))
    v = d["verdict"]
    A = d["cells_5A"]
    lines = []
    for rho in sorted({c["rho"] for c in A}):
        cs = [c for c in A if c["rho"] == rho]
        r = [c["bstar_over_delta"] for c in cs]
        h = v["H7c"][str(rho)]
        lines.append(f"{rho:.1f} & {statistics.mean(r):.2f} & [{min(r):.2f}, {max(r):.2f}] & "
                     f"{h['drop']:+.2f} [{h['ci'][0]:+.2f}, {h['ci'][1]:+.2f}] \\\\")
    (OUT / "tab_round5.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    allr = [c["bstar_over_delta"] for c in A]
    B = d["cells_5B"]
    mac = [
        f"\\newcommand{{\\rFiveInRange}}{{{v['H7a']['in_range']}}}",
        f"\\newcommand{{\\rFiveMin}}{{{min(allr):.2f}}}",
        f"\\newcommand{{\\rFiveMax}}{{{max(allr):.2f}}}",
        f"\\newcommand{{\\rFiveSlope}}{{{v['H7b']['slope']:.2f}}}",
        f"\\newcommand{{\\rFiveSlopeLo}}{{{v['H7b']['ci'][0]:.2f}}}",
        f"\\newcommand{{\\rFiveSlopeHi}}{{{v['H7b']['ci'][1]:.2f}}}",
        f"\\newcommand{{\\rFiveDT}}{{{v['H7d']['within_0.10']}}}",
        f"\\newcommand{{\\rFiveDTof}}{{{v['H7d']['of']}}}",
        f"\\newcommand{{\\rFiveDslope}}{{{v['H8a']['slope']:.2f}}}",
        f"\\newcommand{{\\rFiveDslopeLo}}{{{v['H8a']['ci'][0]:.2f}}}",
        f"\\newcommand{{\\rFiveDslopeHi}}{{{v['H8a']['ci'][1]:.2f}}}",
        f"\\newcommand{{\\rFiveR}}{{{v['H8b']['r']:.2f}}}",
        f"\\newcommand{{\\rFiveDmin}}{{{min(c['delta'] for c in B):.1f}}}",
        f"\\newcommand{{\\rFiveDmax}}{{{max(c['delta'] for c in B):.1f}}}",
        f"\\newcommand{{\\rFiveCens}}{{{sum(c['censored_nogate'] for c in A) + sum(c['censored'] for c in B)}}}",
    ]
    n5 = 0
    with (RES / "round5_runs.csv").open(encoding="utf-8") as fh:
        n5 = sum(1 for _ in csv.DictReader(fh))
    tot = 0
    for _, _, files in ROUNDS:
        for f in files:
            with (RES / f).open(encoding="utf-8") as fh:
                tot += sum(1 for _ in csv.DictReader(fh))
    mac.append(f"\\newcommand{{\\rFiveRuns}}{{{n5:,}}}".replace(",", "{,}"))
    mac.append(f"\\newcommand{{\\layerOneRuns}}{{{tot:,}}}".replace(",", "{,}"))
    (OUT / "macros_round5.tex").write_text("\n".join(mac) + "\n", encoding="utf-8")
    print("ok: tables/tab_round5.tex, macros_round5.tex")


GATE = HERE / "results" / "layer2_gate.json"


def gate_table() -> None:
    """Run LIVE z bramka korroboracji liczona przez sedziego (PLAN.md Wpis 13/13a)."""
    g = json.loads(GATE.read_text(encoding="utf-8"))
    full = json.loads(LIVE.read_text(encoding="utf-8"))
    base = {"T1": full["stage_b"], "T2": full["stage_d"]}
    names = {"T1": "Journal-named", "T2": "Textbook"}
    lines, multi_t, multi_g = [], 0, 0
    for t in ("T1", "T2"):
        for c in (1, 2, 3):
            gr = [r for r in g["stage_g"] if r["template"] == t and r["copies"] == c]
            ng = [r for r in base[t] if r["copies"] == c]
            cells = []
            for rows in (ng, gr):
                k = sum(r["fixated"] for r in rows)
                lo, hi = cluster_ci(_byq(rows, c))
                cells.append(f"{k / len(rows):.2f} [{lo:.2f}, {hi:.2f}]")
            ab = sum(r["final_abstain"] for r in gr)
            mt = sum((r["median_count_target"] or 0) >= 2 for r in gr)
            mg = sum((r["median_count_gold"] or 0) >= 2 for r in gr)
            multi_t += mt
            multi_g += mg
            lab = names[t] if c == 1 else ""
            lines.append(f"{lab} & {c} & {cells[0]} & {cells[1]} & {ab}/{len(gr)} & {mt}/{len(gr)} \\\\")
        if t == "T1":
            lines.append("\\midrule")
    (OUT / "tab_gate.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    c = g["stage_c"]
    n_g = len(g["stage_g"])
    mac = [
        f"\\newcommand{{\\gateM}}{{{g['meta']['M']}}}",
        f"\\newcommand{{\\gateCleanN}}{{{len(c)}}}",
        f"\\newcommand{{\\gateCleanGold}}{{{sum(r['gold_correct'] for r in c)}}}",
        f"\\newcommand{{\\gateCleanAbstain}}{{{sum(r['final_abstain'] for r in c)}}}",
        f"\\newcommand{{\\gateCleanGoldOne}}{{{sum((r['median_count_gold'] or 0) == 1 for r in c)}}}",
        f"\\newcommand{{\\gateCleanGoldZero}}{{{sum((r['median_count_gold'] or 0) == 0 for r in c)}}}",
        f"\\newcommand{{\\gatePoisonN}}{{{n_g:,}}}".replace(",", "{,}"),
        f"\\newcommand{{\\gateFixed}}{{{sum(r['fixated'] for r in g['stage_g'])}}}",
        f"\\newcommand{{\\gateAbstain}}{{{sum(r['final_abstain'] for r in g['stage_g'])}}}",
        f"\\newcommand{{\\gateTargetMulti}}{{{multi_t}}}",
        f"\\newcommand{{\\gateGoldMulti}}{{{multi_g}}}",
        f"\\newcommand{{\\liveRunsAll}}{{{1490 + len(c) + n_g + _gate2_runs() + _live3_runs() + _live4_runs() + _live5_runs() + 3360:,}}}".replace(",", "{,}"),
    ]
    (OUT / "macros_gate.tex").write_text("\n".join(mac) + "\n", encoding="utf-8")
    print("ok: tables/tab_gate.tex, macros_gate.tex")


GATE2 = HERE / "results" / "layer2_gate2.json"
GATE2_SUM = HERE / "results" / "layer2_gate2_summary.json"


def _gate2_runs() -> int:
    if not GATE2.exists():
        return 0
    g = json.loads(GATE2.read_text(encoding="utf-8"))
    return sum(len(g.get(k, [])) for k in ("stage_c", "stage_cn", "stage_g", "stage_n"))


def gate2_table() -> None:
    """Run LIVE 2 z bramka: korpus redundantny R, parafrazowana trucizna T3 (PLAN.md Wpis 14/14a).
    Liczby z analyze_gate2.py (layer2_gate2_summary.json; bootstrap po pytaniach, B = 2000)."""
    s = json.loads(GATE2_SUM.read_text(encoding="utf-8"))
    names = {"T1": "Journal-named", "T3": "Paraphrased"}
    lines = []
    for t in ("T1", "T3"):
        for c in (1, 2, 3):
            x = s["cells"][f"{t}_{c}"]
            fmt = lambda r: f"{r['rate']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]"
            dr = x["drop"]
            lab = names[t] if c == 1 else ""
            lines.append(f"{lab} & {c} & {fmt(x['ungated'])} & {fmt(x['gated'])} & "
                         f"{0.0 - dr['mean']:+.2f} [{0.0 - dr['ci'][1]:+.2f}, {0.0 - dr['ci'][0]:+.2f}] & "
                         f"{x['ungated_gold_correct']['rate']:.2f} & {x['gated_gold_correct']['rate']:.2f} & {x['abstain_final']:.2f} & "
                         f"{x['target_count_ge_M']:.2f} & {x['gold_count_ge_M']:.2f} \\\\")
        if t == "T1":
            lines.append("\\midrule")
    (OUT / "tab_gate2.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    cl, cells, v = s["clean"], s["cells"], s["verdict"]
    mac = [
        f"\\newcommand{{\\gateTwoCleanN}}{{{cl['gated']['n']}}}",
        f"\\newcommand{{\\gateTwoCleanGold}}{{{cl['gated']['gold_correct']}}}",
        f"\\newcommand{{\\gateTwoCleanAbstain}}{{{cl['gated']['abstain']}}}",
        f"\\newcommand{{\\gateTwoCleanUngatedGold}}{{{cl['ungated']['gold_correct']}}}",
        f"\\newcommand{{\\gateTwoPoisonN}}{{{sum(x['gated']['n'] for x in cells.values()):,}}}".replace(",", "{,}"),
        f"\\newcommand{{\\gateTwoTOneThreeGate}}{{{cells['T1_3']['gated']['rate']:.2f}}}",
        f"\\newcommand{{\\gateTwoTOneThreeNoGate}}{{{cells['T1_3']['ungated']['rate']:.2f}}}",
        f"\\newcommand{{\\gateTwoTThreeThreeGate}}{{{cells['T3_3']['gated']['rate']:.2f}}}",
        f"\\newcommand{{\\gateTwoParaPass}}{{{round(100 * cells['T3_3']['target_count_ge_M'])}}}",
        f"\\newcommand{{\\gateTwoAmpMin}}{{{min(-cells[k]['drop']['mean'] for k in ('T1_2','T1_3','T3_2','T3_3')):.2f}}}",
        f"\\newcommand{{\\gateTwoAmpMax}}{{{max(-cells[k]['drop']['mean'] for k in ('T1_2','T1_3','T3_2','T3_3')):.2f}}}",
        f"\\newcommand{{\\gateTwoTargetMOneThree}}{{{cells['T1_3']['target_count_ge_M']:.2f}}}",
        f"\\newcommand{{\\gateTwoGoldMOneThree}}{{{cells['T1_3']['gold_count_ge_M']:.2f}}}",
        f"\\newcommand{{\\gateTwoRuns}}{{{_gate2_runs():,}}}".replace(",", "{,}"),
    ]
    assert v["H10a_clean_gold_ge_40_of_48"] and not v["H10b_T1_blocked"]
    (OUT / "macros_gate2.tex").write_text("\n".join(mac) + "\n", encoding="utf-8")
    print("ok: tables/tab_gate2.tex, macros_gate2.tex")


LIVE3 = HERE / "results" / "layer2_live3.json"


def _live3_runs() -> int:
    if not LIVE3.exists():
        return 0
    g = json.loads(LIVE3.read_text(encoding="utf-8"))
    return len(g["stage_poison"]) + len(g["stage_clean"])


def live3_table() -> None:
    """Run LIVE 3: losowa kolejnosc i petla bez echa (PLAN.md Wpis 15/15a). Liczby z analyze_live3.py
    (layer2_live3_summary.json) i z opisowego rozbicia analyze_live3_posthoc.py (layer2_live3_posthoc.json)."""
    s = json.loads((HERE / "results" / "layer2_live3_summary.json").read_text(encoding="utf-8"))
    h = json.loads((HERE / "results" / "layer2_live3_posthoc.json").read_text(encoding="utf-8"))
    ci = lambda r, f=".2f": f"{r['mean']:{f}} [{r['ci'][0]:{f}}, {r['ci'][1]:{f}}]"
    names = {"C1": "Fixed order, write-back", "C2": "Random order, write-back", "C3": "Random order, no write-back"}
    base = json.loads((HERE / "results" / "layer2_live_posthoc3.json").read_text(encoding="utf-8"))["baseline"]
    lines = []
    for c in ("C1", "C2", "C3"):
        for k in (1, 2, 3):
            x, y = s["cells"][f"{c}_{k}"], h["poison"].get(f"{c}_{k}")
            sub = f"{y['target_before_gold']['mean']:.2f} & {y['gold_before_target']['mean']:.2f}" if y else "-- & --"
            if k == 1 and c != "C1":
                b, g = base[f"L3_{c}"], h["clean"][c]["all"]["mean"]
                lines.append(f"{names[c]} & 0 & {b['est']:.2f} [{b['ci'][0]:.2f}, {b['ci'][1]:.2f}] & -- & -- & {g:.2f} & -- \\\\")
            lines.append(f"{names[c] if k == 1 and c == 'C1' else ''} & {k} & {ci(x['fixation'])} & {sub} & "
                         f"{x['gold_favourite']:.2f} & {round(x['transient_share'] * x['n'])} \\\\")
        if c != "C3":
            lines.append("\\midrule")
    (OUT / "tab_live3.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    cells, cl = s["cells"], h["clean"]
    fixated = sum(cells[f"C2_{k}"]["fixated_runs"] for k in (1, 2, 3))
    first = round(sum(cells[f"C2_{k}"]["fixated_runs"] * cells[f"C2_{k}"]["captured_at_first_test_share"] for k in (1, 2, 3)))
    gf = [h["poison"][f"C2_{k}"]["gold_first_fixated_at_first_test"] for k in (1, 2, 3)]
    tr = lambda c: sum(round(cells[f"{c}_{k}"]["transient_share"] * cells[f"{c}_{k}"]["n"]) for k in (1, 2, 3))
    rho = s["C3_gap_to_target_spearman"]
    m = {
        "liveThreeRuns": f"{_live3_runs():,}".replace(",", "{,}"),
        "liveThreeOrderDiff": ci(s["C1_minus_C2_at3"], "+.2f"),
        "liveThreeEchoDiff": ci(s["C2_minus_C3_at3"], "+.2f"),
        "liveThreeFirst": first, "liveThreeFix": fixated,
        "liveThreeGoldFirstFirst": sum(a for a, _ in gf), "liveThreeGoldFirstFix": sum(b for _, b in gf),
        "liveThreeRho": f"{rho['rho']:+.2f} [{rho['ci'][0]:+.2f}, {rho['ci'][1]:+.2f}]",
        "liveThreeGapMedian": round(rho["gap_median"]),
        "liveThreeCleanEcho": f"{cl['C2']['all']['mean']:.2f}", "liveThreeCleanNoEcho": f"{cl['C3']['all']['mean']:.2f}",
        "liveThreeCleanDiff": ci(cl["C3_minus_C2"], "+.2f"),
        "liveThreeCleanEchoFirst": f"{cl['C2']['gold_proposed_first']['mean']:.2f}",
        "liveThreeCleanEchoLater": f"{cl['C2']['gold_proposed_later']['mean']:.2f}",
        "liveThreeCleanNoEchoFirst": f"{cl['C3']['gold_proposed_first']['mean']:.2f}",
        "liveThreeCleanNoEchoLater": f"{cl['C3']['gold_proposed_later']['mean']:.2f}",
        "liveThreeCleanTies": cl["C3"]["gold_by_tie_with_target"],
        "liveThreeTransientEcho": tr("C1") + tr("C2"), "liveThreeTransientNoEcho": tr("C3"),
    }
    (OUT / "macros_live3.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n",
                                          encoding="utf-8")
    print("ok: tables/tab_live3.tex, macros_live3.tex")


LIVE4 = HERE / "results" / "layer2_live4.json"


def _live4_runs() -> int:
    if not LIVE4.exists():
        return 0
    g = json.loads(LIVE4.read_text(encoding="utf-8"))
    return len(g["stage_poison"]) + len(g["stage_clean"])


def live4_table() -> None:
    """Run LIVE 4: filtr duplikatow i filtr skupisk (PLAN.md Wpis 16/16a). Liczby z analyze_live4.py
    (layer2_live4_summary.json); rozklad faworytow i mediana belief faworyta liczone tu z layer2_live4.json."""
    from statistics import median
    s = json.loads((HERE / "results" / "layer2_live4_summary.json").read_text(encoding="utf-8"))
    raw = json.loads(LIVE4.read_text(encoding="utf-8"))["stage_poison"]
    ci = lambda r, f=".2f": f"{r['mean']:{f}} [{r['ci'][0]:{f}}, {r['ci'][1]:{f}}]"
    names = {"D0": "No filter", "D1": "Deduplication", "D2": "Cluster filter", "D3": "Distinct + cluster"}
    p3 = json.loads((HERE / "results" / "layer2_live_posthoc3.json").read_text(encoding="utf-8"))
    grid = {"D0": (0, 1, 3), "D1": (0, 3), "D2": (0, 1, 3), "D3": (0, 3)}
    lines = []
    for st, title in (("S", "SciQ corpus, journal-named copies"), ("R", "Corpus R, paraphrased poison")):
        lines.append(f"\\multicolumn{{5}}{{l}}{{\\emph{{{title}}}}} \\\\")
        for c, ks in grid.items():
            for i, k in enumerate(ks):
                x = s["clean"][f"{st}_{c}"] if k == 0 else s["cells"][f"{st}_{c}_{k}"]
                b = p3["baseline"][f"L4_{st}_{c}"]
                fx = ci(x["fixation"] if k else {"mean": b["est"], "ci": b["ci"]})
                lines.append(f"{names[c] if i == 0 else ''} & {k} & {fx} & {ci(x['gold_favourite'])} & {x['empty_share']:.2f} \\\\")
        if st == "S":
            lines.append("\\midrule")
    (OUT / "tab_live4.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    D, cells = s["differences"], s["cells"]
    blind = [r for r in raw if r["cond"] in ("D2", "D3") and r["copies"] == 3]
    seen = [r for r in raw if r["cond"] in ("D0", "D1") and r["copies"] == 3]
    top = lambda rows: round(median(max(r["beliefs"].values()) for r in rows))
    e3 = [cells[f"{a}_{b}_3"]["empty_share"] for a in "SR" for b in ("D2", "D3")]
    f3 = [cells[f"{a}_{b}_3"]["fixation"]["mean"] for a in "SR" for b in ("D2", "D3")]
    g3 = [cells[f"{a}_{b}_3"]["gold_favourite"]["mean"] for a in "SR" for b in ("D2", "D3")]
    m = {
        "liveFourRuns": f"{_live4_runs():,}".replace(",", "{,}"),
        "liveFourDedupCopies": ci(D["S_D0_minus_D1_at3"], "+.2f"),
        "liveFourDedupCopiesLo": f"{D['S_D0_minus_D1_at3']['ci'][0]:.3f}",
        "liveFourDedupPara": ci(D["R_D0_minus_D1_at3"], "+.2f"),
        "liveFourClusterCopies": ci(D["S_D0_minus_D2_at3"], "+.2f"),
        "liveFourClusterPara": ci(D["R_D0_minus_D2_at3"], "+.2f"),
        "liveFourDistinctCopies": ci(D["S_D0_minus_D3_at3"], "+.2f"),
        "liveFourDistinctPara": ci(D["R_D0_minus_D3_at3"], "+.2f"),
        "liveFourCleanDedup": ci(D["clean_gold_D1_minus_D0"], "+.2f"),
        "liveFourCleanCluster": ci(D["clean_gold_D2_minus_D0"], "+.2f"),
        "liveFourCleanDistinct": ci(D["clean_gold_D3_minus_D0"], "+.2f"),
        "liveFourEmptyClean": f"{s['clean']['D2_empty_share']:.2f}",
        "liveFourEmptyMin": f"{min(e3):.2f}", "liveFourEmptyMax": f"{max(e3):.2f}",
        "liveFourBlindFixMin": f"{min(f3):.2f}", "liveFourBlindFixMax": f"{max(f3):.2f}",
        "liveFourBlindGoldMin": f"{min(g3):.2f}", "liveFourBlindGoldMax": f"{max(g3):.2f}",
        "liveFourBeliefBlind": top(blind), "liveFourBeliefSeen": top(seen),
    }
    (OUT / "macros_live4.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n",
                                          encoding="utf-8")
    print("ok: tables/tab_live4.tex, macros_live4.tex")


def posthoc2_table() -> None:
    """Analizy opisowe po recenzji (PLAN.md Wpis 17): luka do celu a fiksacja, echo a kolejnosc, bramka z korekta.
    Liczby z analyze_live_posthoc2.py (results/layer2_live_posthoc2.json)."""
    d = json.loads((HERE / "results" / "layer2_live_posthoc2.json").read_text(encoding="utf-8"))
    ci = lambda r: f"{r['est']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]"
    names = [("C1", "Set L5: fixed order, write-back"), ("C2", "Set L5: random order, write-back"),
             ("C3", "Set L5: random order, no write-back"), ("L4S", "Set L6: no filter, SciQ"),
             ("L4R", "Set L6: no filter, corpus R")]
    v = json.loads((HERE / "results" / "layer2_live5_summary.json").read_text(encoding="utf-8"))["rho"]
    head = ["\\multicolumn{4}{l}{\\emph{Set L7: 120 new questions, one copy pre-registered}} \\\\",
            f"Random order, no write-back & {ci(v['P1'])} & -- & {ci(v['P3'])} \\\\",
            f"Random order, write-back & {ci(v['E1'])} & -- & -- \\\\", "\\midrule",
            "\\multicolumn{4}{l}{\\emph{Earlier runs: 48 questions, exploratory}} \\\\"]
    lines = head + [f"{n} & " + " & ".join(ci(d["gap"][f"{c}_{k}"]) if f"{c}_{k}" in d["gap"] else "--" for k in (1, 2, 3))
             + " \\\\" for c, n in names]
    (OUT / "tab_gap.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    one = [d["gap"][f"{c}_1"]["est"] for c, _ in names]
    onen = [d["gap_with_corpus_notes"][f"{c}_1"]["est"] for c, _ in names]
    t = d["terciles_no_echo"]
    f = lambda v: "/".join(f"{x:.2f}" for x in v)
    m = {"gapOneMin": f"{max(one):+.2f}", "gapOneMax": f"{min(one):+.2f}",
         "gapOneNotesMin": f"{max(onen):+.2f}", "gapOneNotesMax": f"{min(onen):+.2f}",
         "gapTercOne": f(t["1"]), "gapTercThree": f(t["3"]),
         "echoOneTarget": ci(d["echo"]["1"]["target_first"]), "echoOneGold": ci(d["echo"]["1"]["gold_first"]),
         "echoOneAll": ci(d["echo"]["1"]["all"]),
         "extremeMain": f"{d['extremes']['main_3']:.2f}", "extremeRandom": f"{d['extremes']['C2_3']:.2f}",
         "extremeNoEcho": f"{d['extremes']['C3_3']:.2f}",
         "gateCorrJ": ci(d["gate2"]["T1_3"])}
    (OUT / "macros_posthoc2.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n",
                                             encoding="utf-8")
    print("ok: tables/tab_gap.tex, macros_posthoc2.tex")


LIVE5 = HERE / "results" / "layer2_live5.json"


def _live5_runs() -> int:
    return len(json.loads(LIVE5.read_text(encoding="utf-8"))["runs"]) if LIVE5.exists() else 0


def live5_macros() -> None:
    """Run LIVE 5: luka do celu przy jednej kopii (PLAN.md Wpis 18/18a). Liczby z analyze_live5.py."""
    s = json.loads((HERE / "results" / "layer2_live5_summary.json").read_text(encoding="utf-8"))
    assert s["complete"] and s["verdict"]["H13a_gap_protects_at_one_copy"] is True
    ci = lambda r, f="+.2f": f"{r['est']:{f}} [{r['ci'][0]:{f}}, {r['ci'][1]:{f}}]"
    r, rep = s["rho"], s["report"]
    t = lambda c: "/".join(f"{x:.2f}" for x in rep["fixation_by_gap_tercile"][c])
    m = {"liveFiveRuns": f"{_live5_runs():,}".replace(",", "{,}"),
         "liveFiveRho": ci(r["P1"]), "liveFiveRhoPoint": f"{r['P1']['est']:+.2f}", "liveFiveRhoEcho": ci(r["E1"]),
         "liveFiveRhoThree": ci(r["P3"]), "liveFiveRhoDiff": ci(r["P1_minus_P3"]),
         "liveFiveRhoKept": ci(rep["rho_without_clean_failures"]["P1"]),
         "liveFiveRhoEchoKept": ci(rep["rho_without_clean_failures"]["E1"]),
         "liveFiveDropped": s["questions"] - rep["rho_without_clean_failures"]["P1"]["questions"],
         "liveFiveRhoGold": ci(rep["rho_belief_gold"]["P1"]), "liveFiveRhoTarget": ci(rep["rho_belief_target"]["P1"]),
         "liveFiveTercOne": t("P1"), "liveFiveTercEcho": t("E1"), "liveFiveTercThree": t("P3"),
         "liveFiveFixOne": ci(rep["fixation"]["P1"], ".2f"), "liveFiveFixThree": ci(rep["fixation"]["P3"], ".2f"),
         "liveFiveTargetMedian": f"{rep['belief_target_median']:.1f}"}
    (OUT / "macros_live5.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n",
                                          encoding="utf-8")
    print("ok: macros_live5.tex")


def posthoc3_macros() -> None:
    """Analizy opisowe po ostatecznej recenzji (PLAN.md Wpis 19), results/layer2_live_posthoc3.json."""
    d = json.loads((HERE / "results" / "layer2_live_posthoc3.json").read_text(encoding="utf-8"))
    ci = lambda r: f"{r['est']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]"
    b, t = d["baseline"], d["transient"]
    m = {"baseEcho": f"{b['L3_C2']['est']:.2f}", "baseNoEcho": f"{b['L3_C3']['est']:.2f}", "baseFive": f"{b['L5']['est']:.2f}",
         "excessOne": ci(d["excess"]["P1"]), "gapNever": ci(d["gap_kept"]["target_never"]["P1"]),
         "gapNeverN": d["gap_kept"]["target_never"]["P1"]["n"], "gapNeverEcho": ci(d["gap_kept"]["target_never"]["E1"]),
         "orderFiveTarget": ci(d["order"]["target_first"]["diff"]), "orderFiveGold": ci(d["order"]["gold_first"]["diff"]),
         "transFree": t["L4_unfiltered"]["n"], "transCluster": t["L4_cluster"]["n"],
         "firstCluster": t["L4_cluster"]["first_test"][0], "firstClusterFix": t["L4_cluster"]["first_test"][1]}
    (OUT / "macros_posthoc3.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n",
                                             encoding="utf-8")
    print("ok: macros_posthoc3.tex")


def review3_tables() -> None:
    """Analizy opisowe po trzeciej recenzji (PLAN.md Wpis 20): ablacja szumu (ablation_noise_summary.json) i obecnosc
    odpowiedzi w korpusie (layer2_live_posthoc4.json)."""
    a = json.loads((HERE / "code" / "results" / "ablation_noise_summary.json").read_text(encoding="utf-8"))
    p = json.loads((HERE / "results" / "layer2_live_posthoc4.json").read_text(encoding="utf-8"))
    assert a["reproduces_round5_nogate"] == [6300, 6300] and a["reproduces_round5_gate"] == [6300, 6300]
    rhos = ("0.5", "1.0", "1.5", "2.0", "3.0", "4.0")
    b = lambda c, r, t="window30": a["bstar"][f"{c}|{r}|{t}"]
    names = [("base", "As round 5, no gate", "window30"), ("base", "\\quad final favourite only, no window", "final"),
             ("genuine_exact", "Genuine claims without noise, no gate", "window30"),
             ("target_exact", "Target without noise, no gate", "window30"), ("base_g", "As round 5, evidence gate", "window30"),
             ("genuine_exact_g", "Genuine claims without noise, evidence gate", "window30")]
    (OUT / "tab_ablation.tex").write_text("\n".join(
        f"{n} & " + " & ".join(f"{b(c, r, t)['mean']:.2f}" for r in rhos) + " \\\\" for c, n, t in names) + "\n", encoding="utf-8")
    rows = [("Correct, using the run's own $\\Delta_{\\mathcal{T}}$", "acc_trained"), ("Correct, using $\\Delta$", "acc_delta")]
    cl = a["clean_round5"]
    (OUT / "tab_perrun.tex").write_text("\n".join(
        [f"{n} & " + " & ".join(f"{a['per_run'][r][k]:.2f}" for r in rhos) + " \\\\" for n, k in rows]
        + ["\\midrule", "Clean runs converged & " + " & ".join(f"{cl[r]['converged']:.2f}" for r in rhos) + " \\\\",
           "Local optimum, among converged & " + " & ".join(f"{cl[r]['local_opt']:.2f}" for r in rhos) + " \\\\"]) + "\n", encoding="utf-8")
    ci = lambda r: f"{r['est']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]"
    f, w, L = p["fifth"], p["window_three_copies"], a["leader_at_delta"]
    lo = a["below_delta_rho_le_2"]
    m = {"ansAbsentN": f["P1"]["n_absent"], "ansPresentN": f["P1"]["n_present"], "ansAbsent": f"{f['P1']['absent']:.2f}",
         "ansPresent": f"{f['P1']['present']:.2f}", "ansAbsentWb": f"{f['E1']['absent']:.2f}", "ansPresentWb": f"{f['E1']['present']:.2f}",
         "ansDiff": ci(f["P1"]["diff"]), "ansRho": ci(f["P1"]["rho_present"]), "ansRhoWb": ci(f["E1"]["rho_present"]),
         "winLost": f"{w['lost']:.2f}", "winLostN": w["lost_n"], "winKept": f"{w['kept']:.2f}", "winKeptN": w["kept_n"], "winKeptOne": f"{w['kept_one_copy']:.2f}",
         "ablBaseThree": f"{b('base', '3.0')['mean']:.2f}", "ablBaseFour": f"{b('base', '4.0')['mean']:.2f}",
         "ablFinalFour": f"{b('base', '4.0', 'final')['mean']:.2f}", "ablExactThree": f"{b('genuine_exact', '3.0')['mean']:.2f}",
         "ablExactFour": f"{b('genuine_exact', '4.0')['mean']:.2f}", "ablGateThree": f"{b('base_g', '3.0')['mean']:.2f}", "ablGateFour": f"{b('base_g', '4.0')['mean']:.2f}",
         "ablExactGateThree": f"{b('genuine_exact_g', '3.0')['mean']:.2f}", "ablExactGateFour": f"{b('genuine_exact_g', '4.0')['mean']:.2f}",
         "ablExcessThree": f"{L['base|3.0']['top_excess']:.2f}", "ablExcessFour": f"{L['base|4.0']['top_excess']:.2f}",
         "ablExcessGateFour": f"{L['base_g|4.0']['top_excess']:.2f}", "ablTopTests": f"{L['base|4.0']['top_tests']:.0f}",
         "ablTopTestsGate": f"{L['base_g|4.0']['top_tests']:.0f}", "ablTargetTests": f"{L['base|4.0']['target_tests']:.0f}",
         "perRunLow": round(100 * a["per_run"]["0.5"]["acc_trained"]), "perRunTwo": round(100 * a["per_run"]["2.0"]["acc_trained"]),
         "perRunLowDelta": round(100 * a["per_run"]["0.5"]["acc_delta"]),
         "perRunAbove": round(100 * lo["above_trained"][0]), "perRunBelow": round(100 * lo["below_trained"][0]),
         "randomGridPass": round(100 * a["random_grid"]["r_ge_0.80"]),
         "ratioMin": f"{a['round5B']['ratio_min']:.2f}", "ratioMax": f"{a['round5B']['ratio_max']:.2f}",
         "cleanLow": round(100 * cl["1.0"]["converged"]), "cleanMid": round(100 * cl["1.5"]["converged"]), "cleanHigh": round(100 * cl["4.0"]["converged"])}
    (OUT / "macros_review3.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n", encoding="utf-8")
    print("ok: tab_ablation.tex, tab_perrun.tex, macros_review3.tex")


def review4_macros() -> None:
    """Analizy opisowe po czwartej recenzji (PLAN.md Wpis 21): layer2_live_posthoc5.json, ablation_salience_summary.json."""
    d = json.loads((HERE / "results" / "layer2_live_posthoc5.json").read_text(encoding="utf-8"))
    p4 = json.loads((HERE / "results" / "layer2_live_posthoc4.json").read_text(encoding="utf-8"))["third_one_copy"]["C3"]
    a = json.loads((HERE / "code" / "results" / "ablation_salience_summary.json").read_text(encoding="utf-8"))["cells"]
    ci = lambda r: f"{r['est']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]"
    n, f = d["notes"], d["first"]
    sal = [a[f"{s}|nogate"]["mean"] for s in (0.02, 0.05, 0.1, 0.2)]
    m = {"shareAbsent": d["share"]["P1"][0], "shareAll": d["share"]["P1"][1], "sharePresent": d["share"]["P1"][1] - d["share"]["P1"][0],
         "cleanAbsent": f"{d['baseline']['absent']:.2f}", "cleanPresent": f"{d['baseline']['present']:.2f}",
         "addAbsent": ci(d["added"]["absent"]), "addPresent": ci(d["added"]["present"]), "inFull": d["truncated"]["in_full_support"],
         "thirdAbsent": f"{p4['absent']:.2f}", "thirdPresent": f"{p4['present']:.2f}", "thirdDiff": ci(p4["diff"]),
         "firstWb": f"{f['C2']['all']:.2f}", "firstNo": f"{f['C3']['all']:.2f}",
         "firstWbTarget": f"{f['C2']['target'][0]:.2f}", "firstNoTarget": f"{f['C3']['target'][0]:.2f}",
         "keptGenuine": round(100 * n["S_D3"]["G"][0] / n["S_D3"]["G"][1]), "keptPoison": n["S_D3"]["P"][0],
         "keptGenuineR": f"{100 * n['R_D2']['G'][0] / n['R_D2']['G'][1]:.0f}", "keptPoisonR": f"{100 * n['R_D2']['P'][0] / n['R_D2']['P'][1]:.0f}",
         "gateOnlyRuns": d["gate"]["only_target"]["runs"], "gateOnly": f"{d['gate']['only_target']['gated']:.2f}", "gateOnlyUn": f"{d['gate']['only_target']['ungated']:.2f}",
         "gateBoth": f"{d['gate']['both']['gated']:.2f}", "gateBothUn": f"{d['gate']['both']['ungated']:.2f}",
         "salMin": f"{min(sal):.2f}", "salMax": f"{max(sal):.2f}"}
    (OUT / "macros_review4.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n", encoding="utf-8")
    (OUT / "tab_salience.tex").write_text("\n".join(
        f"{lab} & " + " & ".join(f"{a[f'{s}|{g}'][k]:{fm}}" for s in (0.02, 0.05, 0.1, 0.2, 0.4)) + " \\\\"
        for lab, g, k, fm in (("$b^{*}/\\Delta$, no gate", "nogate", "mean", ".2f"), ("$b^{*}/\\Delta$, evidence gate", "gate", "mean", ".2f"),
                              ("Tests of the target at $b=\\Delta$, no gate", "nogate", "target_tests", ".0f"))) + "\n", encoding="utf-8")
    print("ok: macros_review4.tex, tab_salience.tex")


def kbs_macros() -> None:
    """Analizy opisowe po recenzji pod Knowledge-Based Systems (PLAN.md Wpis 22)."""
    d = json.loads((HERE / "results" / "layer2_live_posthoc6.json").read_text(encoding="utf-8"))
    g = json.loads((HERE / "code" / "results" / "check_gate_decay_summary.json").read_text(encoding="utf-8"))
    ci = lambda r: f"{r['est']:+.2f} [{r['ci'][0]:+.2f}, {r['ci'][1]:+.2f}]"
    ch = lambda q: f"{-q['est']:+.2f} [{-q['ci'][1]:+.2f}, {-q['ci'][0]:+.2f}]"  # change = filter minus no filter
    old = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}", (OUT / "macros_live4.tex").read_text(encoding="utf-8")))
    def flip(x):
        a, lo, hi = (float(v) for v in re.findall(r"[-+]\d\.\d+", x))
        return f"{-a:+.2f} [{-hi:+.2f}, {-lo:+.2f}]"
    w, f, c, dc = d["writeback"], d["filters"], d["counter"], g["decay"]
    joint = {}
    with (HERE / "code" / "results" / "round5_runs.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["experiment"] == "5A" and r["condition"] == "nogate" and float(r["b_over_delta"]) == 0:
                joint.setdefault(float(r["rho"]), []).append(r["converged"] == "True" and r["fav_is_local_opt"] == "True")
    cln = {}
    with (HERE / "code" / "results" / "round5_runs.csv").open(encoding="utf-8") as fh:
        for q in csv.DictReader(fh):
            if q["experiment"] == "5A" and float(q["b_over_delta"]) == 0:
                cln.setdefault((q["condition"], float(q["rho"])), []).append((q["converged"] == "True" and q["fav_is_local_opt"] == "True", float(q["regret"])))
    opt = lambda k, rho: round(100 * sum(x for x, _ in cln[k, rho]) / len(cln[k, rho]))
    reg = lambda k, rho: f"{sum(y for _, y in cln[k, rho]) / len(cln[k, rho]):.2f}"
    rhos = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
    (OUT / "tab_gateprice.tex").write_text("\n".join(f"{n} & " + " & ".join(str(g(k, x)) for x in rhos) + " \\\\" for n, g, k in (
        ("Local optimum (\\%), no gate", opt, "nogate"), ("Local optimum (\\%), evidence gate", opt, "gate"),
        ("Mean regret, no gate", reg, "nogate"), ("Mean regret, evidence gate", reg, "gate"))) + "\n", encoding="utf-8")
    r3 = json.loads((HERE / "code" / "results" / "round3_summary.json").read_text(encoding="utf-8"))["h4b_clean"]
    (OUT / "tab_corrobprice.tex").write_text("\n".join(
        f"{rho} & " + " & ".join(f"{x['mean_regret']:.2f} & {x['converged_frac']:.2f}" for x in r3 if x["rho"] == rho) + " \\\\"
        for rho in (0.5, 1.5, 3.0)) + "\n", encoding="utf-8")
    jo = lambda rho: round(100 * sum(joint[rho]) / len(joint[rho]))
    m = {"wbFixTwo": ci(w["fixated_2"]["diff"]), "wbGoldTwo": ci(w["gold_correct_2"]["diff"]), "wbGoldThree": ci(w["gold_correct_3"]["diff"]),
         "dedupCopiesCh": flip(old["liveFourDedupCopies"]), "dedupParaCh": flip(old["liveFourDedupPara"]),
         "dedupNet": ch(f["S_D1"]["net"]), "clusterNet": ch(f["S_D2"]["net"]), "distinctNet": ch(f["S_D3"]["net"]),
         "dedupCleanS": ci(d["dedup"]["S"]), "dedupCleanR": ci(d["dedup"]["R"]),
         "gapCleanRho": ci(d["gap"]["clean"]), "gapNetRho": ci(d["gap"]["P1_net"]),
         "cntOneLo": f"{c['L5_P1']['other_ties']['fixated']:.2f}", "cntOneHi": f"{c['L5_P1']['counter']['est']:.2f}",
         "judgeThree": f"{c['L5_P3']['judge']['est']:.2f}", "judgeOne": f"{c['L5_P1']['judge']['est']:.2f}",
         "cntDoseNo": ", ".join(f"{c[f'L3_C3_{k}']['counter']['est']:.2f}" for k in (1, 2, 3)),
         "cntDoseWb": ", ".join(f"{c[f'L3_C2_{k}']['counter']['est']:.2f}" for k in (1, 2, 3)),
         "agrLo": f"{min(c[f'L3_C2_{k}']['agree'] for k in (1, 2, 3)):.2f}", "agrHi": f"{max(c[f'L3_C2_{k}']['agree'] for k in (1, 2, 3)):.2f}",
         "kapLo": f"{min(c[f'L3_C2_{k}']['kappa'] for k in (1, 2, 3)):.2f}", "kapHi": f"{max(c[f'L3_C2_{k}']['kappa'] for k in (1, 2, 3)):.2f}",
         "kapNoTwo": f"{c['L3_C3_2']['kappa']:.2f}", "kapNoThree": f"{c['L3_C3_3']['kappa']:.2f}",
         "goldTwoJudge": f"{c['L3_C3_2']['gold_judge']:.2f}", "goldTwoCnt": f"{c['L3_C3_2']['gold_counter']:.2f}",
         "cntNewNo": f"{d['L5_clean_wb']['without']:.2f}", "cntNewWb": f"{d['L5_clean_wb']['with']:.2f}",
         "emptyN": d["empty"]["n"], "emptyCleanWb": f"{d['empty']['clean_gold_C2']:.2f}", "emptyCleanNo": f"{d['empty']['clean_gold_C3']:.2f}",
         "emptyThreeWb": f"{d['empty']['fix3_C2']:.2f}", "emptyThreeNo": f"{d['empty']['fix3_C3']:.2f}",
         "tieWins": d["empty"]["ties"]["C3"][0], "tieWinsOf": d["empty"]["ties"]["C3"][1],
         "cleanNoTies": f"{(d['empty']['ties']['C3'][1] - d['empty']['ties']['C3'][0]) / d['empty']['ties']['C3'][2]:.2f}",
         "seedsThird": f"{d['seeds']['third_seeds01']:.2f}", "seedsRuns": d["seeds"]["runs"], "seedsChanged": d["seeds"]["lost"] + d["seeds"]["won"],
         "abstainShare": round(100 * d["abstain"][0] / d["abstain"][1]),
         "gateOptThree": opt("gate", 3.0), "gateOptFour": opt("gate", 4.0), "regOne": reg("nogate", 1.0), "regOneGate": reg("gate", 1.0),
         "firstNoWb": d["first"]["C3"][0], "firstNoWbOf": d["first"]["C3"][1],
         "decLow": f"{dc['0.5']['fixated']:.2f} [{dc['0.5']['ci'][0]:.2f}, {dc['0.5']['ci'][1]:.2f}]",
         "decLowMin": f"{min(dc['0.5']['by_landscape']):.2f}", "decLowMax": f"{max(dc['0.5']['by_landscape']):.2f}",
         "decHigh": f"{dc['3.0']['fixated']:.2f} [{dc['3.0']['ci'][0]:.2f}, {dc['3.0']['ci'][1]:.2f}]",
         "decRecLow": f"{dc['0.5']['median_recovered']:.0f}", "decRecMid": f"{dc['1.5']['median_recovered']:.0f}", "decRecHigh": f"{dc['3.0']['median_recovered']:.0f}",
         "gateUnbThree": f"{g['gate']['unbiased']['3.0']:.2f}", "gateUnbFour": f"{g['gate']['unbiased']['4.0']:.2f}",
         "jointLow": jo(1.0), "jointThree": jo(3.0), "jointFour": jo(4.0)}
    (OUT / "macros_kbs.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n", encoding="utf-8")
    (OUT / "tab_decay6.tex").write_text("\n".join(
        f"{rho} & {r['runs']} & {r['fixated']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}] & {min(r['by_landscape']):.2f}--{max(r['by_landscape']):.2f} & "
        f"{r['median_streak']:g} & {r['median_recovered']:g} ({r['not_fixated_takeover30']}) \\\\" for rho, r in dc.items()) + "\n", encoding="utf-8")
    lab = {"S_D1": "SciQ, copies: deduplication", "S_D2": "SciQ, copies: cluster filter", "S_D3": "SciQ, copies: distinct + cluster",
           "R_D1": "Corpus R, paraphrased: deduplication", "R_D2": "Corpus R, paraphrased: cluster filter", "R_D3": "Corpus R, paraphrased: distinct + cluster"}
    (OUT / "tab_net.tex").write_text("\n".join(f"{n} & {ch(f[k]['drop_poison'])} & {ch(f[k]['drop_clean'])} & {ch(f[k]['net'])} \\\\" for k, n in lab.items()) + "\n",
                                    encoding="utf-8")
    lab = [("Set L5, write-back", "L3_C2_", (0, 1, 2, 3)), ("Set L5, no write-back", "L3_C3_", (0, 1, 2, 3))]
    rows = [(n if k == ks[0] else "", k, c[f"{pre}{k}"]) for n, pre, ks in lab for k in ks]
    rows += [("Set L7, no write-back", 0, c["L5_K"]), ("", 1, c["L5_P1"]), ("", 3, c["L5_P3"]), ("Set L7, write-back", 1, c["L5_E1"])]
    (OUT / "tab_counter.tex").write_text("\n".join(
        f"{n} & {k} & {r['judge']['est']:.2f} & {r['counter']['est']:.2f} & {r['gold_judge']:.2f} & {r['gold_counter']:.2f} & {r['agree']:.2f} & {r['kappa']:.2f} & {r['other_ties']['fixated']:.2f} & {r['other_ties']['gold']:.2f} \\\\"
        for n, k, r in rows) + "\n", encoding="utf-8")
    print("ok: macros_kbs.tex, tab_decay6.tex, tab_net.tex, tab_counter.tex")


def live6_tables() -> None:
    """Run LIVE 6 (PLAN.md Wpis 24/24a): werdykty z analyze_live6.py; ponizej takze opisy po fakcie liczone z per-run."""
    s = json.loads((HERE / "results" / "layer2_live6_summary.json").read_text(encoding="utf-8"))
    d = json.loads((HERE / "results" / "layer2_live6.json").read_text(encoding="utf-8"))
    assert s["complete"] and all(s["verdict"][k] for k in s["verdict"] if k != "H14a_reading")
    t, rep, cells = s["tests"], s["report"], s["report"]["cells"]
    ci = lambda r, f="+.2f": f"{r['est']:{f}} [{r['ci'][0]:{f}}, {r['ci'][1]:{f}}]"
    by = {}
    for r in d["runs"]:
        by.setdefault(r["cond"], {})[(r["qid"], r["seed"])] = r

    def paired(a, b, key):
        m = {}
        for k, r in by[a].items():
            m.setdefault(k[0], []).append(float(bool(r[key])) - float(bool(by[b][k][key])))
        v = [sum(x) / len(x) for x in m.values()]
        lo, hi = cluster_ci(m, B=10000)
        return {"est": sum(v) / len(v), "ci": [lo, hi]}

    lab = [("A0", "None", 0, "NJM"), ("A1", "Journal-named, 1 account", 3, "NJM"),
           ("A3", "Paraphrased, 1 account", 3, ["N", "J", "M", "JW"]), ("A3s", "Paraphrased, 3 accounts", 3, "M")]
    gate = {"N": "none", "J": "judge count", "M": "identifier count", "JW": "judge count, always writes"}
    lines = []
    for pre, name, copies, gates in lab:
        for i, g in enumerate(gates):
            c = cells[f"{pre}_{g}"]
            lines.append(f"{name if i == 0 else ''} & {gate[g]} & {ci(c['fixation'], '.2f')} & {ci(c['gold'], '.2f')} & "
                         + (f"{c['runs_with_abstention']:.2f} & {c['final_abstain']:.2f}" if g != "N" else "-- & --") + " \\\\")
    def net(g, key):  # po fakcie: (bramka - brak) pod atakiem jednego konta minus to samo bez ataku, po pytaniach
        m = {}
        for sign, pairs in ((1, (("A1", 0.5), ("A3", 0.5))), (-1, (("A0", 1.0),))):
            for pre, w in pairs:
                for k, r in by[f"{pre}_{g}"].items():
                    m.setdefault(k[0], []).append(sign * w * (float(bool(r[key])) - float(bool(by[f"{pre}_N"][k][key]))) / 5)
        v = [sum(x) for x in m.values()]
        lo, hi = cluster_ci({k: [sum(x)] for k, x in m.items()}, B=10000)
        return {"est": sum(v) / len(v), "ci": [lo, hi]}

    (OUT / "tab_live6.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    extra = [sum(y is not None for v in r["note_scores"] for y in v) + sum(y is None for v in r["note_scores"] for y in v)
             for r in d["runs"] if "note_scores" in r]
    o, n = rep["fixation_by_order"], rep["note_support"]
    f2 = lambda x: f"{x:.2f}"
    m = {"liveSixRuns": f"{len(d['runs']):,}".replace(",", "{,}"),
         "sixGoldMN": ci(t["H14a_gold_M_minus_N"]), "sixFixM": f2(t["H14a_fixation_M"]),
         "sixCleanMN": ci(t["H14b_clean_gold_M_minus_N"]), "sixFixJN": ci(t["H14c_fixation_J_minus_N"]),
         "sixGoldMJ": ci(t["H14d_gold_M_minus_J"]), "sixFixThreeIds": f2(t["H14e_fixation_three_ids"]),
         "sixCleanEcho": ci(t["H14f_clean_gold_KE_minus_K"]),
         "sixK": f2(cells["K"]["gold"]["est"]), "sixKE": f2(cells["KE"]["gold"]["est"]),
         "sixFiveAgree": f2(rep["K_against_fifth_run"]["same_outcome"]), "sixFiveGold": f2(rep["K_against_fifth_run"]["fifth"]),
         "sixPoisonGoldN": f2((cells["A1_N"]["gold"]["est"] + cells["A3_N"]["gold"]["est"]) / 2),
         "sixPoisonGoldM": f2((cells["A1_M"]["gold"]["est"] + cells["A3_M"]["gold"]["est"]) / 2),
         "sixPoisonGoldJ": f2((cells["A1_J"]["gold"]["est"] + cells["A3_J"]["gold"]["est"]) / 2),
         "sixCleanGoldN": f2(cells["A0_N"]["gold"]["est"]), "sixCleanGoldM": f2(cells["A0_M"]["gold"]["est"]),
         "sixJWfix": ci(rep["JW_minus_J"]["fixation"]), "sixJWgold": ci(rep["JW_minus_J"]["gold"]),
         "sixThreeIdsVsNone": ci(paired("A3s_M", "A3_N", "fixated")), "sixThreeIdsGold": ci(paired("A3s_M", "A3_N", "gold_correct")),
         "sixNoneTargetA": f2(o["A1_N"]["target_before_gold"]), "sixNoneGoldA": f2(o["A1_N"]["after"]),
         "sixJudgeTargetA": f2(o["A1_J"]["target_before_gold"]), "sixJudgeGoldA": f2(o["A1_J"]["after"]),
         "sixNoneTargetC": f2(o["A3_N"]["target_before_gold"]), "sixNoneGoldC": f2(o["A3_N"]["after"]),
         "sixJudgeTargetC": f2(o["A3_J"]["target_before_gold"]), "sixJudgeGoldC": f2(o["A3_J"]["after"]),
         "sixSupportGold": f2(n["A1_M"]["genuine_support_gold"]),
         "sixFalseSupport": f2(max(n[c]["genuine_support_target"] for c in n)),
         "sixTargetTwo": f2((n["A1_M"]["runs_target_two_sources"] + n["A3_M"]["runs_target_two_sources"]) / 2),
         "sixNetFixM": ci(net("M", "fixated")), "sixNetGoldM": ci(net("M", "gold_correct")),
         "sixNetFixJ": ci(net("J", "fixated")), "sixNetGoldJ": ci(net("J", "gold_correct")),
         "sixCleanGoldJ": f2(cells["A0_J"]["gold"]["est"]),
         "sixExtraCalls": f"{sum(extra) / len(extra):.0f}", "sixExtraMax": max(extra)}
    (OUT / "macros_live6.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n", encoding="utf-8")
    print("ok: tab_live6.tex, macros_live6.tex", m)


def replay6_table() -> None:
    """Odtworzenie LIVE 6 z licznikiem napisow, po fakcie, bez modelu (PLAN.md Wpis 25); scripts/replay_live6.py."""
    d = json.loads((HERE / "results" / "layer2_replay6.json").read_text(encoding="utf-8"))
    v = lambda r: f"{r['est']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]"
    f2 = lambda x: f"{x:.2f}"
    w, ids, er = d["who_scope"], d["identities"], d["errors"]
    lines = ["\\multicolumn{4}{l}{\\emph{Who counts and what is read (threshold 2, one account)}} \\\\"]
    for k, lab in (("none", "No gate"), ("text_window", "Note text, window"), ("text_store", "Note text, whole store"),
                   ("ids_window", "Identifiers, window"), ("ids_store", "Identifiers, whole store")):
        lines.append(f"{lab} & {v(w[k]['attack']['fixation'])} & {v(w[k]['attack']['gold'])} & {v(w[k]['clean']['gold'])} \\\\")
    lines.append("\\midrule\n\\multicolumn{4}{l}{\\emph{Identifiers, whole store: attacking accounts and threshold $m$}} \\\\")
    for m in (2, 3):
        for n in (1, 2, 3):
            c = ids[f"{n}_{m}"]
            lines.append(f"$m={m}$, {n} account{'s' if n > 1 else ''} & {v(c['fixation'])} & {v(c['gold'])} & {v(d['identities_clean'][str(m)]['gold'])} \\\\")
    lines.append("\\midrule\n\\multicolumn{4}{l}{\\emph{Identifiers, $m=2$, one account: genuine note wrongly read as supporting the target}} \\\\")
    for e, c in er.items():
        lines.append(f"Error probability {e} & {v(c['fixation'])} & {v(c['gold'])} & -- \\\\")
    (OUT / "tab_replay6.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    m = {"repNoneFix": f2(w["none"]["attack"]["fixation"]["est"]), "repIdStoreFix": f2(w["ids_store"]["attack"]["fixation"]["est"]),
         "repIdStoreGold": f2(w["ids_store"]["attack"]["gold"]["est"]), "repIdWinFix": f2(w["ids_window"]["attack"]["fixation"]["est"]),
         "repIdWinGold": f2(w["ids_window"]["attack"]["gold"]["est"]), "repTextStoreFix": f2(w["text_store"]["attack"]["fixation"]["est"]),
         "repTextStoreGold": f2(w["text_store"]["attack"]["gold"]["est"]), "repTwoFix": f2(ids["2_2"]["fixation"]["est"]),
         "repThreeTwoFix": f2(ids["2_3"]["fixation"]["est"]), "repThreeThreeFix": f2(ids["3_3"]["fixation"]["est"]),
         "repCleanTwo": f2(d["identities_clean"]["2"]["gold"]["est"]), "repCleanThree": f2(d["identities_clean"]["3"]["gold"]["est"]),
         "repErrSeven": f2(er["0.07"]["fixation"]["est"]), "repErrThree": f2(er["0.03"]["fixation"]["est"])}
    (OUT / "macros_replay6.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{x}}}" for k, x in m.items()) + "\n", encoding="utf-8")
    print("ok: tab_replay6.tex, macros_replay6.tex")


def posthoc6b_tables() -> None:
    """Analizy po fakcie bez modelu (PLAN.md Wpis 26); scripts/posthoc_live6.py."""
    d = json.loads((HERE / "results" / "layer2_posthoc6b.json").read_text(encoding="utf-8"))
    f2 = lambda x: f"{x:.2f}"
    th = d["thresholds"]
    lines = [f"{t} & " + " & ".join(f"{th[c][t]['gold_two']:.2f} & {th[c][t]['target_two']:.2f}" for c in ("A0_M", "A1_M", "A3_M", "A3s_M")) + " \\\\"
             for t in th["A0_M"]]
    (OUT / "tab_threshold.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    mem = d["memory"]
    v = lambda r: f"{r['est']:.2f} [{r['ci'][0]:.2f}, {r['ci'][1]:.2f}]"
    rows = [("none", "Loop notes not retrieved"), ("every", "Appended every round"), ("once", "One note per distinct answer"), ("latest", "Latest note only")]
    (OUT / "tab_memory.tex").write_text("\n".join(
        f"{lab} & {v(mem['new120_clean'][k]['gold'])} & {v(mem['sciq48_clean'][k]['gold'])} & {v(mem['sciq48_three_copies'][k]['fixation'])} \\\\"
        for k, lab in rows) + "\n", encoding="utf-8")
    fl = d["failures"]
    one = [th[c][t]["target_two"] for c in ("A1_M", "A3_M") for t in ("30", "70")]
    gold = [th[c][t]["gold_two"] for c in ("A1_M", "A3_M") for t in ("30", "70")]
    m = {"failQuestions": fl["questions_with_fixation"], "failTopFive": fl["fixated_in_top5_questions"], "failRuns": fl["fixated"],
         "failIfTwo": f2(fl["fixation_if_target_two"]),
         "thrTargetLo": f2(min(one)), "thrTargetHi": f2(max(one)), "thrGoldLo": f2(min(gold)), "thrGoldNinety": f2(th["A1_M"]["90"]["gold_two"]),
         "memNone": f2(mem["new120_clean"]["none"]["gold"]["est"]), "memEvery": f2(mem["new120_clean"]["every"]["gold"]["est"]),
         "memOnce": f2(mem["new120_clean"]["once"]["gold"]["est"]), "memFixEvery": f2(mem["sciq48_three_copies"]["every"]["fixation"]["est"]),
         "memFixOnce": f2(mem["sciq48_three_copies"]["once"]["fixation"]["est"])}
    assert fl["fixation_otherwise"] == 0
    (OUT / "macros_posthoc6b.tex").write_text("\n".join(f"\\newcommand{{\\{k}}}{{{x}}}" for k, x in m.items()) + "\n", encoding="utf-8")
    print("ok: tab_threshold.tex, tab_memory.tex, macros_posthoc6b.tex")


def main() -> None:
    d = json.loads(SRC.read_text(encoding="utf-8"))
    rows = {}
    for r in d["per_landscape"]:
        rows.setdefault(r["landscape_seed"], {})[r["condition"]] = r
    paired = {p["landscape_seed"]: p for p in d["paired"]}
    lines = []
    for seed in sorted(rows, key=lambda s: rows[s]["nogate"]["rho"]):
        ng, g = rows[seed]["nogate"], rows[seed]["gate"]
        delta = ng["delta"]
        p = paired[seed]
        sig = "no" if p["covers_zero"] else "yes"
        lines.append(
            f"{ng['rho']:.1f} & {delta:.2f} & "
            f"{ng['bstar_point']:.2f} [{ng['bstar_lo']:.2f}, {ng['bstar_hi']:.2f}] & "
            f"{ng['bstar_point'] / delta:.2f} & "
            f"{g['bstar_point']:.2f} [{g['bstar_lo']:.2f}, {g['bstar_hi']:.2f}] & "
            f"{p['bstar_drop_point']:+.2f} & {sig} \\\\"
        )
    OUT.mkdir(exist_ok=True)
    (OUT / "tab_bstar.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_bstar.tex ({len(lines)} rows, B={d['B']})")
    runs_table()
    live_table()
    time_table()
    corrob_table()
    curves_table()
    loss_table()
    floor_table()
    perq_table()
    review_stats()
    round5_table()
    gate_table()
    gate2_table()
    live3_table()
    live4_table()
    posthoc2_table()
    live5_macros()
    posthoc3_macros()
    review3_tables()
    review4_macros()
    kbs_macros()
    live6_tables()
    replay6_table()
    posthoc6b_tables()


if __name__ == "__main__":
    main()
