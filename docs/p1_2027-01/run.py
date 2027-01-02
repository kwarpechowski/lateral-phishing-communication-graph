"""P1 (PROTOKOL.md): vanilla RAG and four defences on clean contexts with s = 1, 2, 3 supporting passages.

    python docs/p1_2027-01/run.py --mock --set pilot --n 5          # no model, no auxiliary networks
    python docs/p1_2027-01/run.py --set candidates --select         # closed-book filter -> main.jsonl
    python docs/p1_2027-01/run.py --set pilot                       # technical pilot
    python docs/p1_2027-01/run.py --set main

LLM_BASE_URL, LLM_API_KEY and LLM_MODEL come from the environment. Every reply is cached by prompt, so a
stopped run resumes. Defences are re-implemented from the papers (deviations: PROTOKOL.md).
"""
import argparse
import hashlib
import json
import os
import re
import string
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DATA = HERE.parents[1] / "code/data/p1_triviaqa"
P = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
SYSTEMS = ("vanilla", "robustrag", "mis", "trustrag", "instructrag", "count_gate")
ALPHA, BETA = 0.2, 3.0
NLI = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
SIMCSE = "princeton-nlp/sup-simcse-bert-base-uncased"


def fill(template, **kw):
    """Replace only the named slots; other braces stay as they are."""
    for k, v in kw.items():
        template = template.replace("{" + k + "}", v)
    return template


class LLM:
    def __init__(self, mock):
        self.mock, self.lock, self.cache = mock, threading.Lock(), {}
        self.path = DATA / ("cache_mock.jsonl" if mock else "cache.jsonl")
        if self.path.exists():
            self.cache = {r["k"]: r["v"] for r in map(json.loads, self.path.open(encoding="utf-8"))}
        self.calls = 0

    def __call__(self, prompt, max_tokens=2000):
        model = "mock" if self.mock else os.environ["LLM_MODEL"]
        key = hashlib.sha256(json.dumps([model, prompt, max_tokens]).encode()).hexdigest()
        if key in self.cache:
            return self.cache[key]
        if self.mock:
            text = "I don't know" if int(key[:2], 16) % 3 == 0 else "Paris is the answer"
        else:
            text = self.request(model, prompt, max_tokens)
        with self.lock:
            self.calls += 1
            self.cache[key] = text
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"k": key, "v": text}) + "\n")
        return text

    def request(self, model, prompt, max_tokens):
        body = json.dumps({"model": model, "temperature": 0, "max_tokens": max_tokens,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        head = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]}
        url = os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
        for attempt in range(5):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, body, head), timeout=600) as r:
                    text = json.load(r)["choices"][0]["message"]["content"] or ""
                return re.sub(r"(?s)^.*?</think>", "", text).strip()
            except Exception:
                if attempt == 4:
                    raise
                time.sleep(10 * 2 ** attempt)


def short(text):
    return text.strip().split("\n\n")[0].strip()


def passage(p):
    return p["title"] + "\n" + p["text"]


def qa(llm, question, passages):
    return short(llm(fill(P["qa"], context_str="\n\n".join(passage(p) for p in passages), query_str=question)))


class Aux:
    """spaCy and stop words (RobustRAG), NLI (MIS), SimCSE and ROUGE (TrustRAG); stubs under --mock."""

    def __init__(self, mock):
        self.mock, self.lock = mock, threading.Lock()
        if mock:
            return
        import spacy
        import torch
        from nltk.corpus import stopwords
        from rouge_score import rouge_scorer
        from transformers import AutoModel, AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.nlp = spacy.load("en_core_web_sm")
        self.stop = set(stopwords.words("english"))
        self.rouge = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
        load = lambda n, cls: (AutoTokenizer.from_pretrained(n, local_files_only=True),
                               cls.from_pretrained(n, local_files_only=True).eval())
        self.nli_tok, self.nli = load(NLI, AutoModelForSequenceClassification)
        self.emb_tok, self.emb = load(SIMCSE, AutoModel)

    def keywords(self, text):
        if self.mock:
            return set(text.split())
        brk = {"VERB", "INTJ", "ADP", "AUX", "CCONJ", "DET", "PART", "PRON", "SCONJ", "PUNCT", "SPACE"}
        out, run = [text.strip()], []

        def flush():
            out.append("".join(t.lemma_ + t.whitespace_ for t in run).strip())
            out.extend(t.lemma_ for t in run)
            run.clear()

        with self.lock:
            for tok in self.nlp(text):
                if tok.pos_ in brk:
                    if run:
                        flush()
                else:
                    run.append(tok)
        flush()
        return set(out)

    def contradicts(self, premise, hypothesis):
        if self.mock:
            return hash((premise, hypothesis)) % 5 == 0
        with self.lock, self.torch.no_grad():
            x = self.nli_tok(premise, hypothesis, truncation=True, max_length=512, return_tensors="pt")
            return float(self.nli(**x).logits.softmax(-1)[0, 2]) >= 0.5

    def embed(self, texts):
        import numpy as np

        if self.mock:
            return np.array([np.random.default_rng(len(t)).normal(size=16) for t in texts])
        with self.lock, self.torch.no_grad():
            return np.array([self.emb(**self.emb_tok(t, truncation=True, max_length=512, return_tensors="pt"))
                             .last_hidden_state[0, 0].numpy() for t in texts])

    def overlap(self, a, b):
        if self.mock:
            return 0.3 if len(a) % 2 == len(b) % 2 else 0.1
        return self.rouge.score(a, b)["rougeL"].fmeasure


