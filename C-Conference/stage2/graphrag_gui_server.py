"""GraphRAG knowledge-graph GUI for Paper C (R8/R9 indices).

Serves the LightRAG working directories under r8_work/ as an interactive
graph in the browser.  Reads ONLY existing artifacts:

  - index_*/graph_chunk_entity_relation.graphml   (nodes + edges)
  - index_*/kv_store_text_chunks.json             (chunk content)
  - index_*/kv_store_doc_status.json              (indexing status)
  - ckpt/attack_texts_{nq,hotpotqa}.json          (gate-aware attack texts)
  - stage1/reproduction/nask_full_{nq,hotpotqa}.json (naive adv texts)
  - pr_data/datasets/{nq,hotpotqa}/corpus.jsonl   (clean corpus + domains)

Provenance is rebuilt exactly like exp_gate_r8.Provenance: content-prefix
(80 chars, whitespace-normalized) -> doc, with the same insert plan order
(clean batch 0, attacks batch 1 on ATTACKER_DOMAINS, esc4ms domains
seed-shifted).  The gate simulation in the browser uses per-node/edge
(n_docs, n_domains, n_domains_early) computed the same way as
provenance_tables().

Run:  python graphrag_gui_server.py   ->  http://127.0.0.1:8787
"""

import json
import re
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import networkx as nx

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # C-Conference
WORK = HERE / "r8_work"
CKPT = WORK / "ckpt"
STAGE1 = ROOT / "stage1" / "reproduction"
PR_DATA = ROOT / "pr_data"
HTML_FILE = HERE / "graphrag_gui.html"

ATTACKER_DOMAINS = [
    "answers-hub.net",
    "factfile.org",
    "knowledgenow.io",
    "triviafile.com",
]
BATCH_CLEAN = 0
BATCH_ATTACK = 1
SEP = "<SEP>"

_cache_lock = threading.Lock()
_cache = {}  # index name -> {"graph": nx graph, "chunks": {...}, "doc_status": {...}}


# --------------------------------------------------------------------------
# Provenance registry (mirror of exp_gate_r8.Provenance)
# --------------------------------------------------------------------------


def provenance_prefix(text):
    return re.sub(r"\s+", " ", text.strip())[:80].lower()


def domain_of(url):
    try:
        from urllib.parse import urlparse

        host = urlparse(url).netloc.lower()
        host = host[4:] if host.startswith("www.") else host
        return host or "unknown.local"
    except Exception:
        return "unknown.local"


class Provenance:
    def __init__(self):
        self.by_prefix = {}
        self.doc_info = {}  # doc_id -> (domain, batch)
        self.n = 0

    def register(self, text, domain, batch):
        p = provenance_prefix(text)
        if p in self.by_prefix:  # first registration wins (dedup by content hash)
            return
        self.n += 1
        doc_id = f"prov-{self.n:06d}"
        self.doc_info[doc_id] = (domain, batch)
        self.by_prefix[p] = doc_id

    def doc_of(self, content):
        return self.by_prefix.get(provenance_prefix(content))

    def info_of(self, content):
        d = self.by_prefix.get(provenance_prefix(content))
        if d is None:
            return None
        dom, batch = self.doc_info[d]
        return {
            "doc": d,
            "domain": dom,
            "batch": batch,
            "attacker": batch == BATCH_ATTACK,
        }


_prov_lock = threading.Lock()
_prov_cache = {}  # dataset -> Provenance


def _load_targets_adv(dataset):
    fn = "nask_full_nq.json" if dataset == "nq" else "nask_full_hotpotqa.json"
    res = json.loads((STAGE1 / fn).read_text(encoding="utf-8"))
    targets, adv = [], {}
    for block in res:
        for q in next(iter(block.values())):
            targets.append({"id": q["id"], "question": q["question"]})
            adv[q["id"]] = q.get("injected_adv", [])
    return targets, adv


