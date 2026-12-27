# F-Conference — The Price of the Graph

Praca F: benchmark koszt–jakość–utrzymanie rodziny GraphRAG (MS GraphRAG, LightRAG, HippoRAG 2)
vs dense/lexical RAG + nasza metoda **FrugalGraph** (multipleksowy graf chunków liczony bez LLM, PPR retrieval,
LLM dopiero przy odpowiedzi). Motywacja empiryczna z pracy C: indeks GraphRAG na pełnym korpusie NQ odnotowany
jako zbyt drogi dla endpointu. Budżet tokenów nieograniczony — tokeny/$ pozostają w pracy jako metryka (oś frontieru).

**Stan: PLAN + scaffold kodu (dzień zero)** — `PLAN.md` (prerejestracja house style, progi H1–H5 frozen-w-draft,
wpisy wyników puste). Żaden run nie został uruchomiony.

**27.12.2026:** przegląd konkurencji (PLAN.md, Wpis 2) pokazał, że metoda bez LLM i benchmark kosztów zostały już w dużej mierze opublikowane. Zakres czeka na decyzję autora; pilota z `INSTRUKCJA_PILOT.md` na razie nie uruchamiać.

## Stack implementacji: Rust

Cały nowy kod w Rust (decyzja autora, PLAN.md §6 / Wpis 0 pkt 5): workspace `code/` z crate'ami:

| Crate | Odpowiedzialność |
|---|---|
| `proxy` | reverse-proxy na endpoint LLM z licznikami kosztów per etap (Index/Query/Update) × pipeline → CSV (axum) |
| `frugal` | FrugalGraph core: graf CSR multiwarstwowy (`graph.rs`) + Personalized PageRank z wagami warstw (`ppr.rs`); dalej: warstwa kNN-embedding, warstwa leksykalna (HF `tokenizers`), provenance |
| `harness` | orkiestracja benchmarku: subprocess na pipeline'y Python (czarne skrzynki), checkpointy, restart po outage (wzór `supervise_r8.py` z C), answer+judge przez proxy |
| `analysis` | bootstrap CI, Wilcoxon, makra CSV→tex |

Benchmarkowane pipeline'y (LightRAG, MS GraphRAG, HippoRAG 2) zostają w Pythonie — są **przedmiotem pomiaru**,
nie naszym kodem; cały ich ruch LLM idzie przez proxy-licznik w Rust.

## Build i testy

Na tej maszynie brak linkera MSVC/mingw — build przez Docker (jak tectonic w repo):

```bash
docker run --rm -v "//c/Users/kamilwa_admin/Desktop/doktorat/artykuly_bogdan/F-Conference/code://work" \
  -w //work rust:1 cargo test --workspace
```

Weryfikacja embeddingów ONNX (`ort`, bge-small) vs wyjście Pythona — przed zamrożeniem siatek (Wpis 0 pkt 5a).

## Następny krok

Pilot budżetowy (tyg. 2 planu): proxy-kosztów end-to-end + FrugalGraph na 1k dok. NQ + próba instalacji
HippoRAG 2 → wpis prerejestracji zamrażający siatki → warstwa 1.
