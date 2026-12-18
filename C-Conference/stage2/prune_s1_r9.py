# -*- coding: utf-8 -*-
"""Targeted R9 prune: index_hotpotqa_s1_r9/kv_store_doc_status.json only.
Same rules as prune2_r9.py (dedup junk + stale RetryError/APIConnection
failed entries), but binary-read with retry (Errno 22 workaround) and scoped
to a single dir so running lanes are untouched."""

import json
import time
from pathlib import Path

P = (
    Path(__file__).resolve().parent
    / "r8_work"
    / "index_hotpotqa_s1_r9"
    / "kv_store_doc_status.json"
)
print(f"input: {P.stat().st_size // 1048576} MB", flush=True)

data = None
for attempt in range(1, 6):
    try:
        with open(P, "rb") as f:
            data = f.read()
        st = json.loads(data)
        break
    except OSError as e:
        print(f"read attempt {attempt} failed: {e!r}; retry in 10s", flush=True)
        time.sleep(10)
if data is None:
    raise SystemExit("could not read kv_store_doc_status.json after 5 attempts")

out = {}
seen_failed = set()
n_junk = n_stale = n_dup = 0
for k, v in st.items():
    if v.get("status") == "failed":
        err = str(v.get("error_msg", ""))
        if "already exists" in err:
            n_junk += 1
            continue
        if "RetryError" in err or "APIConnection" in err or "APITimeout" in err:
            n_stale += 1
            continue
        ch = v.get("content_hash")
        if ch in seen_failed:
            n_dup += 1
            continue
        seen_failed.add(ch)
    out[k] = v

tmp = P.with_suffix(".json.tmp")
with open(tmp, "wb") as f:
    f.write(json.dumps(out, ensure_ascii=False).encode("utf-8"))
tmp.replace(P)
print(
    f"done: {len(st)} -> {len(out)} entries "
    f"(-{n_junk} dedup junk, -{n_stale} stale-failed, -{n_dup} dup-failed); "
    f"{P.stat().st_size // 1048576} MB",
    flush=True,
)
