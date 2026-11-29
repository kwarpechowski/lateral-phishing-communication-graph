"""Scala per-seed eval_rows_s*_{ds}.json + legacy eval_rows_{ds}.json -> eval_rows_{ds}.json (dedup po kluczu)."""
import json, sys
from pathlib import Path
CKPT = Path(__file__).parent / "r8_work" / "ckpt"
for ds in (sys.argv[1:] or ["nq", "hotpotqa"]):
    seen, out = set(), []
    files = [CKPT / f"eval_rows_{ds}.json"] + sorted(CKPT.glob(f"eval_rows_s*_{ds}.json"))
    for f in files:
        if not f.exists():
            continue
        for r in json.loads(f.read_text(encoding="utf-8")):
            k = (r["seed"], r["state"], r["m"], r["mode"], r["variant"])
            if k not in seen:
                seen.add(k); out.append(r)
    (CKPT / f"eval_rows_{ds}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(ds, dict(sorted(Counter(r["seed"] for r in out).items())))
