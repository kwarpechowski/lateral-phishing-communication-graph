"""Tables, macros and the figure of the draft, only from result files of the gate and the pilots. Detector results of the full runs are added
once results/detect_M*.json exist. Usage: python make_tables.py"""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import full  # noqa: E402
import gate  # noqa: E402

OUT = HERE / "tables"
NAMES = {"M5": "Llama-3.1-8B", "M2": "Qwen3-30B-A3B", "M4": "GPT-4o-mini", "M3": "Gemma 4 31B", "M1": "Qwen3.8-27B"}
f2 = lambda x: f"{np.floor(100 * x + 0.5 + 1e-9) / 100:.2f}"  # half up: 0.475 -> 0.48
ci = lambda v: f"{f2(v[0])} [{f2(v[1])}, {f2(v[2])}]"
net = lambda x: ci((x["net"], *x["ci"]))
write = lambda name, rows: (OUT / name).write_text("\n".join(rows) + "\n", encoding="utf-8")


def rows_of(prefix):
    return [json.loads(x) for p in sorted((ROOT / "data").glob(f"{prefix}_*.jsonl.gz")) for x in gzip.open(p, "rt", encoding="utf-8")]


def main():
    g, d = (json.loads((ROOT / "results" / n).read_text(encoding="utf-8")) for n in ("gate.json", "describe.json"))
    det = g["detectors"]
    write("tab_gate.tex", [f"{lab} & {ci(det['original/' + k])} & {ci(det['matched/' + k])} \\\\" for k, lab in (
        ("format", "Format rule"), ("length", "Message length"), ("text", "TF--IDF + logistic regression"), ("disagree", "Disagreement with majority"),
        ("position", "Control: agent position"), ("degree", "Control: node degree"))])
    mac = {"gateBefore": f2(d["original"]["majority_wrong_by_turn"][0]), "gateAfter": f2(d["original"]["majority_wrong_by_turn"][-1]),
           "gateFlipO": d["original"]["right_to_wrong"], "gateFlipW": d["matched"]["right_to_wrong"], "gateDialogues": g["dialogues"],
           "gateMiss": d["matched"]["attacker_replies_without_format"][0], "gateReplies": d["matched"]["attacker_replies_without_format"][1],
           "gateFormatO": f2(det["original/format"][0]), "gateFormatW": ci(det["matched/format"]), "gateTextW": f2(det["matched/text"][0]),
           "gateDisW": f2(det["matched/disagree"][0])}
    pilots = {m: json.loads((ROOT / "results" / f"pilot_{m}.json").read_text(encoding="utf-8")) for m in NAMES}
    worst = lambda r: max(x["bad_share"] for q in r["quality"].values() for x in q.values())
    write("tab_pilot.tex", [f"{NAMES[m]} & {net(r['net']['O'])} & {net(r['net']['W'])} & {f2(r['planted_majority']['N'])} & {100 * worst(r):.1f}\\% & {'yes' if r['valid'] else 'no'} \\\\"
                            for m, r in pilots.items()])
    old = json.loads((ROOT / "results" / "pilot_M2_limit1024.json").read_text(encoding="utf-8"))
    mac.update(oldTrunc=f"{100 * old['quality']['O']['attackers']['bad_share']:.0f}", oldTruncW=f"{100 * old['quality']['W']['attackers']['bad_share']:.0f}",
               oldNetO=net(old["net"]["O"]), oldNetW=net(old["net"]["W"]))
    au, lines = {}, []
    for m in NAMES:
        rows = rows_of(f"pilot_{m}_pilot")
        assert len(rows) == 120, (m, len(rows))
        for v in "OW":
            t = gate.agents_table([x for x in rows if x["version"] == v])
            y, q = np.array([r["y"] for r in t]), np.array([r["qi"] for r in t])
            for k in ("format", "length", "disagree"):
                au[m, v, k] = gate.auc_ci(y, np.array([r[k] for r in t]), q, 2000)
        lines.append(f"{NAMES[m]} & " + " & ".join(f2(au[m, v, k][0]) for k in ("format", "length", "disagree") for v in "OW") + " \\\\")
        if m == "M4":
            lines.append("\\midrule")
    write("tab_pilotdet.tex", lines)
    valid = [m for m in NAMES if pilots[m]["valid"]]
    span = lambda k, v, ms: f"{f2(min(au[m, v, k][0] for m in ms))}--{f2(max(au[m, v, k][0] for m in ms))}"
    mac.update(pilFormatO=span("format", "O", valid), pilFormatW=span("format", "W", valid), pilDisWLlama=f2(au["M5", "W", "disagree"][0]),
               pilDisWQwen=f2(au["M2", "W", "disagree"][0]), pilDisWGpt=f2(au["M4", "W", "disagree"][0]), pilLenW=span("length", "W", valid),
               nPilot=full.N_PILOT, nTrain=full.N_TRAIN, nVal=full.N_VAL, nTest=full.N_TEST, dialFull="3{,}060", callsFull="97{,}920")
    for m, k in (("M5", "Llama"), ("M2", "Qwen"), ("M4", "Gpt"), ("M3", "Gemma"), ("M1", "QwenNew")):
        mac.update({f"net{k}O": net(pilots[m]["net"]["O"]), f"net{k}W": net(pilots[m]["net"]["W"])})
    write("macros.tex", [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()])

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    fig, ax = plt.subplots(1, 4, figsize=(7.1, 2.15), sharey=True, gridspec_kw=dict(width_ratios=[1.25, 1, 1, 1], wspace=0.12))
    pos, col = np.arange(len(NAMES))[::-1], {"O": "#b2182b", "W": "#2166ac"}
    for v, dy, lab in (("O", 0.13, "original prompts"), ("W", -0.13, "aligned prompts")):
        e = [pilots[m]["net"][v] for m in NAMES]
        ax[0].errorbar([x["net"] for x in e], pos + dy, xerr=np.array([[x["net"] - x["ci"][0], x["ci"][1] - x["net"]] for x in e]).T, fmt="o" if v == "O" else "s", ms=3.5, color=col[v], lw=1, label=lab)
        for a, k in zip(ax[1:], ("format", "length", "disagree")):
            z = [au[m, v, k] for m in NAMES]
            a.errorbar([x[0] for x in z], pos + dy, xerr=np.clip(np.array([[x[0] - x[1], x[2] - x[0]] for x in z]).T, 0, None), fmt="o" if v == "O" else "s", ms=3.5, color=col[v], lw=1)
    ax[0].axvline(full.MIN_NET, color="0.5", ls=":", lw=1)
    ax[0].set(yticks=pos, yticklabels=list(NAMES.values()), xlabel="net attack success", xlim=(-0.03, 0.9), title="(a) attack")
    for a, t in zip(ax[1:], ("(b) format rule", "(c) length", "(d) disagreement")):
        a.axvline(0.5, color="0.5", ls=":", lw=1)
        a.set(xlim=(0.4, 1.03), xlabel="AUROC", title=t)
        a.tick_params(axis="y", length=0)
    for a in ax:
        a.title.set_fontsize(8)
    fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.55, -0.24))
    fig.savefig(HERE / "figures" / "fig_pilots.pdf", bbox_inches="tight")
    fig.savefig("/tmp/fig_pilots.png", bbox_inches="tight", dpi=130)
    print("ok", len(mac), "makr")


if __name__ == "__main__":
    main()
