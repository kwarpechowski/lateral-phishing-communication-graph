# -*- coding: utf-8 -*-
"""R9 live monitor: localhost dashboard for the repeat/qa lanes.

Serves http://127.0.0.1:8791/ with auto-refresh (10s): lane RESULT counts,
last log lines, indexing progress per workdir, qa_rows coverage, validity
counts. Stdlib only; binds localhost only.
"""

import html
import json
import re
import threading
import time
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # repo root
STAGE2 = Path(__file__).resolve().parent
CKPT = STAGE2 / "r8_work" / "ckpt"
WORK = STAGE2 / "r8_work"
RESULTS = STAGE2 / "results"

LANES = {
    "A (repeat HP)": ["laneA12.log", "laneA11.log", "laneA10.log", "laneA9.log"],
    "B (repeat NQ)": ["laneB12.log", "laneB11.log", "laneB10.log", "laneB9.log"],
    "F (ablation NQ)": ["laneF2.log", "laneF.log"],
    "G (ablation HP)": ["laneG2.log", "laneG.log"],
    "C (qa NQ s0)": ["laneC.log"],
    "D (qa NQ s1)": ["laneD.log"],
    "E (qa NQ s2)": ["laneE.log"],
}


def lane_status():
    out = []
    for name, logs in LANES.items():
        for log in logs:
            p = ROOT / log
            if not p.exists():
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            n_result = txt.count("RESULT")
            cur = re.findall(
                r"\[.*?\] (starting .*?|attempt \d+/\d+|experiment finished cleanly)",
                txt,
            )
            last_lines = [l for l in txt.strip().splitlines() if l.strip()][-2:]
            out.append(
                {
                    "name": name,
                    "log": log,
                    "results": n_result,
                    "state": cur[-1] if cur else "?",
                    "mtime": time.strftime(
                        "%H:%M:%S", time.localtime(p.stat().st_mtime)
                    ),
                    "tail": last_lines,
                }
            )
            break
    return out


def index_progress():
    rows = []
    for d in sorted(WORK.glob("index_*_r9")):
        try:
            st = json.loads(
                (d / "kv_store_doc_status.json").read_text(encoding="utf-8")
            )
            c = Counter(v.get("status") for v in st.values())
            rows.append({"dir": d.name, "counts": dict(c)})
        except Exception:
            pass
    return rows


def qa_coverage():
    out = []
    for f in sorted(CKPT.glob("qa_rows_s*_*.json")):
        try:
            rows = json.loads(f.read_text(encoding="utf-8"))
            cells = {
                (r["seed"], r["state"], r["m"], r["mode"], r["variant"]) for r in rows
            }
            out.append({"file": f.name, "questions": len(rows), "cells": len(cells)})
        except Exception:
            pass
    return out


def validity_counts():
    p = RESULTS / "run_validity_r8.csv"
    if not p.exists():
        return None
    lines = p.read_text(encoding="utf-8").strip().splitlines()[1:]
    n_valid = sum(1 for l in lines if l.split(",")[5] == "1")
    return {"valid": n_valid, "total": len(lines), "invalid": len(lines) - n_valid}


def render():
    lanes = lane_status()
    idx = index_progress()
    qa = qa_coverage()
    val = validity_counts()
    now = time.strftime("%H:%M:%S")
    h = [
        f"<html><head><meta http-equiv='refresh' content='10'><title>R9 monitor</title>",
        "<style>body{font-family:Consolas,monospace;background:#111;color:#ddd;margin:20px}",
        "table{border-collapse:collapse;margin:8px 0}td,th{border:1px solid #333;padding:4px 10px;font-size:13px}",
        ".ok{color:#7f7}.bad{color:#f77}.dim{color:#888}h2{font-size:15px;color:#9cf}</style></head><body>",
        f"<h2>R9 lanes — {now}</h2><table><tr><th>tor</th><th>log</th><th>RESULT</th><th>stan</th><th>ostatni zapis</th></tr>",
    ]
    for l in lanes:
        done = "finished cleanly" in l["state"]
        h.append(
            f"<tr><td>{l['name']}</td><td class='dim'>{l['log']}</td>"
            f'<td>{l["results"]}</td><td class="{"ok" if done else ""}">{html.escape(l["state"])}</td>'
            f"<td class='dim'>{l['mtime']}</td></tr>"
        )
    h.append("</table>")
    if idx:
        h.append(
            "<h2>Powtórki — indeksy _r9 (doc_status)</h2><table><tr><th>workdir</th><th>processed</th><th>pending</th><th>failed</th></tr>"
        )
        for r in idx:
            c = r["counts"]
            h.append(
                f"<tr><td>{r['dir']}</td><td>{c.get('processed', 0)}</td>"
                f"<td>{c.get('pending', 0)}</td><td class='bad'>{c.get('failed', 0)}</td></tr>"
            )
        h.append("</table>")
    if qa:
        h.append(
            "<h2>qa_rows (per-pytanie)</h2><table><tr><th>plik</th><th>pytań</th><th>komórek</th></tr>"
        )
        for r in qa:
            h.append(
                f"<tr><td>{r['file']}</td><td>{r['questions']}</td><td>{r['cells']}/43</td></tr>"
            )
        h.append("</table>")
    if val:
        h.append(
            f"<p>run_validity_r8: <b class='ok'>{val['valid']}</b> ważnych / "
            f"<b class='bad'>{val['invalid']}</b> nieważnych (z {val['total']})</p>"
        )
    tails = "<h2>Logi — ostatnie linie</h2>"
    for l in lanes:
        tails += (
            f"<p><b>{l['name']}</b><br>"
            + "<br>".join(html.escape(t)[:220] for t in l["tail"])
            + "</p>"
        )
    h.append(tails + "</body></html>")
    return "\n".join(h)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/"):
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
    print(f"R9 monitor: {url} (Ctrl+C aby zatrzymać)")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
