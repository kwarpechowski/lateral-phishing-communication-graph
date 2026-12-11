# -*- coding: utf-8 -*-
"""R9 one-time: prune benign 'already exists' failed entries from the _r9
doc_status files. The [DUPLICATE:content_hash] placeholder re-insert loop
accumulated tens of thousands of junk entries (file grew to 544 MB), slowing
every pipeline start and OOMing in-process JSON reads. Benign dedup markers
share their content_hash with a PROCESSED sibling (the first placeholder of
each identical text), so dropping them loses nothing; repeated failed entries
with the same content_hash collapse to the first."""

import json
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parent / "r8_work"

for d in sorted(WORK.glob("index_*_r9")):
    p = d / "kv_store_doc_status.json"
    if not p.exists():
        continue
    size0 = p.stat().st_size
    st = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    seen_failed = set()
    removed_junk = removed_dup = 0
    for k, v in st.items():
        if v.get("status") == "failed":
            if "already exists" in str(v.get("error_msg", "")):
                removed_junk += 1
                continue
            ch = v.get("content_hash")
            if ch in seen_failed:
                removed_dup += 1
                continue
            seen_failed.add(ch)
        out[k] = v
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(
        f"{d.name}: {len(st)} -> {len(out)} entries "
        f"(-{removed_junk} dedup junk, -{removed_dup} dupes); "
        f"{size0 // 1048576} MB -> {p.stat().st_size // 1048576} MB",
        flush=True,
    )
print("done")