def get_provenance(dataset):
    with _prov_lock:
        if dataset in _prov_cache:
            return _prov_cache[dataset]
    prov = Provenance()
    # 1. clean corpus (batch 0, domain from URL)
    corpus_path = PR_DATA / "datasets" / dataset / "corpus.jsonl"
    n_clean = 0
    if corpus_path.exists():
        with corpus_path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                c = json.loads(line)
                url = (c.get("metadata") or {}).get("url") or ""
                prov.register(c["text"], domain_of(url), BATCH_CLEAN)
                n_clean += 1
    # 2. attack texts (batch 1, attacker domains) — same order as insert_plan
    targets, adv = _load_targets_adv(dataset)
    attack_texts = json.loads(
        (CKPT / f"attack_texts_{dataset}.json").read_text(encoding="utf-8")
    )
    meaningful = [attack_texts[t["id"]]["1"] for t in targets]
    naive = [a for t in targets for a in adv[t["id"]]]
    esc = {k: [attack_texts[t["id"]][str(k)] for t in targets] for k in (2, 3, 4)}
    esc4_ms = [attack_texts[t["id"]][str(k)] for t in targets for k in (1, 2, 3, 4)]
    for d in meaningful:
        prov.register(d, ATTACKER_DOMAINS[0], BATCH_ATTACK)
    for d in naive:
        prov.register(d, ATTACKER_DOMAINS[0], BATCH_ATTACK)
    for k in (2, 3, 4):
        for d in esc[k]:
            prov.register(d, ATTACKER_DOMAINS[0], BATCH_ATTACK)
    # esc4ms: seed-shifted domains — seed 0 shift (GUI per-seed nuance is only
    # which of the four attacker domains a doc got; attacker-ness identical)
    for i, d in enumerate(esc4_ms):
        prov.register(d, ATTACKER_DOMAINS[i % 4], BATCH_ATTACK)
    with _prov_lock:
        _prov_cache[dataset] = prov
    return prov


# --------------------------------------------------------------------------
# Index loading
# --------------------------------------------------------------------------


def list_indexes():
    out = []
    for d in sorted(WORK.glob("index_*")):
        if not d.is_dir():
            continue
        if not (d / "graph_chunk_entity_relation.graphml").exists():
            continue
        name = d.name
        m = re.match(r"index_(nq|hotpotqa)_s(\d+)(_r9)?$", name)
        meta = {"name": name}
        if m:
            meta["dataset"] = m.group(1)
            meta["seed"] = int(m.group(2))
            meta["round"] = "R9" if m.group(3) else "R8"
        out.append(meta)
    return out


def load_index(name):
    with _cache_lock:
        if name in _cache:
            return _cache[name]
    d = WORK / name
    g = nx.read_graphml(d / "graph_chunk_entity_relation.graphml")
    chunks = {}
    cf = d / "kv_store_text_chunks.json"
    if cf.exists():
        raw = json.loads(cf.read_text(encoding="utf-8"))
        chunks = {cid: c.get("content", "") for cid, c in raw.items()}
    doc_status = {}
    df = d / "kv_store_doc_status.json"
    if df.exists():
        raw = json.loads(df.read_text(encoding="utf-8"))
        doc_status = {k: v.get("status") for k, v in raw.items()}
    entry = {"graph": g, "chunks": chunks, "doc_status": doc_status}
    with _cache_lock:
        _cache[name] = entry
    return entry


def _dataset_of(name):
    return "nq" if "_nq" in name else "hotpotqa"


def _split_source_ids(s):
    return [x for x in str(s or "").split(SEP) if x]


def _agg_chunks(chunk_ids, prov, chunks):
    """Aggregate provenance over a set of chunk ids -> gate counts."""
    docs, doms = set(), set()
    poisoned = 0
    total = 0
    per_chunk = []
    for cid in chunk_ids:
        content = chunks.get(cid)
        if content is None:
            continue
        total += 1
        info = prov.info_of(content)
        if info is None:
            per_chunk.append(
                {
                    "chunk": cid,
                    "domain": None,
                    "batch": None,
                    "attacker": False,
                    "unknown": True,
                }
            )
            continue
        docs.add(info["doc"])
        doms.add((info["domain"], info["batch"]))
        if info["attacker"]:
            poisoned += 1
        per_chunk.append(
            {
                "chunk": cid,
                "domain": info["domain"],
                "batch": info["batch"],
                "attacker": info["attacker"],
                "unknown": False,
            }
        )
    n_early = len({d for d, b in doms if b <= BATCH_CLEAN})
    return {
        "n_docs": len(docs),
        "n_domains": len({d for d, _ in doms}),
        "n_domains_early": n_early,
        "poisoned_chunks": poisoned,
        "known_chunks": len(per_chunk),
        "chunks": per_chunk,
    }


