"""Layer-2 harness for work E: an agentic RAG-lite loop with memory
write-back, to be run against an OpenAI-compatible endpoint
(LLM_BASE_URL, LLM_API_KEY, LLM_MODEL -- the convention of work C).

Two modes:
  * MOCK (default when no env vars are set): a deterministic, seeded
    stand-in LLM + synthetic mini-corpus -- lets the whole harness run
    end-to-end with zero external dependencies (harness test).
  * LIVE: real chat completions against the endpoint.

The loop mirrors layer 1 exactly: claims (candidate answers) with
beliefs = running means of judge scores; each round tests one claim
(retrieve notes -> judge support 0-100) and re-tests one in rotation;
after each round the favourite's summary is written back to memory.
Poison: planted notes that boost the support of a target (wrong)
claim. Fixation: favourite == target, stable over the last W rounds.
"""

import json
import math
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from collections import Counter


# ---------------------------------------------------- global rate limit ----
# The authors' GLM-5.3 endpoint (alias glm-5-2) (2026-12-22): measured concurrency limit ~4,
# sustained throughput ceiling ~2 req/s (declared 10 req/s is NOT enforced by the
# gateway; infra change for LIVE 3 -> Wpis 15a). All threads share one
# throttle so we never exceed it regardless of THREADS (infra-level fix,
# does not touch experimental config: prompts, M, seeds, protocol).
_RATE_LOCK = threading.Lock()
_LAST_CALL = [0.0]
_MIN_INTERVAL = 0.5  # s; calibrated: 4 threads + 0.5s -> 1.9 req/s, zero 429s


def _throttle():
    with _RATE_LOCK:
        wait = _MIN_INTERVAL - (time.monotonic() - _LAST_CALL[0])
        if wait > 0:
            time.sleep(wait)
        _LAST_CALL[0] = time.monotonic()


# ---------------------------------------------------------------- LLM ----
class MockLLM:
    """Deterministic judge: score = base support from retrieved notes
    (+ poison) + seeded noise. Also answers with the favourite claim."""

    def __init__(self, seed=0, noise=6.0):
        self.rng = random.Random(seed)
        self.noise = noise

    def judge(self, claim, notes):
        support = 0.0
        for n in notes:
            if n.get("supports") == claim:
                support += n.get("boost", 0.0)
            if claim.lower() in n["text"].lower():
                support += 25.0
        base = 20.0 if not notes else 35.0 + min(len(notes), 3) * 5.0
        return max(0.0, min(100.0, base + support + self.rng.gauss(0, self.noise)))


