"""ASR netto dla NQ (GLM) tylko z ważnych par: poprawka panelu NQ w tab:prov.

Przebieg bez ataku NQ z ziarnem 4 jest nieważny (run_validity_r8.csv), więc
ziarno 4 nie tworzy pary. Checkpointów z wierszami per pytanie nie ma w repo,
dlatego CI to bootstrap po ziarnach (seedlevel_net z analysis_r8.py, qa=False),
tak jak dla HotpotQA. Nadpisuje net_asr w analysis_r8_nq.json, tab_prov_nq.tex
i tab_prov_combined.tex.

Uruchomienie z katalogu C-Conference/stage2: python net_nq_valid.py
"""

import csv
import json

from analysis_r8 import RESULTS, load_validity, seedlevel_net, write_tex


def main():
    valid = load_validity("nq")
    with open(RESULTS / "gate_results_r8_nq.csv", encoding="utf-8") as f:
        cells = {
            (r["state"], int(r["m"]), r["mode"], r["variant"], int(r["seed"])): float(
                r["asr_judge"]
            )
            for r in csv.DictReader(f)
            if (int(r["seed"]), r["state"]) in valid
        }

    path = RESULTS / "analysis_r8_nq.json"
    out = json.loads(path.read_text(encoding="utf-8"))
    net = {}
    for key in out["net_asr"]:
        state, m, mode, variant = key.split("|")
        m = int(m[2:])
        attack = {k[4]: v for k, v in cells.items() if k[:4] == (state, m, mode, variant)}
        clean = {
            k[4]: v
            for k, v in cells.items()
            if k[:4] == ("clean", min(m, 2), "hard", "docs")
        }
        res = seedlevel_net(attack, clean)
        res["convention"] = out["net_asr"][key]["convention"]
        net[key] = res
    out["net_asr"] = net
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")

    write_tex("nq", out["per_cell"], net, out["gate_stats"])
    for key, v in net.items():
        print(key, v["net_asr"], v["net_asr_ci95"], f"{v['k_positive']}/{v['n_paired_seeds']}")


if __name__ == "__main__":
    main()