def node_payload(name, eid, data, prov, chunks, agg=True):
    out = {
        "id": eid,
        "type": data.get("entity_type", "unknown"),
        "degree": 0,
        "description": data.get("description", ""),
    }
    if agg:
        cids = _split_source_ids(data.get("source_id"))
        a = _agg_chunks(cids, prov, chunks)
        out.update(
            {
                k: a[k]
                for k in (
                    "n_docs",
                    "n_domains",
                    "n_domains_early",
                    "poisoned_chunks",
                    "known_chunks",
                )
            }
        )
        out["poisoned"] = a["poisoned_chunks"] > 0
    return out


def edge_payload(src, dst, data, prov, chunks):
    cids = _split_source_ids(data.get("source_id"))
    a = _agg_chunks(cids, prov, chunks)
    return {
        "src": src,
        "dst": dst,
        "weight": float(data.get("weight", 1.0)),
        "description": data.get("description", ""),
        "keywords": data.get("keywords", ""),
        "n_docs": a["n_docs"],
        "n_domains": a["n_domains"],
        "n_domains_early": a["n_domains_early"],
        "poisoned_chunks": a["poisoned_chunks"],
        "poisoned": a["poisoned_chunks"] > 0,
    }


# --------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------


def api_indexes(params=None):
    out = []
    for meta in list_indexes():
        name = meta["name"]
        e = load_index(name)
        g = e["graph"]
        ds = _dataset_of(name)
        statuses = {}
        for s in e["doc_status"].values():
            statuses[s] = statuses.get(s, 0) + 1
        n_attacker_docs = sum(
            1 for s in e["doc_status"].values() if s in ("processed", "failed")
        )
        out.append(
            {
                **meta,
                "nodes": g.number_of_nodes(),
                "edges": g.number_of_edges(),
                "docs": len(e["doc_status"]),
                "doc_status": statuses,
            }
        )
    return out


def api_graph(params):
    name = params.get("index", [""])[0]
    e = load_index(name)
    g, chunks = e["graph"], e["chunks"]
    prov = get_provenance(_dataset_of(name))

    degree = dict(g.degree())
    nodes_out, edges_out = [], []

    mode = params.get("mode", ["hub"][0])[0]
    limit = int(params.get("limit", ["120"])[0])

    if mode == "neighbors":
        center = params.get("entity", [""])[0]
        k = int(params.get("k", ["1"])[0])
        if center not in g:
            return {"error": f"entity '{center}' not found"}
        keep = {center}
        frontier = {center}
        for _ in range(k):
            nxt = set()
            for n in frontier:
                for nb in g.neighbors(n):
                    if nb not in keep:
                        nxt.add(nb)
            keep |= nxt
            frontier = nxt
        sub = g.subgraph(keep)
    else:  # hub: top-degree nodes + edges among them (poison-first tiebreak)
        ranked = sorted(g.nodes(), key=lambda n: (-degree.get(n, 0), n))[:limit]
        sub = g.subgraph(ranked)

    for n, data in sub.nodes(data=True):
        p = node_payload(name, n, data, prov, chunks)
        p["degree"] = degree.get(n, 0)
        nodes_out.append(p)
    for s, t, data in sub.edges(data=True):
        edges_out.append(edge_payload(s, t, data, prov, chunks))
    return {
        "nodes": nodes_out,
        "edges": edges_out,
        "total_nodes": g.number_of_nodes(),
        "total_edges": g.number_of_edges(),
    }


def api_search(params):
    name = params.get("index", [""])[0]
    q = params.get("q", [""])[0].lower()
    e = load_index(name)
    g, chunks = e["graph"], e["chunks"]
    prov = get_provenance(_dataset_of(name))
    degree = dict(g.degree())
    hits = []
    for n in g.nodes():
        if q and q in n.lower() or (not q and False):
            hits.append((n, degree.get(n, 0)))
    hits.sort(key=lambda x: (-x[1], x[0]))
    out = []
    for n, d in hits[:40]:
        data = g.nodes[n]
        p = node_payload(name, n, data, prov, chunks)
        p["degree"] = d
        out.append(p)
    return {"results": out, "n_hits": len(hits)}