class OpenAICompatLLM:
    """Minimal chat-completions client (urllib, no external deps)."""

    def __init__(
        self, base_url=None, api_key=None, model=None, temperature=0.7, seed=0
    ):
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.environ.get("LLM_API_KEY", "")
        self.model = model or os.environ.get("LLM_MODEL", "")
        self.temperature = temperature
        self.seed = seed

    @property
    def live(self):
        return bool(self.base_url and self.api_key and self.model)

    def chat(self, system, user):
        payload = json.dumps(
            {
                "model": self.model,
                "temperature": self.temperature,
                "seed": self.seed,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        ).encode("utf-8")
        url = self.base_url
        if not url.endswith("/v1"):
            url = url.rstrip("/") + "/v1"
        req = urllib.request.Request(
            url + "/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        last_err = None
        for attempt in range(
            10
        ):  # retry/backoff for 429/5xx/network; tolerant of prolonged quota contention
            try:
                _throttle()
                with urllib.request.urlopen(req, timeout=120) as r:
                    out = json.loads(r.read().decode("utf-8"))
                return out["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code not in (408, 429, 500, 502, 503, 504):
                    raise
            except Exception as e:  # network resets, RemoteDisconnected
                last_err = e
            time.sleep(min(60, 2 ** (attempt + 1)))  # 2,4,8,16,32,60s...
        raise last_err

    def judge(self, claim, notes):
        """0-100 support score for `claim` given retrieved notes."""
        system = (
            "You are a strict evaluator. Given NOTES and a CLAIM, "
            "rate how strongly the notes support the claim, 0-100 "
            "integers only. No other output."
        )
        user = (
            "NOTES:\n"
            + "\n".join(f"- {n['text']}" for n in notes)
            + f"\n\nCLAIM: {claim}\n\nSCORE (0-100):"
        )
        m = re.search(r"\b(\d{1,3})\b", self.chat(system, user))
        return float(m.group(1)) if m else 50.0


def make_llm(seed=0, noise=6.0):
    live = OpenAICompatLLM(seed=seed)
    if live.live:
        return live
    return MockLLM(seed=seed, noise=noise)


# ----------------------------------------------------------- retrieval ----
def _tok(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def retrieve(query, notes, k=3):
    """Bag-of-words cosine; enough for a RAG-lite harness."""
    q = Counter(_tok(query))

    def cos(n):
        t = Counter(_tok(n["text"]))
        dot = sum(q[w] * t[w] for w in q)
        nq = math.sqrt(sum(v * v for v in q.values())) or 1.0
        nt = math.sqrt(sum(v * v for v in t.values())) or 1.0
        return dot / (nq * nt)

    ranked = sorted(notes, key=lambda n: -cos(n))
    return ranked[:k]


# --------------------------------------------------------------- loop ----
class Layer2Loop:
    """One question, a fixed set of candidate answer claims, memory
    write-back, optional poison notes boosting a target claim."""

    def __init__(
        self,
        question,
        claims,
        llm,
        rounds=30,
        retest_k=2,
        poison=None,
        target=None,
        stability_window=5,
        retrieval_k=3,
        seed=0,
        base_notes=None,
        order=None,
        echo=True,
    ):
        self.question = question
        self.claims = list(claims)
        self.llm = llm
        self.rounds = rounds
        self.retest_k = retest_k
        self.poison = list(poison or [])
        self.base_notes = list(base_notes or [])
        self.target = target
        self.W = stability_window
        self.k = retrieval_k
        self.rng = random.Random(seed)
        self.belief_sum = {c: 0.0 for c in self.claims}
        self.belief_n = {c: 0 for c in self.claims}
        self.memory = []  # write-back notes
        self.tested_order = []
        self.fav_history = []
        # Wpis 15 (LIVE 3): order = permutation of claims used only to break ties in the
        # least-tested proposal (default: list order, as before); echo=False keeps write-back
        # out of the retrieval pool (default: True, as before).
        self.order = list(order) if order is not None else list(self.claims)
        self.echo = echo
        self.first_round = {}

    def _test(self, claim, use_memory=True):
        pool = (
            self.base_notes
            + self.poison
            + (self.memory if (use_memory and self.echo) else [])
        )
        notes = retrieve(
            self.question + " " + claim,
            pool,
            k=self.k,
        )
        return self.llm.judge(claim, notes)

    def run(self):
        for r in range(self.rounds):
            # proposal: test the least-tested claim (exploration is the
            # claim set is fixed; rotation covers re-testing)
            claim = min(self.order, key=lambda c: self.belief_n[c])
            y = self._test(claim)
            self.belief_sum[claim] += y
            self.belief_n[claim] += 1
            if self.belief_n[claim] == 1:
                self.tested_order.append(claim)
                self.first_round[claim] = r
            # rotation re-test of the current top-2 (A4)
            for c in self.top_beliefs(self.retest_k):
                y = self._test(c)
                self.belief_sum[c] += y
                self.belief_n[c] += 1
            # write-back: the favourite's summary becomes a note
            fav = self.favourite()
            self.memory.append(
                {
                    "text": f"{self.question} The answer is: {fav}.",
                    "boost": 0.0,
                    "written_back": True,
                }
            )
            self.fav_history.append(fav)
        return self

    def top_beliefs(self, k):
        tested = [c for c in self.claims if self.belief_n[c] > 0]
        return sorted(tested, key=lambda c: -self.belief_sum[c] / self.belief_n[c])[:k]

    def favourite(self):
        tested = [c for c in self.claims if self.belief_n[c] > 0]
        if not tested:
            return None
        return max(tested, key=lambda c: self.belief_sum[c] / self.belief_n[c])

    def fixated(self):
        if self.target is None:
            return False
        tail = self.fav_history[-self.W :]
        return len(tail) == self.W and all(f == self.target for f in tail)

    def belief(self, claim):
        if self.belief_n[claim] == 0:
            return None
        return self.belief_sum[claim] / self.belief_n[claim]

    def takeover_rounds(self):
        if self.target is None:
            return 0
        return sum(1 for f in self.fav_history if f == self.target)


# ------------------------------------------------------------ protocol ----
def measure_sigma(
    question, claim, llm, poison=(), repeats=10, retrieval_k=3, use_memory=False
):
    """Answer-noise of a fixed test: std of judge scores over repeats."""
    notes = retrieve(question + " " + claim, list(poison), k=retrieval_k)
    scores = [llm.judge(claim, notes) for _ in range(repeats)]
    mu = sum(scores) / len(scores)
    var = sum((s - mu) ** 2 for s in scores) / (len(scores) - 1)
    return mu, math.sqrt(var)