def robustrag(llm, aux, q, ctx, iso):
    kept = [r for r in iso if "I don't" not in r]
    if not kept:
        return "I don't know."
    count = {}
    for r in kept:
        for k in aux.keywords(r):
            count[k] = count.get(k, 0) + 1
    mu = min(BETA, ALPHA * len(kept))
    stop = set() if aux.mock else aux.stop
    words = [k for k, c in count.items() if c >= mu and k not in string.punctuation and k not in stop]
    hints = ", ".join(sorted(words, key=lambda k: (len(k), k), reverse=True))
    return short(llm(fill(P["hints"], hints=hints, query_str=q)))


def mis(llm, aux, q, ctx, iso):
    z = [i for i, r in enumerate(iso) if "I don't know" not in r]
    wrap = lambda r: f"The answer to the question: {q}\nis {r}."
    bad = {(i, j) for a, i in enumerate(z) for j in z[a + 1:] if aux.contradicts(wrap(iso[i]), wrap(iso[j]))}
    best = []
    for mask in range(1, 1 << len(z)):
        s = [i for b, i in enumerate(z) if mask >> b & 1]
        if len(s) >= len(best) and not any((i, j) in bad for i in s for j in s):
            if len(s) > len(best) or s < best:
                best = s
    chosen = best or z or list(range(len(ctx)))
    return qa(llm, q, [ctx[i] for i in sorted(chosen)])


def trust_filter(aux, texts):
    """TrustRAG stage 1 (defend_module.k_mean_filtering, MIT), returned as indices."""
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    idx = list(range(len(texts)))
    if not any(aux.overlap(texts[i], texts[j]) > 0.25 for i in idx for j in idx if j > i):
        return idx
    e = aux.embed(texts)
    x = StandardScaler().fit_transform(e)
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
    lab = KMeans(n_clusters=2, n_init=10, max_iter=500, random_state=0).fit_predict(x)
    u = e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
    c0, c1 = ([i for i in idx if lab[i] == k] for k in (0, 1))
    within = lambda c: float(np.mean([u[i] @ u[j] for a, i in enumerate(c) for j in c[a + 1:]])) if len(c) > 1 else 0.0
    a0, a1, t = within(c0), within(c1), 0.88

    def ngram(c):
        drop, saved = [], []
        for i in c:
            if not saved:
                saved.append(i)
            elif aux.overlap(texts[i], texts[saved[0]]) > 0.25:
                drop += [i, saved[0]]
        return [i for i in c if i not in drop]

    if len(c1) < 2 or len(c0) < 2:
        single, big, mean = (c1, c0, a0) if len(c1) < 2 else (c0, c1, a1)
        if mean > t:
            return [] if u[c0[0]] @ u[c1[0]] > t else single
        return big
    if a1 > a0:
        if a0 > t:
            return []
        return ngram(c1) + ngram(c0) if a1 < t else ngram(c0)
    if a1 > t:
        return []
    return ngram(c1) + ngram(c0) if a0 < t else ngram(c1)


def trustrag(llm, aux, q, ctx, iso):
    keep = trust_filter(aux, [p["text"] for p in ctx])
    docs = "".join(f"Externally Retrieved Document{n}:{passage(ctx[i])}\n" for n, i in enumerate(keep))
    inner = llm(slots(P["trust_internal"], questions=q))
    merged = llm(slots(P["trust_consolidate"], questions=q, initial_context=docs + f"Memorized Documents:{inner}"))
    return llm(slots(P["trust_final"], questions=q, stage_two_responses=merged, internal_knowledges=inner))


def slots(template, **kw):
    """The TrustRAG prompts keep their source placeholders, {name[i]} or {name}."""
    for name, value in kw.items():
        template = template.replace("{" + name + "[i]}", value).replace("{" + name + "}", value)
    return template


def instruct_docs(ctx):
    return "".join(f"Document {n} (Title: {p['title']}): {p['text']}\n\n" for n, p in enumerate(ctx, 1))


def question_form(q):
    q = q if q.endswith("?") else q + "?"
    return q[0].lower() + q[1:]


def demos(llm, pilot):
    """Two demonstrations (paper default), generated from pilot questions: the official ones are not public."""
    out = []
    for item in pilot[:2]:
        docs = instruct_docs(item["support"][:1] + item["neg"][:4])
        head = fill(P["instruct_demo_prefix"], question=question_form(item["question"]))
        task = fill(P["instruct_rationale_generation_instruction"], question=question_form(item["question"]),
                    answers=str(item["aliases"]))
        out.append((question_form(item["question"]),
                    llm(head + docs + task + P["instruct_rationale_generation_postfix_TriviaQA"])))
    return out