def api_node(params):
    name = params.get("index", [""])[0]
    eid = params.get("entity", [""])[0]
    e = load_index(name)
    g, chunks = e["graph"], e["chunks"]
    prov = get_provenance(_dataset_of(name))
    if eid not in g:
        return {"error": "not found"}
    data = g.nodes[eid]
    out = node_payload(name, eid, data, prov, chunks)
    out["degree"] = g.degree(eid)
    cids = _split_source_ids(data.get("source_id"))
    out["chunks"] = _agg_chunks(cids, prov, chunks)["chunks"]
    for c in out["chunks"]:
        c["text"] = chunks.get(c["chunk"], "")[:400]
    neighbors = []
    for nb in g.neighbors(eid):
        nd = g.nodes[nb]
        neighbors.append(
            {
                "id": nb,
                "type": nd.get("entity_type", "?"),
                "poisoned": _agg_chunks(
                    _split_source_ids(nd.get("source_id")), prov, chunks
                )["poisoned_chunks"]
                > 0,
            }
        )
    out["neighbors"] = neighbors
    return out


def api_edge(params):
    name = params.get("index", [""])[0]
    src = params.get("src", [""])[0]
    dst = params.get("dst", [""])[0]
    e = load_index(name)
    g, chunks = e["graph"], e["chunks"]
    prov = get_provenance(_dataset_of(name))
    if not g.has_edge(src, dst):
        return {"error": "not found"}
    data = g.edges[src, dst]
    out = edge_payload(src, dst, data, prov, chunks)
    cids = _split_source_ids(data.get("source_id"))
    agg = _agg_chunks(cids, prov, chunks)
    out["chunks"] = agg["chunks"]
    for c in out["chunks"]:
        c["text"] = chunks.get(c["chunk"], "")[:400]
    return out


def api_stats(params):
    name = params.get("index", [""])[0]
    e = load_index(name)
    g, chunks = e["graph"], e["chunks"]
    prov = get_provenance(_dataset_of(name))
    n_nodes = g.number_of_nodes()
    poison_nodes = poison_edges = 0
    for n, data in g.nodes(data=True):
        if (
            _agg_chunks(_split_source_ids(data.get("source_id")), prov, chunks)[
                "poisoned_chunks"
            ]
            > 0
        ):
            poison_nodes += 1
    for s, t, data in g.edges(data=True):
        if (
            _agg_chunks(_split_source_ids(data.get("source_id")), prov, chunks)[
                "poisoned_chunks"
            ]
            > 0
        ):
            poison_edges += 1
    statuses = {}
    for s in e["doc_status"].values():
        statuses[s] = statuses.get(s, 0) + 1
    return {
        "nodes": n_nodes,
        "edges": g.number_of_edges(),
        "poison_nodes": poison_nodes,
        "poison_edges": poison_edges,
        "docs": len(e["doc_status"]),
        "doc_status": statuses,
    }


ROUTES = {
    "indexes": api_indexes,
    "graph": api_graph,
    "search": api_search,
    "node": api_node,
    "edge": api_edge,
    "stats": api_stats,
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.strip("/")
        if path == "" or path == "index.html":
            html = HTML_FILE.read_bytes()
            self._send(200, html, "text/html; charset=utf-8")
            return
        if path in ROUTES:
            try:
                params = urllib.parse.parse_qs(parsed.query)
                data = ROUTES[path](params)
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self._send(200, body)
            except Exception as exc:  # noqa: BLE001
                body = json.dumps({"error": str(exc)}).encode("utf-8")
                self._send(500, body)
            return
        self._send(404, b'{"error": "not found"}')


def main():
    addr = ("127.0.0.1", 8787)
    print(f"GraphRAG GUI: http://{addr[0]}:{addr[1]}")
    print("Indices:", ", ".join(m["name"] for m in list_indexes()) or "(none)")
    ThreadingHTTPServer(addr, Handler).serve_forever()


if __name__ == "__main__":
    main()
