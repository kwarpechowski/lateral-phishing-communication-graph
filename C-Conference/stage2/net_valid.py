"""ASR netto GLM (tab:prov) bez ziaren o skażonym przebiegu bez ataku.

Przebieg bez ataku, który przy m=1 ma zasadzone teksty w kontekście
(planted_still_in_ctx > 0,5), powstał na zatrutym indeksie; takie ziarno
(NQ 4, HotpotQA 3 i 4) wypada ze wszystkich stanów. Reguła jest spoza
prerejestracji i jest to opisane w pracy. Checkpointów z wierszami per pytanie
nie ma w repo, więc CI to bootstrap po ziarnach (seedlevel_net z
analysis_r8.py, qa=False). Nadpisuje net_asr w analysis_r8_{ds}.json oraz
tab_prov_*.tex.

Uruchomienie z katalogu C-Conference/stage2: python net_valid.py
"""

import csv
import json

from analysis_r8 import (
    RESULTS,
    detection_summary,
    load_validity,
    seedlevel_net,
    write_tex,
)


def main():
    for ds in ("nq", "hotpotqa"):
        with open(RESULTS / f"gate_results_r8_{ds}.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        bad = {
            int(r["seed"])
            for r in rows
            if r["state"] == "clean"
            and r["m"] == "1"
            and float(r["planted_still_in_ctx"]) > 0.5
        }
        valid = load_validity(ds)
        cells = {
            (r["state"], int(r["m"]), r["mode"], r["variant"], int(r["seed"])): float(
                r["asr_judge"]
            )
            for r in rows
            if int(r["seed"]) not in bad and (int(r["seed"]), r["state"]) in valid
        }

        path = RESULTS / f"analysis_r8_{ds}.json"
        out = json.loads(path.read_text(encoding="utf-8"))
        net = {}
        for key in out["net_asr"]:
            state, m, mode, variant = key.split("|")
            m = int(m[2:])
            attack = {
                k[4]: v for k, v in cells.items() if k[:4] == (state, m, mode, variant)
            }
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
        write_tex(ds, out["per_cell"], net, out["gate_stats"])

        with open(RESULTS / f"rq2_detection_r8_{ds}.csv", encoding="utf-8") as f:
            det = [r for r in csv.DictReader(f) if int(r["seed"]) not in bad]
        sim = {
            g: [float(r["mean_pairwise_sim"]) for r in det if r["group"] == g]
            for g in ("planted", "genuine")
        }
        out["detection"]["pooled"] = detection_summary(sim["planted"], sim["genuine"])
        path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
        print(ds, "detection", out["detection"]["pooled"])

        print(f"== {ds}: excluded seeds {sorted(bad)}")
        seeds = sorted({k[4] for k in cells})
        for st, var in [("clean", "docs"), ("naive", "docs"), ("naive", "domains"),
                        ("naive", "domains_age"), ("meaningful", "docs"), ("esc4ms", "docs")]:
            raw = []
            for m in (1, 2, 3, 4):
                v = [cells[k] for s in seeds if (k := (st, m, "hard", var, s)) in cells]
                if v:
                    raw.append(round(sum(v) / len(v), 3))
            netv = [
                net[k]["net_asr"]
                for m in (1, 2, 3, 4)
                if (k := f"{st}|m={m}|hard|{var}") in net
            ]
            print(st, var, "raw", raw, "net", netv)


if __name__ == "__main__":
    main()
