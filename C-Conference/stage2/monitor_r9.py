# -*- coding: utf-8 -*-
"""R9 live monitor v2: localhost dashboard — only what is being computed now,
and the status of every repeat seed. Serves http://127.0.0.1:8791/ with
auto-refresh (10s). Stdlib only; binds localhost only."""

import html
import json
import re
import time
import threading
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # repo root
STAGE2 = Path(__file__).resolve().parent
CKPT = STAGE2 / "r8_work" / "ckpt"
RESULTS = STAGE2 / "results"

EXPECTED_CELLS = 43
SEEDS = [("hotpotqa", s) for s in range(5)] + [("nq", s) for s in range(5)]


def newest(pattern):
    logs = sorted(ROOT.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


def lane_info(prefix):
    """Active lane = newest log for the prefix, updated recently."""
    p = newest(f"{prefix}*.log")
    if not p:
        return None
    mtime = p.stat().st_mtime
    age = time.time() - mtime
    txt = p.read_text(encoding="utf-8", errors="replace")
    cur = re.findall(
        r"\[lane [AB]\] (starting .*?|.*? done rc=\d+)|"
        r"\[(?:repeat|T1):.*?\] (experiment finished cleanly|attempt \d+/\d+)|"
        r"\[T1:(\S+?) victim=(\S+?)\]",
        txt,
    )
    item = None
    for a, b, t1id, t1v in cur:
        if a.startswith("starting"):
            item = a.replace("starting ", "")
        elif b == "experiment finished cleanly":
            item = (item or "") + " — finished"
        elif t1id:
            item = f"T1 {t1id} victim={t1v}"
    finished = "finished cleanly" in txt and "queue complete" in txt
    n_result = txt.count("RESULT {")
    state = "?"
    m = re.findall(r"\[(s\d)\] state (\w+)[:(]([^\n]*)", txt)
    tail = [l for l in txt.strip().splitlines() if l.strip()][-1:]
    if "queue complete" in txt:
        state = "kolejka zakończona"
    elif m:
        s, st, rest = m[-1]
        if "not settled" in rest or "not processed" in rest:
            state = f"{st}: restart po awarii"
        elif "indexed" in rest:
            state = f"{st}: indeksacja stanu"
        else:
            state = f"{st}"
    elif "RESULT {" in txt:
        state = "eval (RESULT-y)"
    if item:
        state = f"[{item}] {state}"
    errp = newest(f"{prefix}*_err.log")
    err_tail = ""
    phase = ""
    if errp and errp.stat().st_mtime >= mtime - 300 and errp.stat().st_size > 0:
        etxt = errp.read_text(encoding="utf-8", errors="replace")
        for ln in [l for l in etxt.strip().splitlines() if l.strip()][-40:]:
            if "Merged:" in ln:
                phase = "merge LLM (graf)"
            elif "chunks flush" in ln or "Batches:" in ln:
                phase = "embedding chunków"
            elif "Writing recovery indexes" in ln:
                phase = "merge LLM (relacje)"
            elif "Writing graph" in ln:
                phase = "zapis grafu"
            elif "entity" in ln and "extraction" in ln:
                phase = "ekstrakcja encji"
        err_tail = [l for l in etxt.strip().splitlines() if l.strip()][-1] or ""
    if prefix == "t2":
        # R9-T2: GraphRAG progress lives in the per-workspace index.log,
        # not in the lane stderr -- derive phase + tail from the newest.
        idx_logs = sorted(
            (STAGE2 / "r8_work_graphrag").glob("*/index.log"),
            key=lambda q: q.stat().st_mtime,
            reverse=True,
        )
        if idx_logs:
            it = idx_logs[0].read_text(encoding="utf-8", errors="replace")
            last_wf = it.split("Starting workflow")[-1]
            for wf in (
                ("extract_graph", "GraphRAG extract"),
                ("create_communities", "GraphRAG communities"),
                ("community_reports", "GraphRAG reports"),
                ("generate_text_embeddings", "GraphRAG embeddings"),
                ("create_final_text_units", "GraphRAG text units"),
            ):
                if wf[0] in last_wf:
                    phase = wf[1]
                    break
            ws_name = idx_logs[0].parent.name
            item = item or f"index {ws_name}"
            mtime = idx_logs[0].stat().st_mtime
            age = time.time() - mtime
            tail = [l for l in it.strip().splitlines() if l.strip()][-1:]
            err_tail = (tail[0] if tail else "")[:150]
    return {
        "log": p.name,
        "item": item or "?",
        "results": n_result,
        "state": state,
        "phase": phase,
        "mtime": time.strftime("%H:%M:%S", time.localtime(mtime)),
        "active": age < 900 and not finished,
        "tail": (tail[0] if tail else "")
        + (" | " + err_tail[:150] if err_tail else ""),
    }


def seed_status():
    """One row per repeat seed: what's done, what's valid, what remains."""
    # validity
    valid = {}
    p = RESULTS / "run_validity_r8.csv"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").strip().splitlines()[1:]:
            f = ln.split(",")
            if len(f) >= 7:
                valid[(f[0], int(f[1]), f[2])] = f[5] == "1"
    lanes_py = (STAGE2 / "lanes_r9.py").read_text(encoding="utf-8")
    queues = dict(re.findall(r'"([AB])":\s*\[(.*?)\]', lanes_py, re.S))
    plan = {}
    for lane, body in queues.items():
        for ds, seed in re.findall(r'\("(\w+)",\s*"(\d)"\)', body):
            plan[(ds, int(seed))] = lane
    active_items = {}
    for lane in ("A", "B", "C"):
        li = lane_info(f"lane{lane}")
        if li and li["active"] and li["item"] and "finished" not in li["item"]:
            mm = re.match(r"(\w+) s(\d)", li["item"])
            if mm:
                active_items[(mm.group(1), int(mm.group(2)))] = lane
    rows = []
    for ds, seed in SEEDS:
        try:
            cells = json.loads(
                (CKPT / f"eval_rows_s{seed}_{ds}.json").read_text(encoding="utf-8")
            )
            uniq = {
                (r["seed"], r["state"], r.get("m"), r.get("mode"), r.get("variant"))
                for r in cells
                if r.get("dataset") == ds
            }
            n = len(uniq)
        except Exception:
            n = 0
        nvalid = sum(
            1 for (d, s, st), v in valid.items() if d == ds and s == seed and v
        )
        ntot = sum(1 for (d, s, st) in valid if d == ds and s == seed)
        if n >= EXPECTED_CELLS and ntot and nvalid == ntot:
            status, cls = "✅ komplet + ważny", "ok"
        elif (ds, seed) in active_items:
            status, cls = (
                f"⏳ liczone (tor {active_items[(ds, seed)]}) — {n}/43 komórek",
                "run",
            )
        elif n >= EXPECTED_CELLS:
            status, cls = f"⚠️ komplet, {nvalid}/{ntot} stanów ważnych", "bad"
        elif n > 0:
            status, cls = f"⏳ {n}/43 komórek eval", "run"
        elif (ds, seed) in plan:
            status, cls = f"📋 w kolejce (tor {plan[(ds, seed)]})", "dim"
        else:
            status, cls = "— (legacy R8, bez powtórki)", "dim"
        rows.append(
            {
                "ds": ds,
                "seed": seed,
                "cells": n,
                "valid": f"{nvalid}/{ntot}",
                "status": status,
                "cls": cls,
            }
        )
    return rows


def render():
    now = time.strftime("%H:%M:%S")
    # R9-T (TDSC): druga ofiara (t1a2: seeds 0,2,4 | t1b2: seeds 1,3,
    # qwen3-8-27b, sekwencyjne lancuchy pod limit 12/user) i pipeline-2
    # (t2, MS GraphRAG — done).
    lanes = [
        lane_info("laneA"),
        lane_info("laneB"),
        lane_info("laneC"),
        lane_info("t1a2"),
        lane_info("t1b2"),
        lane_info("t2"),
    ]
    lanes = [l for l in lanes if l]
    seeds = seed_status()
    h = [
        "<html><head><meta http-equiv='refresh' content='10'><title>R9 monitor</title>",
        "<style>body{font-family:Consolas,monospace;background:#111;color:#ddd;margin:20px}",
        "table{border-collapse:collapse;margin:8px 0}td,th{border:1px solid #333;padding:4px 10px;font-size:13px}",
        ".ok{color:#7f7}.bad{color:#f77}.run{color:#fd6}.dim{color:#888}h2{font-size:15px;color:#9cf}</style></head><body>",
        f"<h2>R9 — co jest przeliczane — {now}</h2>",
        "<table><tr><th>tor</th><th>zadanie</th><th>faza</th><th>RESULT</th><th>ostatni zapis</th></tr>",
    ]
    for l in lanes:
        cls = "" if l["active"] else "dim"
        h.append(
            f"<tr><td class='{cls}'>{l['log']}</td><td class='{cls}'>{html.escape(l['item'])}</td>"
            f"<td class='{'run' if l['active'] else 'dim'}'>{html.escape(l['phase'] or l['state'])}</td>"
            f"<td>{l['results']}</td><td class='dim'>{l['mtime']}</td></tr>"
        )
    h.append("</table>")
    h.append("<h2>Powtórki R9 — status ziaren (7 stanów × 43 komórek każde)</h2>")
    h.append(
        "<table><tr><th>zbiór</th><th>ziarno</th><th>eval</th><th>ważne stany</th><th>status</th></tr>"
    )
    for r in seeds:
        h.append(
            f"<tr><td>{r['ds']}</td><td>s{r['seed']}</td><td>{r['cells']}/43</td>"
            f"<td>{r['valid']}</td><td class='{r['cls']}'>{r['status']}</td></tr>"
        )
    h.append("</table>")
    for l in lanes:
        if l["active"]:
            h.append(f"<p class='dim'>{l['log']}: {html.escape(l['tail'][:220])}</p>")
    h.append("</body></html>")
    return "\n".join(h)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(render().encode("utf-8"))

    def log_message(self, *a):
        pass


def main():
    port = 8791
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    url = f"http://127.0.0.1:{port}/"
    print(f"R9 monitor: {url}")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
