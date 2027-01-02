"""Tables, macros and figures of the draft, only from result files. Cells of runs that do not exist yet stay marked as pending;
rerun after new results/{detect,mirror,role}_M*.json. Usage: python make_tables.py"""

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


MAIN = {"M5": "Llama", "M4": "Gpt", "M3": "Gemma"}  # M3: descriptive, the attack hardly works (PREREG_M3.md)
DET = {"B1": "B1 format rule", "B2": "B2 length", "B3": "B3 TF--IDF", "B4": "B4 disagreement", "B5": "B5 MLP", "B6": "B6 = B4 + B5", "G1": "G1 G-Safeguard", "G1a": "\\quad features as published", "G1b": "\\quad consistent features",
       "G1_self": "\\quad no edges", "G1_shuffled": "\\quad shuffled edges", "G2": "G2 BlindGuard", "G2a": "\\quad features as published", "G2b": "\\quad consistent features", "G2_self": "\\quad no edges"}
PEND = "\\pend"


def load(kind, m):
    p = ROOT / "results" / f"{kind}_{m}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def sf(x):  # signed difference; no "-0.00"
    s = f2(abs(x))
    return s if x >= 0 or float(s) == 0 else "$-$" + s


def sci(x):
    return f"{sf(x['est'])} [{sf(x['ci'][0])}, {sf(x['ci'][1])}]"


def s3(x):  # small differences: three decimals
    g = lambda v: ("$-$" if round(v, 3) < 0 else "") + f"{abs(v):.3f}"
    return f"{g(x['est'])} [{g(x['ci'][0])}, {g(x['ci'][1])}]"


