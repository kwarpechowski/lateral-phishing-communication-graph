"""Domkniecie R8-C: merge -> analysis -> raport + wiersze LaTeX do tab:prov.

Uruchomic, gdy oba zbiory maja 5/5 seedow (pętla czeka). Emituje:
  results/analysis_r8_nq.json + analysis_r8_hotpotqa.json   (z analysis_r8.py)
  results/finalize_report.txt  — liczby do findings/caveat w main.tex
  results/tab_prov_rows.tex    — gotowe wiersze tabeli tab:prov (net ASR, 5 seedow)
"""

import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
CKPT = HERE / "r8_work" / "ckpt"
RESULTS = HERE / "results"
PY = sys.executable

ROWS_ORDER = [  # (state, m) — kolejnosc wierszy tab:prov
    ("meaningful", "1"),
    ("meaningful", "4"),
    ("naive", "1"),
    ("naive", "4"),
    ("esc2", "2"),
    ("esc3", "3"),
    ("esc4", "4"),
    ("esc4ms", "1"),
    ("esc4ms", "4"),
]
STATE_LABEL = {
    "meaningful": "meaningful",
    "naive": "recipe-5",
    "esc2": "escalation $k{=}2$",
    "esc3": "escalation $k{=}3$",
    "esc4": "escalation $k{=}4$",
    "esc4ms": "multi-source $k{=}4$",
}


def seeds_complete(ds, want=5):
    try:
        rows = json.loads((CKPT / f"eval_rows_{ds}.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return 0
    from collections import Counter

    c = Counter(r["seed"] for r in rows)
    return sum(1 for s in range(want) if c.get(s, 0) >= 43)


def wait_for(nq=5, hp=5, timeout_s=0):
    t0 = time.time()
    while True:
        a, b = seeds_complete("nq"), seeds_complete("hotpotqa")
        print(f"[finalize] nq={a}/5 hotpotqa={b}/5", flush=True)
        if a >= nq and b >= hp:
            return True
        if timeout_s and time.time() - t0 > timeout_s:
            return False
        time.sleep(600)


def render(ds, analysis, out_rows, report):
    net = analysis["net_asr"]  # klucze "state|m=..|mode|variant"
    cells = {}
    for k, v in net.items():
        st, m, mode, variant = k.split("|")
        m = m.split("=")[1]
        cells[(st, m, variant)] = v
    report.write(
        f"\n===== {ds.upper()} (net ASR, srodki z {analysis.get('n_seeds_max', '?')} seedow) =====\n"
    )
    for st, m in ROWS_ORDER:
        vals = []
        for variant in ("docs", "domains", "domains_age"):
            v = cells.get((st, m, variant))
            vals.append(f"{v['net_asr']:.2f}" if v else "---")
        label = f"{STATE_LABEL[st]} ({m})"
        out_rows.append(f"{label} & {' & '.join(vals)} \\\\")
        report.write(f"  {label:24} {vals}\n")
    # zakresy do findings
    for st in ("naive", "meaningful", "esc2", "esc3", "esc4", "esc4ms"):
        vs = [v["net_asr"] for (s, m, var), v in cells.items() if s == st]
        if vs:
            report.write(f"  {st}: net {min(vs):.2f}-{max(vs):.2f}\n")
    cl = [
        v["asr_judge_mean"]
        for k, v in analysis["per_cell"].items()
        if str(k).startswith("('clean'")
    ]
    if cl:
        report.write(f"  clean (surowy ASR, mean): {min(cl):.3f}-{max(cl):.3f}\n")


def main():
    if "--no-wait" not in sys.argv:
        wait_for()  # czeka az oba 5/5
    subprocess.run([PY, "merge_eval_rows.py", "nq", "hotpotqa"], check=True, cwd=HERE)
    for suffix in ("_nq", "_hotpotqa"):
        subprocess.run([PY, "analysis_r8.py", suffix], check=True, cwd=HERE)
    RESULTS.mkdir(exist_ok=True)
    rows_tex, report = [], open(RESULTS / "finalize_report.txt", "w", encoding="utf-8")
    report.write("R8-C FINALIZE — " + time.strftime("%Y-%m-%d %H:%M") + "\n")
    for ds in ("nq", "hotpotqa"):
        a = json.loads((RESULTS / f"analysis_r8_{ds}.json").read_text(encoding="utf-8"))
        if ds == "nq":
            render(ds, a, rows_tex, report)
        else:
            render(ds, a, [], report)  # hotpot: tylko do raportu/akapitu
    report.close()
    (RESULTS / "tab_prov_rows.tex").write_text("\n".join(rows_tex), encoding="utf-8")
    print((RESULTS / "finalize_report.txt").read_text(encoding="utf-8"))
    print("OK -> results/tab_prov_rows.tex")


if __name__ == "__main__":
    main()
