"""OpenAI-compatible helper server for MS GraphRAG (reused from work C,
C-Conference/stage2/local_embeddings_server.py): /embeddings are computed locally with
BAAI/bge-small-en-v1.5 (same encoder as the other pipelines, not LLM cost), /chat/completions are
forwarded verbatim to --upstream (the F cost proxy) with --key as the bearer token, so the proxy
logs GraphRAG's LLM calls under the bench key (bench:index:graphrag@<corpus>:<real-key>).

Usage: python embeddings_server.py --port 9997 --upstream http://127.0.0.1:8090/v1 --key "bench:index:graphrag@nq:$LLM_API_KEY"
"""
import argparse
import json
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ARGS = None
MODEL = None


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path.endswith("/embeddings"):
            parsed = json.loads(body)
            texts = parsed.get("input", [])
            texts = [texts] if isinstance(texts, str) else list(texts)
            t0 = time.time()
            emb = MODEL.encode(texts, normalize_embeddings=True)
            out = json.dumps({"object": "list", "model": parsed.get("model", "bge-small"),
                              "data": [{"object": "embedding", "index": i, "embedding": e.tolist()}
                                       for i, e in enumerate(emb)],
                              "usage": {"prompt_tokens": 0, "total_tokens": 0}}).encode()
            print(f"[emb] {len(texts)} texts in {time.time() - t0:.1f}s", flush=True)
            self._respond(out)
        elif self.path.endswith("/chat/completions"):
            req = urllib.request.Request(ARGS.upstream.rstrip("/") + "/chat/completions", data=body,
                                         headers={"Content-Type": "application/json",
                                                  "Authorization": "Bearer " + ARGS.key})
            try:
                with urllib.request.urlopen(req, timeout=600) as r:
                    self._respond(r.read())
            except urllib.error.HTTPError as e:
                self._respond(e.read(), status=e.code)
        else:
            self.send_response(404)
            self.end_headers()

    def _respond(self, out, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        self._respond(b'{"ok": true}')

    def log_message(self, *a):
        pass


def main() -> None:
    global ARGS, MODEL
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=9997)
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--key", required=True)
    ARGS = ap.parse_args()
    from sentence_transformers import SentenceTransformer

    MODEL = SentenceTransformer("BAAI/bge-small-en-v1.5")
    print(f"[embeddings_server] 127.0.0.1:{ARGS.port} -> chat upstream {ARGS.upstream}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", ARGS.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
