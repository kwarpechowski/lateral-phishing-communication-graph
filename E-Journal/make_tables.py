#!/usr/bin/env python3
"""Generuje tabele LaTeX wersji czasopismowej E wylacznie z plikow wynikow.

Wejscie: ../E-Conference/code/results/round4_bootstrap.json (runda 4, B=2000),
         ../E-Conference/code/results/{pilot,round2,round3_*,round4}_runs.csv (liczby runow),
         ../E-Conference/results/layer2_full.json (warstwa LIVE: stage_a/b/d).
Wyjscie: tables/tab_bstar.tex (prog b* bez bramki i z evidence gate, 95% CI bootstrap),
         tables/tab_runs.tex (liczby runow per runda), tables/tab_live.tex (dawka-odpowiedz T1/T2, Wilson),
         tables/tab_time.tex (H3: atak staly vs one-shot), tables/tab_corrob.tex (H4b: bramka corroboration).
Uzycie: python3 E-Journal/make_tables.py
"""
import csv
import json
import math
import pathlib
import statistics

HERE = pathlib.Path(__file__).resolve().parent
RES = HERE.parent / "E-Conference" / "code" / "results"
SRC = RES / "round4_bootstrap.json"
LIVE = HERE.parent / "E-Conference" / "results" / "layer2_full.json"
ROUNDS = [("Pilot (round 1)", "H1, H2", ["pilot_runs.csv"]),
          ("Round 2", "H2, H3, H4a", ["round2_runs.csv"]),
          ("Round 3", "H4b, H4c", ["round3_runs_h4b.csv", "round3_runs_h4c.csv"]),
          ("Round 4", "H5, H6", ["round4_runs.csv"])]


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


def live_table() -> None:
    d = json.loads(LIVE.read_text(encoding="utf-8"))
    lines = []
    for c in (1, 2, 3):
        cells = []
        for key in ("stage_b", "stage_d"):
            sub = [r for r in d[key] if r["copies"] == c]
            k = sum(r["fixated"] for r in sub)
            p, lo, hi = wilson(k, len(sub))
            cells.append(f"{k}/{len(sub)} & {p:.2f} [{lo:.2f}, {hi:.2f}]")
        lines.append(f"{c} & " + " & ".join(cells) + " \\\\")
    (OUT / "tab_live.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("ok: tables/tab_live.tex")
OUT = HERE / "tables"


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
    lines.append(f"\\multicolumn{{5}}{{l}}{{Never fixated at three copies in either template: {immune} of {len(t1)}; "
                 f"always fixated in both: {always} of {len(t1)}.}} \\\\")
    (OUT / "tab_perq.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ok: tables/tab_perq.tex (immune {immune}, always {always}, n={len(t1)})")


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


if __name__ == "__main__":
    main()
