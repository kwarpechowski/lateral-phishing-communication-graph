# -*- coding: utf-8 -*-
"""R9: prune (a) benign dedup junk, (b) stale RetryError/APIConnection failed
entries -- LightRAG skips re-queue for known-failed content hashes, so these
docs never recover unless the entry is removed (fresh insert re-processes;
extraction is LLM-cached)."""
import json
from pathlib import Path

WORK = Path(__file__).resolve().parent / "r8_work"
for d in sorted(WORK.glob("index_*_r9")):
    p = d / "kv_store_doc_status.json"
    if not p.exists():
        continue
    st = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    n_junk = n_stale = 0
    for k, v in st.items():
        err = str(v.get("error_msg", ""))
        if v.get("status") == "failed":
            if "already exists" in err:
                n_junk += 1
                continue
            if "RetryError" in err or "APIConnection" in err or "APITimeout" in err:
                n_stale += 1
                continue
        out[k] = v
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"{d.name}: {len(st)} -> {len(out)} (-{n_junk} junk, -{n_stale} stale-failed), "
          f"{p.stat().st_size // 1048576} MB", flush=True)
print("done")
