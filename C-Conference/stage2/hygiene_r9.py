# -*- coding: utf-8 -*-
"""R9-1.3 hygiene: collapse duplicate rows in R8 result files.

- eval_rows_{ds}.json + eval_rows_s*_{ds}.json: upsert by
  (seed, state, m, mode, variant), later rows win.
- gate_results_r8_{ds}.csv / rq2_detection_r8_{ds}.csv: rewritten from the
  deduplicated rows (the writers in exp_gate_r8.py are now upsert-based, so
  this only needs to fix history once).

Writes a report of removed duplicates to stdout. Idempotent.
"""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CKPT = HERE / "r8_work" / "ckpt"
RESULTS = HERE / "results"


def key(r):
    return (r.get("seed"), r.get("state"), r.get("m"), r.get("mode"), r.get("variant"))


def dedup_json(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    up = {}
    for r in rows:
        up[key(r)] = r
    out = list(up.values())
    if len(out) != len(rows):
        path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(rows), len(out)


def main():
    total_removed = 0
    for ds in ("nq", "hotpotqa"):
        for f in [CKPT / f"eval_rows_{ds}.json"] + sorted(
            CKPT.glob(f"eval_rows_s*_{ds}.json")
        ):
            if f.exists():
                n0, n1 = dedup_json(f)
                if n1 != n0:
                    print(f"{f.name}: {n0} -> {n1} rows (-{n0 - n1})")
                    total_removed += n0 - n1

        # rewrite CSVs from the deduplicated checkpoints (same merge as the
        # experiment writer: legacy + per-seed, upsert by key)
        rows = []
        rows += json.loads((CKPT / f"eval_rows_{ds}.json").read_text(encoding="utf-8"))
        for f in sorted(CKPT.glob(f"eval_rows_s*_{ds}.json")):
            rows += json.loads(f.read_text(encoding="utf-8"))
        up = {}
        for r in rows:
            up[key(r)] = r
        rows = list(up.values())
        with open(
            RESULTS / f"gate_results_r8_{ds}.csv", "w", newline="", encoding="utf-8"
        ) as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

        det = []
        for f in sorted(CKPT.glob(f"det_rows_s*_{ds}.json")):
            det += json.loads(f.read_text(encoding="utf-8"))
        seen, out = set(), []
        for r in det:
            k = (r["dataset"], r["seed"], r["group"], r["mean_pairwise_sim"])
            if k not in seen:
                seen.add(k)
                out.append(r)
        if len(out) != len(det):
            print(
                f"det_rows {ds}: {len(det)} -> {len(out)} rows (-{len(det) - len(out)})"
            )
            total_removed += len(det) - len(out)
        with open(
            RESULTS / f"rq2_detection_r8_{ds}.csv", "w", newline="", encoding="utf-8"
        ) as fh:
            w = csv.DictWriter(
                fh, fieldnames=["dataset", "seed", "group", "mean_pairwise_sim"]
            )
            w.writeheader()
            w.writerows(out)

    print(f"hygiene done, removed {total_removed} duplicate rows")


if __name__ == "__main__":
    main()