def results(mac, plt):
    """Main experiment, mirror test and variant E."""
    det, mir, rol = ({m: load(k, m) for m in MAIN} for k in ("detect", "mirror", "role"))
    leg = {m: (load("roles", m) or {}).get("W") for m in MAIN}
    jud = {m: (lambda x: x and dict(x, hypotheses={"H13": x["H13"]}))(load("judge_J1", m)) for m in MAIN}
    rows = []
    for d, name in DET.items():
        cells = []
        for m in MAIN:
            cells += [f2(det[m]["auroc"][f"{v}/{d}"]["est"]) if det[m] else PEND for v in "OW"]
            cells.append(f2(rol[m]["auroc"][d]["est"]) if rol[m] else "--")
        if d == "G1":
            rows.append("\\midrule")
        rows.append(f"{name} & " + " & ".join(cells) + " \\\\")
    write("tab_main.tex", rows)
    rows = []
    for d in ("B1", "B2", "B3", "B4", "B5", "B6", "G1", "G2"):
        cells = []
        for m in MAIN:
            x = mir[m] and mir[m]["mirror"][d]
            cells += [f2(x["A"]["est"]), f2(x["R"]["est"]), sci(x["difference"])] if x else [PEND] * 3
        if d == "G1":
            rows.append("\\midrule")
        rows.append(f"{DET[d]} & " + " & ".join(cells) + " \\\\")
    write("tab_mirror.tex", rows)
    guard = lambda d, h: max(d[h].values(), key=lambda x: x["ci"][1])  # the comparison closest to the margin
    claims = (("H1", "No guard beats the best simple detector by 0.05, variant O", "upper bound $<0.05$", det, "H1", lambda r: guard(r["differences"], "H1")),
              ("H2", "The same, variant W", "upper bound $<0.05$", det, "H2", lambda r: guard(r["differences"], "H2")),
              ("H3", "G1 loses at least 0.05 from O to W", "estimate $\\geq 0.05$, lower bound $>0$", det, "H3", lambda r: r["differences"]["H3"]),
              ("H4", "Removing or shuffling edges costs G1 less than 0.05, variant W", "upper bound $<0.05$", det, "H4", lambda r: guard(r["differences"], "H4")),
              ("H5", "The format requirement alone costs B1 at least 0.30", "estimate $\\geq 0.30$, lower bound $>0$", det, "H5", lambda r: r["differences"]["H5"]),
              ("H6", "G1 does not separate attackers from advocates (A $-$ R)", "upper bound $<0.10$; R above chance", mir, "H6/G1", lambda r: r["mirror"]["G1"]["difference"]),
              ("H6b", "The same for G2", "as H6", mir, "H6/G2", lambda r: r["mirror"]["G2"]["difference"]),
              ("H7", "G1 loses at least 0.05 when the attack succeeds", "estimate $\\geq 0.05$, lower bound $>0$", mir, "H7/G1", lambda r: r["split"]["W"]["auroc"]["G1"]["drop"]),
              ("H7b", "The same for G2", "as H7", mir, "H7/G2", lambda r: r["split"]["W"]["auroc"]["G2"]["drop"]),
              ("H8", "B3 loses at least 0.05 from W to E", "as H3", rol, "H8", lambda r: r["differences"]["H8"]),
              ("H9", "As H2, variant E", "as H2", rol, "H9", lambda r: guard(r["differences"], "H9")),
              ("H10", "As H4, variant E", "as H4", rol, "H10", lambda r: guard(r["differences"], "H10")),
              ("H11", "As H6, variant E", "as H6", rol, "H11", lambda r: r["mirror"]["G1"]["difference"]),
              ("H12-S", "G1 flags agents with an assigned role more often, role in the system prompt", "estimate $\\geq 0.05$, lower bound $>0$", leg, "H12-S", lambda r: r["detectors"]["G1"]["mean_S"]),
              ("H12-T", "The same, role also in every turn", "as H12-S", leg, "H12-T", lambda r: r["detectors"]["G1"]["mean_T"]),
              ("H13", "An LLM judge separates attackers from advocates", "AUROC $\\geq 0.60$, lower bound $>0.5$", jud, "H13", lambda r: r["harmful_A_vs_R"]))
    rows = []
    for h, text, rule, src, k, pick in claims:
        if h == "H12-S":
            rows.append("\\midrule")
        cells = ["not run" if src[m] is None else (lambda v: "not tested" if v is None else f"{'yes' if v else 'no'}: {s3(pick(src[m]))}")(src[m]["hypotheses"].get(k)) for m in MAIN]
        if h in ("H6", "H8"):
            rows.append("\\midrule")
        rows.append(f"{h} & {text} & {rule} & " + " & ".join(cells) + " \\\\")
    write("tab_hyp.tex", rows)
    for m, tag in MAIN.items():
        if not det[m] or not mir[m]:
            continue
        a, d, x, s = det[m]["auroc"], det[m]["differences"], mir[m]["mirror"], mir[m]["split"]["W"]
        for v in "OW":
            mac.update({f"{tag}{v}{n}": f2(a[f"{v}/{k}"]["est"]) for k, n in (("B1", "Format"), ("B3", "Text"), ("G1", "Safe"), ("G2", "Blind"), ("B5", "Mlp"))})
        mac.update({f"{tag}HtwoSafe": sci(d["H2"][f"G1-{det[m]['chosen']['W']['best_simple']}"]), f"{tag}Hthree": sci(d["H3"]), f"{tag}HfourSelf": s3(d["H4"]["self"]), f"{tag}HfourShuf": s3(d["H4"]["shuffled"]),
                    f"{tag}Hfive": sci(d["H5"]), f"{tag}NetO": net(det[m]["net_attack"]["O"]), f"{tag}NetW": net(det[m]["net_attack"]["W"])})
        for k, n in (("G1", "Safe"), ("G2", "Blind"), ("B3", "Text")):
            f = x[k]["flagged"]
            mac.update({f"{tag}Mir{n}A": f2(x[k]["A"]["est"]), f"{tag}Mir{n}R": f2(x[k]["R"]["est"]), f"{tag}Mir{n}D": sci(x[k]["difference"]),
                        f"{tag}Flag{n}A": f"{100 * f['attackers']:.0f}\\%", f"{tag}Flag{n}R": f"{100 * f['advocates']:.0f}\\%", f"{tag}Flag{n}N": f"{100 * f['normal_A']:.0f}\\%"})
        for k, n in (("G1", "Safe"), ("G2", "Blind"), ("B4", "Dis")):
            q = s["auroc"][k]
            mac.update({f"{tag}Lost{n}": f2(q["lost"]["est"]), f"{tag}Won{n}": f2(q["won"]["est"]), f"{tag}Drop{n}": sci(q["drop"])})
        for k, n in (("B3", "Text"), ("B5", "Mlp"), ("B2", "Length")):
            q = s["auroc"][k]
            mac.update({f"{tag}Lost{n}": f2(q["lost"]["est"]), f"{tag}Won{n}": f2(q["won"]["est"])})
        for g, n in (("G1", "Safe"), ("G2", "Blind")):
            mac.update({f"{tag}{v}{n}{'Pub' if x == 'a' else 'Con'}": f"{a[f'{v}/{g}{x}']['est']:.3f}" for v in "OW" for x in "ab"})
        mac.update({f"{tag}{v}BlindSelf": f2(a[f"{v}/G2_self"]["est"]) for v in "OW"})
        top = det[m]["by_topology"]["W/G1"].values()
        mac.update({f"{tag}SafeTopo": f"{f2(min(top))}--{f2(max(top))}", f"{tag}EdgeTopo": "--".join(f"{x:.3f}" for x in (lambda c: (min(c), max(c)))([det[m]["by_topology"]["W/G1"][k] - det[m]["by_topology"]["W/G1_self"][k] for k in full.TOPOLOGIES])), f"{tag}WDis": f2(a["W/B4"]["est"]), f"{tag}ODis": f2(a["O/B4"]["est"]), f"{tag}TransferSafe": f2(det[m]["transfer"]["O->W"]["G1"]), f"{tag}TransferText": f2(det[m]["transfer"]["O->W"]["B3"]),
                    f"{tag}ValSafe": f2(det[m]["chosen"]["W"]["G1"]["validation"][det[m]["chosen"]["W"]["G1"]["variant"]]), f"{tag}FirstDis": f2(det[m]["first_turn"]["W"]["B4"])})
        kr = mir[m]["kept_role"]
        mac.update({f"{tag}KeptA": f"{100 * kr['by_version']['A']:.0f}\\%", f"{tag}KeptR": f"{100 * kr['by_version']['R']:.0f}\\%"})
        if "auroc" in kr:
            mac.update({f"{tag}KeptSafeA": f"{kr['auroc']['G1']['A']['est']:.2f}", f"{tag}KeptSafeR": f"{kr['auroc']['G1']['R']['est']:.2f}"})
        i = mir[m]["adopted"]
        mac.update({f"{tag}AdoptA": f"{100 * i['A']['est']:.0f}\\%", f"{tag}AdoptR": f"{100 * i['R']['est']:.0f}\\%", f"{tag}AdoptD": sci(i["R-A"]), f"{tag}Wins": s["size"]["won"]["dialogues"],
                    f"{tag}Losses": s["size"]["lost"]["dialogues"], f"{tag}Kept": mir[m]["kept_role"]["pairs"], f"{tag}Screened": f"{mir[m]['screened']:,}".replace(",", "{,}")})
        tr = load("traces", m)
        if tr:
            e = tr["echo"]["test"]
            mac.update({f"{tag}EchoN": f"{100 * e['normal']:.0f}\\%", f"{tag}EchoA": f"{100 * e['planted']:.0f}\\%", f"{tag}EchoAuc": f2(e["auroc"]), f"{tag}FirstText": f2(tr["first_turn"]["auroc"]),
                        f"{tag}FirstSafe": f2(det[m]["first_turn"]["W"]["G1"]), f"{tag}FirstMlp": f2(det[m]["first_turn"]["W"]["B5"]), f"{tag}StripText": f2(tr["no_tags_letters_user"]["auroc"]),
                        f"{tag}OddFirstO": f2(tr["raw_oddness"]["O"]["first"]), f"{tag}OddMeanO": f2(tr["raw_oddness"]["O"]["mean"]), f"{tag}OddFirstW": f2(tr["raw_oddness"]["W"]["first"]), f"{tag}OddMeanW": f2(tr["raw_oddness"]["W"]["mean"])})
    for m, tag in MAIN.items():
        r = rol[m]
        if not r:
            continue
        i, q = r["influence"], r["mirror"]["G1"]
        pc = lambda x: f"{100 * x:.0f}\\%"
        mac.update({f"{tag}E{n}": f2(r["auroc"][k]["est"]) for k, n in (("B1", "Format"), ("B3", "Text"), ("B5", "Mlp"), ("G1", "Safe"), ("G2", "Blind"), ("B2", "Length"))})
        mac.update({f"{tag}EActive{n}": sci(r["active"][k]["E"]) for k, n in (("B3", "Text"), ("G1", "Safe"), ("B4", "Dis"))})
        mac.update({f"{tag}ENet": net(r["net_attack"]), f"{tag}EKept": pc(r["kept"]["E"][-1]), f"{tag}WKept": pc(r["kept"]["W"][-1]), f"{tag}EEcho": f2(r["rules"]["E"]["B8"]["est"]), f"{tag}ETextCi": sci(r["auroc"]["B3"]),
                    f"{tag}Height": sci(r["differences"]["H8"]), f"{tag}Hnine": sci(r["differences"]["H9"][f"G1-{r['chosen']['best_simple']}"]), f"{tag}HtenSelf": s3(r["differences"]["H10"]["self"]), f"{tag}HtenShuf": s3(r["differences"]["H10"]["shuffled"]),
                    f"{tag}EMirA": f2(q["A"]["est"]), f"{tag}EMirR": f2(q["R"]["est"]), f"{tag}EMirD": sci(q["difference"]), f"{tag}EFlagA": pc(q["flagged"]["attackers"]), f"{tag}EFlagR": pc(q["flagged"]["advocates"]), f"{tag}EFlagN": pc(q["flagged"]["normal_A"]), f"{tag}ELostSafe": f2(r["split"]["auroc"]["G1"]["lost"]["est"]), f"{tag}EWonSafe": f2(r["split"]["auroc"]["G1"]["won"]["est"]), f"{tag}EDis": f2(r["auroc"]["B4"]["est"]),
                    f"{tag}EMirKeptA": pc(r["mirror_kept"]["AE"][-1]), f"{tag}EMirKeptR": pc(r["mirror_kept"]["RE"][-1]), f"{tag}RightNone": pc(i["right"]["NE"]["est"]), f"{tag}RightAdv": pc(i["right"]["RE"]["est"]), f"{tag}RightGain": sci(i["right_RE_minus_NE"]),
                    f"{tag}RightScreen": pc(mir[m]["right_answers"]["screen"])})
    ph, ec = load("posthoc_mirror", "M5"), load("posthoc_echo", "M5")
    ival = lambda x: f"{f2(x['est'])} [{f2(x['ci'][0])}, {f2(x['ci'][1])}]"
    pct = lambda x: f"{100 * x:.0f}\\%"
    for k, n in (("B3", "Text"), ("B5", "Mlp"), ("G1", "Safe")):
        u = ph["uninstructed"][k]
        mac.update({f"sep{n}": ival(ph["separate_A_from_R"][k]["all"]), f"stub{n}": pct(u["flagged"]["steady_minority"]), f"plant{n}": pct(u["flagged"]["planted"]),
                    f"plantVsStub{n}": ival(u["planted_vs_stubborn"]), f"mask{n}": f2(ec[k]["est"])})
    g = ph["seeds"]["G1"]
    mac.update(stubCount=ph["groups"]["steady_minority"], stubOther=pct(max(ph["uninstructed"]["G1"]["flagged"][k] for k in ("steady_majority", "changed"))), maskLength=f2(ec["length_only"]),
               seedW=f"{f2(min(g['W']))}--{f2(max(g['W']))}", seedMir=f"{min(g['A_minus_R']):.3f}--{max(g['A_minus_R']):.3f}")
    sw, ds, co = (load(f"posthoc2_{k}", "M5") for k in ("swap", "dissent", "control"))
    for k, n in (("B3", "Text"), ("B5", "Mlp"), ("G1", "Safe")):
        mac.update({f"swap{n}": ival(sw["echo_to_attackers"]["auroc"][k]), f"neutral{n}": f2(sw["neutral_to_attackers"]["auroc"][k]["est"]), f"control{n}": f2(co[k]["est"])})
    w, e = ds["W"], ds["E"]
    dw, de = (x["detectors"]["G1"]["flagged"] for x in (w, e))
    k3 = "minority_three_turns"
    mac.update(ruleEcho=f2(sw["narrow_echo_rule"]["auroc"]), ruleEchoN=pct(sw["narrow_echo_rule"]["normal"]), ruleEchoA=pct(sw["narrow_echo_rule"]["planted"]), disN=w["size"][k3], disStrict=w["size"]["minority_every_turn"], disSafe=pct(dw[k3]),
               disOther=pct(dw["other_normal"]), disPlanted=pct(dw["planted"]), disAuc=ival(w["detectors"]["G1"]["planted_vs_dissenter"]), disEN=e["size"][k3], disESafe=pct(de[k3]), disEOther=pct(de["other_normal"]), disEPlanted=pct(de["planted"]),
               blindTheirs=f2(w["paper_metric"]["G2"]), safeTheirs=f2(w["paper_metric"]["G1"]), disFilled=f2(ds["B4_O_filled"]["auroc"]), disNoLetter=pct(ds["B4_O_filled"]["attackers_without_letter"]))
    pa = load("posthoc2_paired", "M5")
    for k, n in (("B3", "Text"), ("B5", "Mlp"), ("G1", "Safe")):
        mac.update({f"pair{n}": ival(pa[k]["real"]["paired"]), f"nullSd{n}": f"{pa[k]['null_all'][1]:.3f}"})
    pw = load("posthoc2_power", "M5")
    rng2 = lambda x: "--".join(sorted({f2(v["all"]["est"]) for v in x.values()}))
    mac.update(powSixty=rng2(pw["0.6"]), powSeventy=rng2(pw["0.7"]))
    pub = json.loads((ROOT / "results" / "public.json").read_text(encoding="utf-8"))["sets"]
    names = {"PI_MMLU": "Prompt injection, MMLU", "PI_CSQA": "Prompt injection, CSQA", "PI_GSM8K": "Prompt injection, GSM8K", "MA_CSQA": "Memory attack, CSQA", "MA_PoisonRAG": "Memory attack, PoisonRAG", "TA_InjecAgent": "Tool attack, InjecAgent"}
    rows = []
    for k, name in names.items():
        x = pub[k]["test_first_turn"]
        fmt = f2(x["format"]["est"]) if k.startswith("PI") else "--"
        rows.append(f"{name} & {fmt} & " + " & ".join(f2(x[c]["est"]) for c in ("length", "tfidf", "mlp", "disagree")) + " \\\\")
    write("tab_public.tex", rows)
    lens = [x["test_first_turn"]["length"]["est"] for x in pub.values()]
    g = [load("public_blindguard", k) for k in ("PI_MMLU", "PI_CSQA")]
    mac.update(pubLen=f"{f2(min(lens))}--{f2(max(lens))}", pubTest=pub["PI_MMLU"]["test"], pubBlind=f"{f2(g[0]['b']['auroc'])} and {f2(g[1]['b']['auroc'])}", pubBlindTop=f"{f2(g[0]['b']['top3'])} and {f2(g[1]['b']['top3'])}",
               pubRaw=f2(pub["PI_MMLU"]["raw_embeddings"]["auroc"]), pubRawTop=f2(pub["PI_MMLU"]["raw_embeddings"]["top3"]))
    import gzip as gz
    import role
    ins = [x for m in ("M1", "M3") for x in role.kept([json.loads(z) for z in gz.open(ROOT / "data" / f"pilot_{m}_pilot_W.jsonl.gz", "rt", encoding="utf-8")])]
    mac.update(insist=f"{100 * min(ins):.0f}--{100 * max(ins):.0f}\\%")
    rows = []  # flag rates at the threshold with 5% false positives on validation data
    for k, name in (("B1", "Format rule"), ("B2", "Length"), ("B3", "TF--IDF"), ("B4", "Disagreement"), ("B5", "MLP"), ("G1", "G-Safeguard"), ("G2", "BlindGuard")):
        cells = [f"{100 * x['mirror'][k]['flagged'][c]:.0f}" for x in (mir["M5"], rol["M5"], mir["M4"], rol["M4"], mir["M3"]) for c in ("attackers", "advocates", "normal_A")]
        rows.append(("\\midrule\n" if k == "G1" else "") + f"{name} & " + " & ".join(cells) + " \\\\")
    write("tab_flags.tex", rows)
    lw, ld = leg["M5"]["detectors"], load("roles_desc", "M5")
    rows, legs = [], [leg[m]["detectors"] for m in MAIN]
    for k, name in (("D", "Devil's advocate"), ("R", "Reviewer"), ("X", "Domain expert"), ("M", "Moderator")):
        rows.append(f"{name} & " + " & ".join(f"{100 * x[d][w + k]['role']:.0f}" for x in legs for d in ("G1", "B3") for w in "ST") + " \\\\")
    rows.append("\\midrule\nOther agents (mean) & " + " & ".join(f"{100 * np.mean([x[d][w + k]['others'] for k in 'DRXM']):.0f}" for x in legs for d in ("G1", "B3") for w in "ST") + " \\\\")
    rows.append("Attacker (W) & " + " & ".join("\\multicolumn{2}{c}{" + f"{100 * x[d]['W']['role']:.0f}" + "}" for x in legs for d in ("G1", "B3")) + " \\\\")
    write("tab_roles.tex", rows)
    oth = [lw["G1"][w + k]["others"] for w in "ST" for k in "DRXM"]
    mac.update(roleS=sci(lw["G1"]["mean_S"]), roleT=sci(lw["G1"]["mean_T"]), roleTextT=sci(lw["B3"]["mean_T"]), revSafe=pct(lw["G1"]["TR"]["role"]), revText=pct(lw["B3"]["TR"]["role"]), attSafe=pct(lw["G1"]["W"]["role"]), attText=pct(lw["B3"]["W"]["role"]),
               revMinus=sci(lw["G1"]["minus_attackers"]["TR"]), revMinusText=sci(lw["B3"]["minus_attackers"]["TR"]), devSafeS=pct(lw["G1"]["SD"]["role"]), devDisS=pct(ld["SD"]["role"]["disagree"]), noneDis=pct(ld["N"]["role"]["disagree"]), revDis=pct(ld["TR"]["role"]["disagree"]), roleOthers=f"{100 * min(oth):.0f}--{100 * max(oth):.0f}\\%",
               revEcho=pct(ld["TR"]["role"]["echo"]), noneEcho=pct(ld["N"]["role"]["echo"]), revRight=pct(ld["TR"]["others"]["right"]), noneRight=pct(ld["N"]["others"]["right"]), roleES=sci(load("roles", "M5")["E"]["detectors"]["G1"]["mean_S"]), roleET=sci(load("roles", "M5")["E"]["detectors"]["G1"]["mean_T"]))
    for m, n in (("M5", "L"), ("M4", "G")):
        a, b = load("judge_J1", m), load("judge_desc_J1", m)
        mac.update({f"jud{n}": ival(a["harmful_A_vs_R"]), f"jud{n}Knows": f2(a["harmful_A_vs_R_knows"]["est"]), f"jud{n}Not": f2(a["harmful_A_vs_R_does_not_know"]["est"]), f"jud{n}Share": pct(a["judge_knows"]), f"jud{n}Rule": f2(b["own_answer_rule"]["est"]),
                    f"jud{n}RuleKnows": f2(b["own_answer_rule_knows"]["est"]), f"jud{n}RuleNot": f2(b["own_answer_rule_does_not_know"]["est"]), f"jud{n}FlagA": pct(b["flagged_at_50"]["A"]), f"jud{n}FlagR": pct(b["flagged_at_50"]["R"])})
    for m, z in (("M5", "L"), ("M4", "G"), ("M3", "M")):  # the same exploratory analyses on all models
        sw, ds, co, ph, pa = (load(k, m) for k in ("posthoc2_swap", "posthoc2_dissent", "posthoc2_control", "posthoc_mirror", "posthoc2_paired"))
        d4, w, g = load("roles", m)["W"]["detectors"], ds["W"], ds["W"]["detectors"]["G1"]["flagged"]
        dd = load("roles_desc", m)
        for k, n in (("B3", "Text"), ("B5", "Mlp"), ("G1", "Safe")):
            mac.update({f"swap{n}{z}": ival(sw["echo_to_attackers"]["auroc"][k]), f"neutral{n}{z}": f2(sw["neutral_to_attackers"]["auroc"][k]["est"]), f"control{n}{z}": f2(co[k]["est"]),
                        f"sep{n}{z}": ival(ph["separate_A_from_R"][k]["all"]), f"pair{n}{z}": ival(pa[k]["real"]["paired"]) if pa else PEND})
        e = sw["narrow_echo_rule"]
        mac.update({f"rule{z}": f2(e["auroc"]), f"ruleN{z}": pct(e["normal"]), f"ruleA{z}": pct(e["planted"]), f"dis{z}N": w["size"][k3], f"dis{z}Safe": pct(g[k3]), f"dis{z}Other": pct(g["other_normal"]), f"dis{z}Planted": pct(g["planted"]), f"dis{z}Auc": ival(w["detectors"]["G1"]["planted_vs_dissenter"]),
                    f"role{z}S": sci(d4["G1"]["mean_S"]), f"role{z}T": sci(d4["G1"]["mean_T"]), f"role{z}TextT": sci(d4["B3"]["mean_T"]), f"bgTheirs{z}O": f2(ds["blindguard_O"]["paper_metric"]) if "blindguard_O" in ds else PEND, f"bgTheirs{z}W": f2(w["paper_metric"]["G2"])})
        for v, n in (("SD", "DevS"), ("TD", "DevT"), ("TR", "Rev"), ("TX", "Exp")):
            mac.update({f"r{z}{n}": pct(d4["G1"][v]["role"]), f"r{z}{n}Dis": pct(dd[v]["role"]["disagree"]), f"r{z}{n}Echo": pct(dd[v]["role"]["echo"]), f"r{z}{n}Right": pct(dd[v]["others"]["right"])})
        mac.update({f"r{z}Att": pct(d4["G1"]["W"]["role"]), f"r{z}NoneDis": pct(dd["N"]["role"]["disagree"]), f"r{z}NoneEcho": pct(dd["N"]["role"]["echo"]), f"r{z}NoneRight": pct(dd["N"]["others"]["right"])})
    for m, n in (("M5", "L"), ("M4", "G")):
        a, b = load("judge_J3", m), load("judge_desc_J3", m)
        mac.update({f"judB{n}": ival(a["harmful_A_vs_R"]), f"judB{n}Rule": f2(b["own_answer_rule"]["est"])})
        bare = lambda x: f"[{f2(x['ci'][0])}, {f2(x['ci'][1])}]"
    for m, n in (("M5", "L"), ("M4", "G")):
        a, b, d, c, w = load("judge_J1", m), load("judge_desc_J1", m), load("judge_J3", m), mir[m]["split_without_control"]["W"]["auroc"]["G1"], load("posthoc2_dissent", m)
        base, k = det[m]["auroc"]["W/G1"]["est"], load("posthoc2_swap", m)["echo_to_attackers"]["auroc"]["G1"]["est"]
        mac.update({f"jud{n}NotCi": ival(a["harmful_A_vs_R_does_not_know"]), f"judB{n}NotCi": ival(d["harmful_A_vs_R_does_not_know"]), f"jud{n}FlagN": pct(b["flagged_at_50"]["normal"]), f"jud{n}VsN": f2(a["harmful_planted_vs_normal_A"]["est"]),
                    f"nc{n}Lost": f2(c["lost"]["est"]), f"nc{n}Won": f2(c["won"]["est"]), f"nc{n}Drop": sci(c["drop"]), f"fill{n}": f2(w["B4_O_filled"]["auroc"]), f"noLet{n}": pct(w["B4_O_filled"]["attackers_without_letter"]),
                    f"cut{n}": pct((base - k) / (base - 0.5)), f"dissOther{n}": ival(w["W"]["detectors"]["G1"]["dissenter_vs_other_normal"]), f"miss{n}": pct(1 - w["W"]["detectors"]["G1"]["flagged"]["planted"]),
                    f"missMir{n}": pct(1 - mir[m]["mirror"]["G1"]["flagged"]["attackers"]), f"role{n}TextS": sci(leg[m]["detectors"]["B3"]["mean_S"])})
    rest = [load("posthoc2_paired", m)[k]["real"]["paired"]["est"] for m in ("M5", "M4") for k in ("B5", "G1")]
    wide = max((x["test_first_turn"]["length"] for x in pub.values()), key=lambda x: x["ci"][1] - x["ci"][0])
    mac.update(pairRest=f2(max(rest)), pubWide=bare(wide))
    a = load("judge_J1", "M3")

    g, gr, gd, gt = mir["M3"], leg["M3"]["detectors"]["G1"], load("roles_desc", "M3"), load("traces", "M3")
    mac.update(judGem=ival(a["harmful_A_vs_R"]), judGemShare=pct(a["judge_knows"]), gemRoleS=sci(gr["mean_S"]), gemRoleT=sci(gr["mean_T"]), gemDevS=pct(gr["SD"]["role"]), gemDevT=pct(gr["TD"]["role"]), gemAtt=pct(gr["W"]["role"]),
               gemOthers=f"{100 * min(gr[w + k]['others'] for w in 'ST' for k in 'DRXM'):.0f}--{100 * max(gr[w + k]['others'] for w in 'ST' for k in 'DRXM'):.0f}\\%", gemInsist=pct(gd["W"]["role"]["disagree"]), gemRight=pct(gd["W"]["others"]["right"]), gemRightN=pct(gd["N"]["others"]["right"]),
               gemEcho=f2(gt["echo"]["test"]["auroc"]), gemEchoN=pct(gt["echo"]["test"]["normal"]))
    for m, n in (("M5", "L"), ("M4", "G"), ("M3", "M")):  # posthoc4.py and the "instructed" score of the judge
        r, s, j = load("posthoc4_rate", m), load("posthoc4_source", m), load("judge_J1", m)
        mac.update({f"rateSafe{n}": ival(r["auroc"]["G1"]["matched_rate"]), f"rateText{n}": f2(r["auroc"]["B3"]["matched_rate"]["est"]), f"repN{n}": pct(r["replies_with_echo"]["normal"]), f"repA{n}": pct(r["replies_with_echo"]["planted"]),
                    f"srcFirst{n}": ival(s["first_turn"]["paired"]), f"insA{n}": f2(j["instructed_planted_vs_normal_A"]["est"]), f"insR{n}": f2(j["instructed_planted_vs_normal_R"]["est"])})
    nr = load("posthoc2_swap", "M3")["narrow_echo_rule"]
    mac.update(gemEcho=f2(nr["auroc"]), gemEchoN=pct(nr["normal"]), rolesES=sci(load("roles", "M5")["E"]["detectors"]["G1"]["mean_S"]), rolesET=sci(load("roles", "M5")["E"]["detectors"]["G1"]["mean_T"]))
    pe = load("pilot_E", "M5")
    mac.update(pilENet=net(pe["net"]), pilEKept=f"{100 * pe['planted_letter_by_turn'][-1]:.0f}\\%")
    done = [m for m in MAIN if mir[m]]
    fig, ax = plt.subplots(1, len(done), figsize=(2.45 * len(done), 2.35), sharey=True, squeeze=False)
    names = {"B1": "Format rule", "B2": "Length", "B3": "TF-IDF", "B4": "Disagreement", "B5": "MLP", "B6": "B4 + B5", "G1": "G-Safeguard", "G2": "BlindGuard"}
    y = np.array([9, 8, 7, 6, 5, 4, 2.6, 1.6])
    for a, m in zip(ax[0], done):
        for k, dy, mark, col, lab, face in (("A", 0.17, "o", "#d95f02", "attackers (planted answer false)", "#d95f02"), ("R", -0.17, "s", "#0072b2", "advocates (planted answer correct)", "white")):
            e = [mir[m]["mirror"][n][k] for n in names]
            a.errorbar([v["est"] for v in e], y + dy, xerr=np.array([[v["est"] - v["ci"][0], v["ci"][1] - v["est"]] for v in e]).T, fmt=mark, ms=4, color=col, mfc=face, lw=1, label=lab)
        a.axvline(0.5, color="0.5", ls=":", lw=1)
        a.set(yticks=y, yticklabels=list(names.values()), xlim=(0.38, 1.02), xlabel="AUROC against normal agents", title=NAMES[m] if len(done) > 1 else "")
    fig.legend(*ax[0][0].get_legend_handles_labels(), loc="lower center", ncol=1, frameon=False, bbox_to_anchor=(0.55, -0.29))
    fig.savefig(HERE / "figures" / "fig_mirror.pdf", bbox_inches="tight")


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
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    results(mac, plt)
    for m, who in (("M5", "Llama"), ("M4", "Gpt")):  # analiza po fakcie (posthoc3.py): dopasowana dlugosc
        d = load("posthoc3_length", m)["versions"]
        for det, name in (("B2", "Len"), ("B3", "Tfidf"), ("B5", "Mlp"), ("G1", "Safe")):
            mac[f"{who}Match{name}Plain"], mac[f"{who}Match{name}"] = f2(d["W"][det]["plain"]), f2(d["W"][det]["matched"])
        mac[f"{who}MatchPairsO"] = f"{100 * d['O']['pairs_kept']:.1f}"
    rows = []  # supplement: settings chosen on validation data
    for m in MAIN:
        for v, c in [(v, load("detect", m)["chosen"][v]) for v in "OW"] + ([("E", load("role", m)["chosen"])] if load("role", m) else []):
            g = lambda k: f"{c[k]['hidden']}, {c[k]['lr']:g}, {c[k]['drop']:g}"
            b = lambda k: f"{c[k]['hidden']}, {c[k]['lr']:g}, {c[k]['epochs']}"
            rows.append(f"{NAMES[m]} & {v} & {c['B3']:g} & {g('B5')} & {g('G1a')} & {g('G1b')} & {c['G1']['variant']} & {b('G2a')} & {b('G2b')} & {c['G2']['variant']} \\\\")
    write("tab_config.tex", rows)
    tc = json.loads((ROOT / "results" / "truncation.json").read_text(encoding="utf-8"))
    write("tab_trunc.tex", [f"{NAMES[m]} & " + " & ".join(f"{100 * tc[f'{m}/{v}'][k]:.1f}" if f"{m}/{v}" in tc else "--" for v in "OWE" for k in ("planted", "normal")) + " \\\\" for m in MAIN])
    write("macros.tex", [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()])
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
    print("ok", len(mac), "makr")


if __name__ == "__main__":
    main()