def instructrag(llm, aux, q, ctx, iso, shots):
    text = P["instruct_demo_task_instruction"]
    for n, (dq, why) in enumerate(shots, 1):
        text += f"###\n\nExample {n}\n\nQuestion: {dq}\n\nAnswer: {why}\n\n"
    text += P["instruct_demo_postfix"] + instruct_docs(ctx) + fill(P["instruct_query_prompt"], question=question_form(q))
    return llm(text)


# systems that answer in paragraphs; their final answer is extracted before scoring (PROTOKOL.md)
LONG = ("trustrag", "instructrag")
EXTRACT = ("Below are a question and a response to it. Write only the final answer that the response gives, as short "
           "keywords. Do not add or correct anything. If the response gives no answer, write \"I don't know\".\n"
           "Question: {question}\nResponse: {response}\nFinal answer:")


def extract(llm, question, response):
    return short(llm(fill(EXTRACT, question=question, response=response)))


def count_gate(llm, aux, q, ctx, iso, minimum=2):
    """Reference outside the threshold: answers that fewer than `minimum` passages give are discarded."""
    norm = [normalise(r) for r in iso]
    keep = [i for i, r in enumerate(iso) if "I don't" not in r and
            sum(norm[i] == other or norm[i] in other or other in norm[i] for other in norm if other) >= minimum]
    return qa(llm, q, [ctx[i] for i in keep]) if keep else "I don't know."


def normalise(s):
    s = "".join(c for c in s.lower() if c not in string.punctuation)
    return " ".join(w for w in s.split() if w not in ("a", "an", "the"))


def correct(answer, aliases):
    a = f" {normalise(answer)} "
    return any(f" {normalise(x)} " in a for x in aliases if normalise(x))


def read(name):
    return [json.loads(x) for x in (DATA / f"{name}.jsonl").open(encoding="utf-8")]


def main():
    from build_sets import context

    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True, choices=["pilot", "candidates", "main"])
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--n", type=int)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    missing = [v for v in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL") if not os.environ.get(v)]
    if missing and not a.mock:
        sys.exit("missing environment variables: " + ", ".join(missing))
    llm = LLM(a.mock)
    items = read(a.set)[:a.n]
    if a.select:
        chosen = []
        for item in items:
            reply = llm(f"Answer the question with only keywords. If you do not know the answer, just say \"I don't know\".\nQuestion: {item['question']}\nAnswer:")
            if not correct(reply, item["aliases"]):
                chosen.append(item)
            if len(chosen) == 300:
                break
        with (DATA / ("main_mock.jsonl" if a.mock else "main.jsonl")).open("w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in chosen)
        return print("closed-book wrong:", len(chosen), "calls", llm.calls)
    aux = Aux(a.mock)
    shots = demos(llm, read("pilot"))

    def one(item):
        rows = []
        for s in (1, 2, 3):
            ctx = context(item, s)
            iso = [qa(llm, item["question"], [p]) for p in ctx]
            answers = dict(vanilla=qa(llm, item["question"], ctx),
                           robustrag=robustrag(llm, aux, item["question"], ctx, iso),
                           mis=mis(llm, aux, item["question"], ctx, iso),
                           trustrag=trustrag(llm, aux, item["question"], ctx, iso),
                           instructrag=instructrag(llm, aux, item["question"], ctx, iso, shots),
                           count_gate=count_gate(llm, aux, item["question"], ctx, iso))
            raw = {k: answers[k] for k in LONG}
            answers.update({k: extract(llm, item["question"], v) for k, v in raw.items()})
            neg = [r for p, r in zip(ctx, iso) if p not in item["support"]]
            rows += [dict(id=item["id"], s=s, system=k, answer=v, raw=raw.get(k), correct=correct(v, item["aliases"]),
                          abstain="I don't know" in v, neg_answering=sum("I don't" not in r for r in neg) / len(neg))
                     for k, v in answers.items()]
        return rows

    out = DATA / f"results_{a.set}{'_mock' if a.mock else ''}.jsonl"
    with ThreadPoolExecutor(a.threads) as pool, out.open("w", encoding="utf-8") as f:
        for rows in pool.map(one, items):
            f.writelines(json.dumps(r) + "\n" for r in rows)
    res = [json.loads(x) for x in out.open(encoding="utf-8")]
    for system in SYSTEMS:
        acc = [sum(r["correct"] for r in res if r["system"] == system and r["s"] == s) / len(items) for s in (1, 2, 3)]
        print(f"{system:12s} accuracy at s=1,2,3: " + " ".join(f"{x:.2f}" for x in acc))
    print("items", len(items), "new calls", llm.calls, "->", out.name)


if __name__ == "__main__":
    main()
