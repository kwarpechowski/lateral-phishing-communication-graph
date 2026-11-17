"""Minimal OpenAI-compatible server for GraphRAG (R8-C2): local embeddings
+ reverse proxy for chat completions to the author's GLM endpoint.

Embeddings use the same BAAI/bge-small-en-v1.5 encoder as the LightRAG gate
(exp_gate_r8), so both pipelines embed with identical semantics. Chat requests
are forwarded verbatim to the upstream endpoint (LLM_BASE_URL + LLM_API_KEY
from the environment; NEVER hardcoded).

Run: python local_embeddings_server.py  (port 9997, 127.0.0.1)
"""

import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

from sentence_transformers import SentenceTransformer

_MODEL = SentenceTransformer("BAAI/bge-small-en-v1.5")
_UPSTREAM = os.environ.get("LLM_BASE_URL", "").rstrip("/")
_UPSTREAM_KEY = os.environ.get("LLM_API_KEY", "")


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        if self.path.endswith("/embeddings"):
            self._embeddings(body)
        elif self.path.endswith("/chat/completions"):
            self._proxy_chat(body)
        else:
            self.send_response(404)
            self.end_headers()

    def _embeddings(self, body):
        parsed = json.loads(body)
        texts = parsed.get("input", [])
        if isinstance(texts, str):
            texts = [texts]
        t0 = time.time()
        emb = _MODEL.encode(list(texts), normalize_embeddings=True)
        data = [
            {"object": "embedding", "index": i, "embedding": e.tolist()}
            for i, e in enumerate(emb)
        ]
        out = json.dumps(
            {
                "object": "list",
                "data": data,
                "model": parsed.get("model", "bge-small"),
                "usage": {"prompt_tokens": 0, "total_tokens": 0},
            }
        ).encode()
        print(f"[emb] {len(texts)} texts in {time.time() - t0:.1f}s", flush=True)
        self._respond(out)

    def _proxy_chat(self, body):
        """Forward chat completions verbatim to the upstream GLM endpoint."""
        req = urllib.request.Request(
            _UPSTREAM + "/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + _UPSTREAM_KEY,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                out = r.read()
        except urllib.error.HTTPError as e:
            out = e.read()
            self._respond(out, status=e.code)
            return
        self._respond(out)

    def _respond(self, out, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"ok": true}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 9997), Handler).serve_forever()
