# Instrukcja: pilot kosztów indeksowania i pierwszy przebieg jakości (praca F)

Prerejestracja: `PLAN.md`, Wpis 1 (pilot kosztów) i Wpis 1b (kod). Uruchamiasz na komputerze z endpointem
GLM, **po zakończeniu runów E** (wspólny endpoint). Klucz zostaje w zmiennych środowiskowych, nigdy w repo.

## 0. Przygotowanie (raz)

```bash
cd lateral-phishing-communication-graph && git pull
```

```bash
cd F-Conference/code
```

Zmienne (PowerShell: `$env:NAZWA="..."`; Git Bash: `export NAZWA=...`):
`LLM_BASE_URL` (prawdziwy endpoint), `LLM_API_KEY`, `LLM_MODEL=glm-5-2`, `PROXY_BASE_URL=http://127.0.0.1:8090/v1`.

Build (docker, jak dotąd; binarki Linux uruchamiasz w kontenerze z siecią hosta albo buduj natywnie, jeśli masz już toolchain):

```bash
docker run --rm -v "$PWD://work" -w //work -e CARGO_TARGET_DIR=//work/target-docker rust:1 cargo test --workspace
```

Dane:

```bash
python scripts/prepare_queries.py --c-root ../../C-Conference --out-dir data
```

2WikiMultiHopQA: pobierz oficjalny `dev.json` (repozytorium Alab-NII/2wikimultihop), potem

```bash
python scripts/prepare_2wiki.py --dev ŚCIEŻKA/dev.json --out-dir data/2wiki
```

## 1. Proxy kosztów (osobne okno, działa przez cały pilot)

```bash
PROXY_ADDR=127.0.0.1:8090 PROXY_CSV=data/usage_pilot.csv target-docker/release/proxy
```

(port 8090, bo 8080 jest na tej maszynie zajęty — Wpis 1a)

## 2. Smoke każdego pipeline'u na 20 dokumentach (najpierw!)

```bash
python scripts/index_lightrag.py --corpus ../../C-Conference/pr_data/datasets/nq/corpus.jsonl --corpus-name nq --workdir data/smoke_lightrag --limit 20
```

```bash
data/hippo_venv/Scripts/python scripts/hipporag_run.py index --corpus ../../C-Conference/pr_data/datasets/nq/corpus.jsonl --corpus-name nq --save-dir data/smoke_hippo --limit 20
```

GraphRAG — najpierw serwer pomocniczy (osobne okno), potem indeks:

```bash
python scripts/embeddings_server.py --port 9997 --upstream $PROXY_BASE_URL --key "bench:index:graphrag@nq:$LLM_API_KEY"
```

```bash
python scripts/graphrag_run.py index --corpus ../../C-Conference/pr_data/datasets/nq/corpus.jsonl --corpus-name nq --root data/smoke_graphrag --limit 20
```

Sprawdź, że `data/usage_pilot.csv` ma wiersze `index,lightrag@nq`, `index,hipporag@nq`, `index,graphrag@nq`.
Jeśli któryś skrypt się wywróci (HippoRAG i GraphRAG nie były uruchamiane na tej wersji kodu), wklej mi błąd —
poprawię skrypt przed pełnym runem. Dla HippoRAG zapisz, który `--embedding-model` zadziałał
(domyślnie contriever; bge-small, jeśli wersja wspiera prefiks `Transformers/`).

## 3. Pilot kosztów (Wpis 1): kontrola liniowości, potem pełny NQ

Dla każdego z trzech pipeline'ów: `--limit 1000`, `--limit 5000`, potem bez limitu (osobne katalogi robocze,
np. `data/lightrag_nq_1k`, `_5k`, `_full`). Kolejność z Wpisu 1: LightRAG → HippoRAG 2 → GraphRAG.
Przy GraphRAG klucz serwera pomocniczego zawsze `bench:index:graphrag@nq:...`. Przerwanie: LightRAG i
GraphRAG wznawiają z cache; dla HippoRAG uruchom ponownie z tym samym `--save-dir`.

Warunek ważności pilota (Wpis 1): LightRAG bez dokumentów `failed` (skrypt wypisuje `doc_status`), w CSV proxy
rekordy `index` dla każdego pipeline'u.

## 4. Konteksty i jakość (po zamrożeniu Wpisu 2)

Nasze pipeline'y (BM25, dense, FrugalGraph): embeddingi chunków i pytań `scripts/embed_chunks.py` (bez/z `--query`),
potem `harness retrieve --pipeline bm25|dense|frugal ... --out ctx_<p>.jsonl`.
Pipeline'y Python: `query_lightrag.py`, `hipporag_run.py retrieve`, `graphrag_run.py context` (wszystkie piszą
`contexts.jsonl` w tym samym formacie). Potem jedna komenda odpowiedzi dla wszystkich:

```bash
target-docker/release/harness answer --contexts ctx_all_nq.jsonl --queries data/nq/queries.jsonl --corpus nq --out data/answers_nq.csv --seeds 5
```

i podsumowanie:

```bash
target-docker/release/summarize --answers data/answers_*.csv --usage data/usage_pilot.csv --recovery frugal:graphrag:dense --out-csv data/summary.csv --out-tex data/macros_f.tex
```

## 5. Oddanie wyników

`data/` jest w `.gitignore`. Skopiuj do `F-Conference/results/` pliki `usage_pilot.csv`, logi pipeline'ów (wall-clock,
`doc_status`) i — po kroku 4 — `answers_*.csv`, `summary.csv`, potem commit na gałęzi `F-pilot` i daj znać.
Wpiszę wyniki do PLAN.md (Wpis 1c) i przygotuję Wpis 2 (zamrożenie siatki jakości).
