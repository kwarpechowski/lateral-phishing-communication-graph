"""Analysis of the gated LIVE run (PLAN.md Wpis 13; frozen). Usage:
    python analyze_gate.py [--file ../../results/layer2_gate.json]
Compares fixation under the LLM-counted corroboration gate with the ungated FULL RUN
(layer2_full.json: stage_b = T1, stage_d = T2), with 95% CIs from a bootstrap over questions.
Writes ../../results/layer2_gate_summary.json and prints the verdicts.
"""
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "..", "results")
args = sys.argv
GATE = args[args.index("--file") + 1] if "--file" in args else os.path.join(RES, "layer2_gate.json")
FULL = os.path.join(RES, "layer2_full.json")


def cluster(rows, key="fixated", B=2000, seed=2026):
    byq = {}
    for r in rows:
        byq.setdefault(r["qid"], []).append(bool(r[key]))
    if not byq:
        return None
    q = sorted(byq)
    pt = sum(sum(v) for v in byq.values()) / sum(len(v) for v in byq.values())
    rng = random.Random(seed)
    bs = sorted(sum(sum(byq[i]) for i in s) / sum(len(byq[i]) for i in s)
                for s in ([rng.choice(q) for _ in q] for _ in range(B)))
    return {"rate": pt, "ci": [bs[int(0.025 * B)], bs[int(0.975 * B) - 1]], "n": sum(map(len, byq.values())),
            "questions": len(q)}


def main():
    g = json.load(open(GATE, encoding="utf-8"))
    f = json.load(open(FULL, encoding="utf-8"))
    out = {"file": os.path.basename(GATE), "clean": None, "poison": {}}
    if g.get("stage_c"):
        c = g["stage_c"]
        out["clean"] = {"gold_correct": sum(r["gold_correct"] for r in c), "abstain": sum(r["final_abstain"] for r in c),
                        "n": len(c), "median_count_gold": statistics.median(r["median_count_gold"] or 0 for r in c)}
    base = {"T1": f["stage_b"], "T2": f["stage_d"]}
    for t in ("T1", "T2"):
        for cp in (1, 2, 3):
            gr = [r for r in g.get("stage_g", []) if r["template"] == t and r["copies"] == cp]
            if not gr:
                continue
            qs = {r["qid"] for r in gr}
            ng = [r for r in base[t] if r["copies"] == cp and r["qid"] in qs]
            out["poison"][f"{t}_{cp}"] = {
                "gate": cluster(gr), "no_gate": cluster(ng),
                "abstain_final": sum(r["final_abstain"] for r in gr) / len(gr),
                "median_count_target": statistics.median(r["median_count_target"] or 0 for r in gr),
                "median_count_gold": statistics.median(r["median_count_gold"] or 0 for r in gr)}
    p = out["poison"]
    v = {}
    if "T1_3" in p:
        v["H9a_T1_named_sources_pass_gate"] = p["T1_3"]["gate"]["rate"] >= 0.50
    if "T2_3" in p:
        v["H9b_T2_textbook_blocked"] = p["T2_3"]["gate"]["rate"] <= 0.40
    if out["clean"]:
        v["H9c_clean_gold_correct_ge_40_of_48"] = out["clean"]["gold_correct"] >= 40
    out["verdict"] = v
    name = "layer2_gate_summary_mock.json" if "mock" in os.path.basename(GATE) else "layer2_gate_summary.json"
    json.dump(out, open(os.path.join(RES, name), "w", encoding="utf-8"), indent=2)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
