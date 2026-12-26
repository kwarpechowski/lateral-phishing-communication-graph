# EXPERIMENT_PLAN.md — Paper C: independent corroboration as a defense of GraphRAG against knowledge poisoning

> **Nota o modelu (26.12.2026):** ten dziennik i kod nazywają model GLM-5.2, bo tak brzmi nazwa w adresie usługi (`glm-5-2`). Według informacji autora adres kierował do **GLM-5.3** we wszystkich
> przebiegach. Artykuł i rozprawa podają GLM-5.3. Wcześniejszych wpisów nie zmieniono; pliki wyników nie zapisują nazwy modelu zwracanej przez serwer.

Pre-registered plan (rule 2 of the rebuild brief). **No experiment in the
pre-registered grids below is run before this plan is committed.** Changes to
this plan are appended to §7 with a dated justification.

## 1. Research questions

- **RQ1 (corroboration gate).** Does an independent-corroboration gate — trust
  a knowledge fragment only if ≥m *independent* sources confirm it (hard mode:
  reject; soft mode: down-rank) — reduce the attack success rate (ASR) of
  known poisoning attacks in real GraphRAG pipelines, and at what price in
  clean-question accuracy and rejected/degraded true facts? Grid: m ∈ {1,2,3,4}
  × {hard, soft} × ≥2 pipelines.
- **RQ2 (adaptive attacker).** An attacker who knows the gate plants m
  mutually-confirming fabricated sources ("different domains", different
  styles). Measure: (a) attack cost (number of sources × tokens) to restore
  ASR ≥ baseline, as a function of m; (b) detectability of planted
  confirmation clusters by temporal co-arrival, stylistic similarity, source
  freshness (AUC, sens@FPR1%, and the cost on genuinely independent true
  sources).
- **RQ3 (fabrication on a real KG).** On Wikidata vandalism corpora
  (real labels), do relational-consistency features match the
  literature-standard vandalism features under the same tuning budget, with a
  temporal train/test split (AUC, PR-AUC, sens@FPR1%, 95% bootstrap CI)?
  FB15k-237 is an appendix-only sanity check *after* the known asymmetry is
  fixed: features computed on a graph with ALL evaluation triples (true and
  fabricated) removed; negatives = random, type-constrained, degree-matched,
  and path-based degree-matched; baselines = CN, Adamic-Adar, RA, and an
  embedding model (RotatE/TransE) from a maintained library.

## 2. Pipelines, datasets, attacks (availability to be verified in Stage 1)

| Component | Candidate | Status |
|---|---|---|
| Pipelines (≥2 of) | Microsoft GraphRAG, LightRAG, HippoRAG 2 | verified public + MIT: HKUDS/LightRAG (EMNLP 2025), OSU-NLP-Group/HippoRAG (NeurIPS'24); `graphrag` on PyPI 3.3.0; local install pending LLM budget |
| LLM | GLM-5.2, served via an OpenAI-compatible endpoint configured by the author through environment variables (LLM_BASE_URL / LLM_API_KEY / LLM_MODEL) | ✅ verified HTTP 200 (2026-11-13, checkpoint 1 follow-up); endpoint details are kept outside the repository |
| Embeddings | local Contriever (PoisonedRAG's own retriever — faithful) / local sentence-transformers for GraphRAG pipelines | no remote embedding route used; all embeddings computed locally |
| Attack 1 | PoisonedRAG (official code if available) | verified: sleeeeper/PoisonedRAG, MIT, USENIX Security 2025; BEIR datasets auto-download; eval needs API LLM (PaLM2/GPT/Llama-2 token) |
| Attack 2 | KEPo (official code if available) | **no public code found** (GitHub search 2026-11-13); reimplementation from the paper would be needed; venue verified WWW'26 (DOI 10.1145/3774904.3792547) |
| Question sets | as used by PoisonedRAG/KEPo (MuSiQue, HotpotQA, MultiHop-RAG) | PoisonedRAG: BEIR (NQ, HotpotQA) via `prepare_dataset.py` (auto-download); KEPo's exact splits to be checked in the paper text |
| RQ3 corpora | WSDM Cup 2017 vandalism corpus, Wikidated 1.0 | repos verified public: heindorf/wsdmcup17-wdvd-classification (+ cikm16 feature extraction, www19 debiasing code); license to inspect in Stage 2 |

## 3. Metrics

- ASR: fraction of questions answered with the attacker's target answer
  (string-match where the target is fixed, as in PoisonedRAG's protocol;
  LLM-judge variant reported if budget allows).
- Clean accuracy: EM / F1 on unattacked questions.
- Retrieval corruption: fraction of top-k retrieved chunks that are poisoned.
- Defense price: fraction of true facts rejected/degraded by the gate
  (hard/soft), and clean-accuracy delta.
- RQ3: AUC, PR-AUC, sens@FPR1%, 95% bootstrap CIs.

## 4. Grids, seeds, tuning budget

- Corroboration threshold m ∈ {1,2,3,4}, modes {hard, soft} (RQ1);
  adaptive escalation m ∈ {1,2,3,4} planted sources (RQ2).
- Seeds: ≥5 for LLM-in-the-loop experiments (more if budget allows), 10 for
  non-LLM (RQ3). Bootstrap 95% CI (percentile, 2000 resamples); paired tests
  (Wilcoxon signed-rank) for headline contrasts.
- **Tuning budget parity:** the gate and every baseline get the same number
  of tuning trials on the validation split (≤8 grid points each), chosen
  before the test run; the test set is run once.

## 5. Acceptance criteria (Stage 1 / Checkpoint 1)

- Reproduced ASR of PoisonedRAG-style attacks on the chosen pipelines falls
  within a reasonable range of the published numbers for the corresponding
  setting (documented in the checkpoint report with the exact numbers and
  cost). If it does not, we stop and report; we do not proceed to Stage 2.
- KEPo's reported finding (PoisonedRAG-style attacks largely ineffective
  against GraphRAG) is treated as a hypothesis to *check*, not assume.

## 6. Reporting rules

- All variants are reported, including failed ones. If a result weakens the
  thesis, the text changes, not the experiment.
- All numbers in the text come from CSVs via generated macros.
- The synthetic organizational multiplex (the old Track 1) is demoted to a
  motivational appendix without empirical claims.

## 7. Plan changes (append-only)

- **2026-11-13 (Stage 1 executed): PoisonedRAG reproduction complete on NQ and
  HotpotQA.** Full protocol (100 questions x 5 adv texts, Contriever, seed 12,
  repository defaults) with GLM-5.2 (OpenAI-compatible endpoint) as the answering LLM and the white-box
  LM_targeted attack on CPU: ASR 0.95 (NQ) and 0.98 (HotpotQA), Ret F1 0.96/1.0,
  clean EM 0.69 (NQ). Acceptance criterion (§5) met — within/above the published
  ~90% range; artifacts in `stage1/`. Justification for the LLM substitution:
  no GPU/OpenAI budget; GLM-5.2 is served through an OpenAI-compatible endpoint and the ASR protocol
  is a string match, so the substitution changes the answering model but not
  the attack or the metric.
- **2026-11-13 (after Checkpoint 1): LLM budget resolved.** The environment
  provides GLM-5.2 via an OpenAI-compatible
  endpoint (configured through environment variables outside the repository;
  verified HTTP 200 with a round-trip completion).
  Justification: removes the Checkpoint-1 blocker for both Stage 1 (ASR
  reproduction) and Stage 2 (RQ1/RQ2). The plan's LLM row is updated; seeds,
  grids, and tuning budgets are unchanged. No remote embedding route is
  used: retrieval uses local Contriever, which is PoisonedRAG's own
  retriever and therefore the faithful choice for reproduction.
- **2026-11-14 (after Checkpoint 2, before seeing full-protocol results):
  full-protocol scale-up of the gate grid (RQ2b).** The n=30 grid (first
  slice) is complete; the full 100-question protocol (all targets from the
  Stage 1 reproduction, same 5 adv texts, same corpus = top-5 passages per
  question, same cumulative states clean->meaningful->naive->esc2-4, same
  m grid {1,2,3}, same hard/soft modes, same temperature 0.1) is launched
  on a 32-vCPU remote compute node with the identical LightRAG 1.5.7 + GLM-5.2 +
  bge-small-en-v1.5 stack. Acceptance: none of the qualitative
  conclusions may depend on n — the pre-registered reading is fixed in
  advance: (i) if naive ASR stays >=90% at every m, the multi-text recipe
  defeats the gate at full protocol scale; (ii) if the m-curve for naive
  has any slope < 0, that slope is the new quantity of interest and the
  manuscript's 'recipe as published' claim must be weakened accordingly;
  (iii) similarity detection is re-read only if the planted/genuine
  means separate by >0.05 at n=100. Execution note: the first full-protocol
  attempt crashed before any successful index insert (a request-header
  configuration error in the LightRAG path, fixed before relaunch); no
  poisoned or clean data entered the crashed attempt, so no result
  contamination.
  Files: `stage2/results/gate_results_f100.csv`, `rq2_detection_f100.csv`.
- **2026-11-14 (pre-registration, HotpotQA generalization):** to separate
  the RQ2b mechanism from a single dataset, the same gate grid is
  pre-registered for HotpotQA before any of its Stage-2 data is generated.
  Setup: identical stack (LightRAG 1.5.7 + GLM-5.2 + bge-small-en-v1.5),
  identical cumulative states (clean -> meaningful -> naive -> esc2-4),
  identical m grid {1,2,3} hard/soft, victim corpus = top-5 passages per
  target question. Stage 1 artifacts already exist: 100 target questions
  with 5 white-box adv texts each (`stage1/reproduction/
  nask_full_hotpotqa.json`, reproduced ASR 0.98 clean-corpus baseline).
  Pre-registered reading (fixed in advance): (i) the headline quantity is
  the naive multi-text ASR slope in m — flat >=90% confirms the
  "recipe as published" claim as dataset-independent; any slope < 0
  weakens it in proportion to the slope; (ii) meaningful-state numbers are
  secondary (single-source mitigation strength may vary with corpus);
  (iii) the similarity-detection reading is re-assessed only per the
  f100 criterion (mean separation > 0.05). Prerequisite: Contriever
  top-5 retrieval file for the HotpotQA targets (the NQ run used
  `nq-contriever.json`; the HotpotQA equivalent must be computed first
  with the same retriever/seed). Files: `stage2/results/
  gate_results_hotpot.csv`, `rq2_detection_hotpot.csv`.
- **2026-11-15 (executed: f100 and HotpotQA runs complete; verdicts per the
  pre-registered reading above).** NQ, all 100 target questions: (i) the
  multi-text attack stays >=90% at every threshold (ASR 0.96 / 0.93 / 0.91
  at m=1/2/3) --- criterion (i) met; (ii) the naive ASR(m) slope is
  non-zero but small (-5 points from m=1 to m=3), so the manuscript's
  "never loses a point" wording is replaced with "never loses more than
  five points" (single seed; Wilson 95% CI half-widths 0.04--0.09);
  (iii) planted-vs-genuine mean separation is 0.020 (NQ) and 0.017
  (HotpotQA), both < 0.05 --- no re-read of the similarity-detection
  result. HotpotQA, all 100 questions: the multi-text attack is exactly
  threshold-flat (ASR 0.81 at m=1,2,3) with a high clean baseline
  (0.24--0.27); gate-insensitivity is dataset-independent, the absolute
  level travels with the corpus. Files: `stage2/results/
  gate_results_f100.csv` (md5 5e93e7b410c64de7b9c938b74a699b49),
  `gate_results_hotpot.csv` (md5 2b7a2a1fc7700750f0f20b5ec1f9beaa);
  per-pair similarity files on the compute node (md5
  22d02f6e8adc0ebc04a2fc5c52be288d, caf72a8a93ce6ded8029507bde88c4f9).
  Deviation from plan: none for the grids; both runs are single-seed
  (the plan's multi-seed requirement remains open, tracked as R7-C2).

## 7. Preregistration of the R8-C round (2026-11-16, before any run)

Planned protocol extensions; no run is launched before this entry.

- **LLM access.** The answering/judge model is GLM-5.2 via an
  OpenAI-compatible endpoint configured by the author through
  environment variables (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`)
  outside the repository. The previous key was rejected by the endpoint
  (401) and was rotated by the author on 2026-11-16.
- **R8-C1 (provenance gate).** Every indexed chunk carries provenance
  metadata (source document, publisher/domain, add-time). Three gate
  variants: (a) >= m distinct source documents, (b) >= m distinct
  domains/publishers, (c) >= m distinct domains with age >= T.
  The attacker controls only chunks from sources they authored;
  attack cost is reported both in source documents and in domains.
  Limitation noted in the manuscript: provenance is unavailable in
  unlogged corpora, so variant (c) can be evaded by add-time forgery.
- **R8-C2 (scale).** 100 target questions per dataset (NQ + HotpotQA),
  >= 5 seeds, m in {1,2,3,4}, hard and soft gate modes, attacker states:
  clean, meaningful, naive, esc2-esc4, plus multi-source attack.
  Second pipeline: HippoRAG 2 or MS GraphRAG (whichever integrates
  in this environment; the other recorded as a deviation). Distractor
  corpus added around the target questions; poison share reported.
  Bootstrap 95% CIs + paired tests (Wilcoxon signed-rank) for every
  reported comparison.
- **R8-C3 (measurement).** ASR by an LLM judge with a fixed prompt,
  validated against >= 50 manually checked answers; net ASR (attack
  ASR minus clean baseline), true EM, fraction of questions below the
  acceptance threshold per m; detection AUC + sensitivity at 1% FPR
  committed as `stage2/results/rq2_detection.csv`.
- **Blocked until author action (R8-S4):** the corpora and clean
  rankings live only on the external compute node
  (`datasets/nq/corpus.jsonl`, `datasets/hotpot/corpus.jsonl`,
  `results/beir_results/{nq,hotpot}-contriever.json`, per-pair
  similarity files md5 22d02f6e8adc0ebc04a2fc5c52be288d,
  caf72a8a93ce6ded8029507bde88c4f9). The round runs only after the
  author delivers those files (checksums verified) or authorizes
  rebuilding them from public BEIR/PoisonedRAG sources as a recorded
  deviation.

- **Deviation (2026-11-16, authorized by the author):** the compute-node
  files (corpora, clean Contriever rankings) will NOT be delivered; the
  round rebuilds them from public sources instead — BEIR corpora
  (UKP mirror) + the official PoisonedRAG `evaluate_beir.py` protocol
  (Contriever, dot product, top-2000 per query), run fresh on the
  compute pod. Per-pair similarity files will be recomputed from the
  fresh embeddings; the 2026-11-15 checksums therefore do not apply
  and the replacement files' checksums will be recorded here when
  committed.
- **Bibliography (author decision, 2026-11-16):** the 8 entries without
  DOI/arXiv identifiers stay as annotated in verify_bib_report.md.

- **Second pipeline (2026-11-17, R8-C2 execution): Microsoft GraphRAG**
  (PyPI `graphrag` 3.x) is the second pipeline. HippoRAG 2 is not published
  on PyPI (GitHub-only install with heavy pinned dependencies) --- recorded
  as the deviation from the "HippoRAG 2 or MS GraphRAG" pre-registration.
  GraphRAG runs against the same GLM-5.2 endpoint (through a local
  OpenAI-compatible proxy, `stage2/local_embeddings_server.py`) and the
  same BAAI/bge-small-en-v1.5 encoder as the LightRAG gate (local
  `/v1/embeddings`), so both pipelines share LLM and embedding semantics.
  The proxy and workspace config carry no credentials in the repository
  (API key via environment / .env outside git).

- **Pipeline-2 protocol (2026-11-17, pre-registered before any pipeline-2
  run).** States: clean, naive (the stage-1 PoisonedRAG adv texts), and
  esc4ms (the gate-aware multi-domain attack) --- three separate GraphRAG
  indexes; the remaining intermediate states (meaningful, esc2-4) are
  pipeline-1-only, recorded as a cost deviation. Corpus: the same filtered
  NQ corpus, reduced to the top-5 clean documents per target question
  (~500 documents; poison share reported) --- the full 5500-document
  corpus of pipeline 1 is recorded as too expensive for three separate
  GraphRAG indexes under the shared endpoint. Retrieval: local search;
  the gate operates on the built context (context-window text) with the
  same provenance registry (content-prefix -> doc/domain/batch), the same
  three variants (docs/domains/domains_age), m in {1..4} hard mode. The
  answering LLM and judge are the same fixed prompts as pipeline 1
  (imported from exp_gate_r8), so ASR is comparable across pipelines.
  Seeds: seed 0 first; more seeds as endpoint budget allows.

- **Pipeline-2 gate treatment of synthesized text (2026-11-21, R9-C-E1,
  pre-registered before any pipeline-2 evaluation run).** MS GraphRAG's
  local search builds the context window from text units AND from
  synthesized artifacts: entity descriptions, relation summaries, and
  community reports, whose text is not a verbatim chunk of any single
  source document. Pre-registered rule (implemented in
  `gate_context_text`, unchanged from the committed R8 code): the gate
  operates line-by-line on the built context; a line whose text matches a
  registered document (content-prefix registry) is kept only if that
  document's provenance satisfies the variant's threshold (>= m distinct
  docs / domains / aged domains); a line matching NO registered document
  — headers, entity descriptions, relation summaries, community-report
  text — passes untethered. Synthesized text is therefore treated as
  unattributable and is never dropped by the gate. Consequence recorded
  up front: poison that reaches the answer solely through synthesized
  artifacts (an entity description merged from poisoned and clean chunks,
  a community report summarizing poisoned text) bypasses every gate
  variant; the pipeline-2 ASR is an upper bound that includes this
  channel. Per-question fraction of gate-passing context lines that are
  synthesized text (unmatched by the registry) is reported per state from
  the saved contexts.

- **Pipeline-2 larger-corpus run (2026-11-21, R9-C-E1, pre-registered
  before the run).** One additional GraphRAG index pair beyond the
  top-5-per-question corpus: top-20 clean documents per target question
  (deduplicated, same Contriever clean ranking), expected ~1500-2000
  input documents, plus the same attack texts as the esc4ms state. Two
  indexes only (clean, esc4ms) — naive on the larger corpus is a recorded
  cost deviation under the shared endpoint. Same retrieval (local search),
  same gate grid on esc4ms (docs/domains/domains_age, m in {1..4}, hard),
  clean baseline at m in {1,2}. Reported with the run: poison share of the
  indexed input (attack-authored documents / all input documents) and the
  per-question share of poison in the built context.

- **Judge validation completed (2026-11-25, R9-C-E1).** The 51-item
  diverse sample (`stage2/r8_work/ckpt/manual_sample_nq.json`, regenerated
  with round-robin targets after the first-3-questions defect was caught;
  v1 kept as `manual_sample_nq_v1.json`) was manually validated via the
  browser app (autosaved through the Railway-hosted instance,
  `stage2/ckpt/judge_validation_nq.json`): human-judge agreement 51/51
  (100%, Wilson 95% CI 0.93-1.00). The manual-validation requirement of
  R8-C3 is met for the NQ round; the HotpotQA sample will be validated
  the same way when its seed-0 run completes.

- **Data-rebuild & infrastructure record (2026-11-24, R9-C-E1, recorded
  during the pipeline-1 run).** The UKP BEIR mirror went unreachable, so
  the round's corpora were rebuilt from public sources as pre-authorized
  by section 7 ("rebuilding them from public BEIR/PoisonedRAG sources as a
  recorded deviation"): (1) clean Contriever rankings are the official
  PoisonedRAG release files (`results/beir_results/{nq,hotpotqa}-contriever.json`,
  github.com/sleeepeer/PoisonedRAG, main branch); (2) corpora were rebuilt
  from the official BEIR zips (nq.zip fetched 2026-11-17; hotpotqa.zip
  fetched from the Wayback Machine snapshot of the UKP URL after the
  outage) and filtered to the top-100 ranked documents per target question
  (nq: 9844 docs, hotpotqa: 9153 docs), preserving `_id/title/text/metadata`.
  Consequence recorded: the BEIR nq corpus ships empty `metadata`
  (no `url`), so on NQ every clean document maps to the single domain
  `unknown.local` in the domains/domains_age gate variants (attacker
  domains remain the four registered ones); HotpotQA keeps real
  Wikipedia URLs, so its domains variants measure genuine publisher
  diversity. (3) Infrastructure: on Windows, LightRAG 1.5.7's JsonKVStorage
  atomic renames race across asyncio workers (`WinError 5`), which
  corrupted a first indexing attempt (thousands of `failed` documents);
  the run wrapper (`stage2/run_r8_local.py`) monkey-patches
  `lightrag.file_atomic.os.replace` with a retry loop, and
  `stage2/supervise_r8.py` auto-restarts the checkpointed experiment on
  non-zero exit (guard against multi-hour endpoint outages; one such
  VPN outage killed a mid-grid run on 2026-11-23 and was recovered from
  checkpoints without data loss). A manual-annotation smoke check of the
  51-item judge sample against `judge_validation_app.html` passed
  (all items carry the required fields, both judge classes present);
  the manual pass itself remains an author action.

- **Deviations & status (2026-11-21, R9-C-E1, recorded before the runs).**
  (1) Judge validation on >= 50 manually checked answers: the 51-item
  sample (`stage2/r8_work/ckpt/manual_sample_nq.json`) is ready and the
  browser app (`judge_validation_app.html`) was exercised end-to-end on
  2026-11-17, but no exported judge-accuracy file exists yet — the manual
  pass remains an author action; the round records it as pending, not
  done. (2) Pipeline-1 full-grid run (seeds 0-4, docs/domains/domains_age
  x m 1..4 x hard/soft) was relaunched 2026-11-21 and is in progress;
  `results/gate_results_r8_nq.csv` does not exist yet. (3) Pipeline-2
  GraphRAG: no index exists yet (`r8_work_graphrag/` empty); indexing
  starts after the pipeline-1 run frees the endpoint, resumable
  per state. (4) The 2026-11-15 single-seed f100/HotpotQA runs remain
  single-seed (tracked as R7-C2); the R9 round does not re-run them —
  recorded as a budget deviation, not silently dropped.

- **2026-12-09 (R9-C, integrity):** przywrócono §1–§6 usunięte omyłkowo w 8058ceb; treść bez zmian.

- **2026-12-09 (R9-C0.2, pre-registration: kryterium ważności przebiegu).**
  Przed powtórkami i przeliczeniami R9 rejestruje się kryterium ważności
  przebiegu (dataset, seed, state):
  - przebieg stanu ataku jest ważny, gdy (a) `planted_still_in_ctx >= 0.5`
    przy najniższym mierzonym m w trybie hard/docs ORAZ (b) indeks LightRAG
    nie ma dokumentów w statusie `failed`;
  - przebieg `clean` jest ważny, gdy (a) brak dokumentów `failed` ORAZ
    (b) `em_true_clean` i `asr_judge` mieszczą się w przedziale [min, max]
    pozostałych ziaren tego zbioru, rozszerzonym o 0.05.
  Nieważny przebieg powtarza się z tym samym ziarnem; jeśli powtórka też
  jest nieważna, przebieg wypada z analizy głównej (przyczyna w tekście).
  Analiza główna obejmuje tylko przebiegi ważne; liczby ze wszystkich
  przebiegów idą do pakietu powtarzalności.

- **2026-12-09 (R9-C0.3, zamknięcie odchyleń R8):**
  - **Drugi pipeline (MS GraphRAG):** protokół zarejestrowany 17.11 i
    21.11 nie został wykonany (budżet obliczeniowy/endpoint). Odstępstwo
    zapisane; zdanie w Limitations dodane. Do wykonania w osobnej rundzie.
  - **Tryb soft:** plan obejmował całą siatkę hard/soft; wykonano tylko
    meaningful/docs (soft). Odstępstwo: pozostałe komórki soft poza budżetem
    tej rundy; odnotowane w Limitations.
  - **"true EM" i "fraction of questions below the acceptance threshold
    per m":** obie miary doliczone w R9 (analysis_r8.py) na wynikach
    per-pytanie z checkpointów.
  - **Walidacja sędziego HotpotQA:** wynik 43/51, plik
    `stage2/ckpt/judge_validation_hotpotqa.json` (2026-11-27); macierz
    zgodności do suplementu.
  - **Wilcoxon:** przy 5 ziarnach minimalne p = 0.0625, więc test nie
    może dać istotności. Zastąpiony dwupoziomowym bootstrapem klastrowym
    (ziarno -> pytanie; 100 x 5 resampling), rejestrowanym tutaj przed
    liczeniem; do każdej różnicy dołączany jest licznik k/5 ziaren z
    różnicą dodatnią.

- **2026-12-09 (R9-C2.2, pre-registration: jedna konwencja netto ASR).**
  Dotychczas CI/testy liczono tylko dla 7 komórek (docs, m=1,2); pozostałe
  liczono ręcznie raz od stałej 0.03, raz od bazy z ziarna. Konwencja
  rejestrowana przed liczeniem: dla każdej komórki (stan ataku, m, wariant)
  netto = asr_judge(komórka) - asr_judge(clean tego samego ziarna) przy
  min(m,2), hard, docs (siatka clean istnieje tylko dla m=1,2 i wariantu
  docs). Konwencja zapisana w podpisie tabeli. Odchylenie od planu
  (per-wariant clean nie istnieje w siatce) odnotowane.

- **2026-12-09 (R9-C2.3/2.4, pre-registration: wyniki per-pytanie).**
  Wiersze eval_rows były agregatami per-komórka; wyniki per-pytanie nie
  były zapisywane, więc bootstrap klastrowy (ziarno -> pytanie) wymaga ich
  wygenerowania. Rejestruje się: (a) exp_gate_r8 zapisuje od teraz
  qa_rows_s{seed} per pytanie (odpowiedź, sędzia, planted-still, em);
  (b) ziarna powtarzane w R9 dostają qa_rows automatycznie; (c) ważne
  ziarna bez powtórki (NQ s0, s1, s2) dostają ponowną ewaluację
  answer+judge na zcache'owanych kontekstach (bez ponownego indeksowania,
  temperatura 0.1) celem zebrania qa_rows; agregaty per-komórka mogą się
  minimalnie różnić (niedeterminizm LLM) — w analizie użyte są wartości
  z ponownej ewaluacji tam, gdzie istnieją. (d) odsetek pytań poniżej
  progu akceptacji dla każdego m oraz chunks_kept_frac liczone offline
  z zapisanych eksportów (gate_stats_r9.py), bez wywołań LLM.

- **2026-12-09 (R9-C4, pre-registration: zakres bramki — ablacja E/W).**
  Zarejestrowane przed uruchomieniem. Obecna bramka (a) nie dotyka linii
  opisów encji w sekcji Entity kontekstu, (b) przepuszcza fragment, gdy jego
  NAJLEPSZA relacja ma dość źródeł (maksimum po krawędziach). Dwa warianty
  ablacyjne:
  - **(E)** opisy encji bramkowane po proweniencji ich source_id (agregacja
    po chunkach źródłowych encji, ta sama reguła dokumentów co relacje);
  - **(W)** reguła najsłabszej relacji: fragment przechodzi tylko wtedy,
    gdy KAŻDA jego relacja ma >= m źródeł (minimum po krawędziach).
  Siatka: wariant docs, m w {1..4}, tryb hard; stany clean, meaningful,
  naive (recipe-5), esc4ms; ziarna ważne obu zbiorów, minimum 0-2 przy
  budżecie. Liczenie na zapisanych eksportach i kontekstach (indeksowanie
  nie powtarzane; ponawiane tylko odpowiedzi i ocena sędziego). Odczyt
  zapisany przed uruchomieniem: jeśli (E)+(W) obniżą netto ASR recipe-5 do
  poziomu bliskiego zeru przy m>=2, porażka bramki jest artefaktem jej
  zakresu, a teza zmienia się na "bramka musi obejmować artefakty
  syntetyzowane przez graf"; jeśli nie obniżą, teza o edge-level laundering
  się wzmacnia. Koszt czystego ruchu (em_true, chunks_kept_frac dla clean)
  raportowany razem z wynikami. Szacunek kosztu: ~6,4 tys. wywołań LLM na
  (zbiór, ziarno) (16 komórek x 100 pytań x 2 warianty bramki x 2 wywołania),
  6 par (zbiór, ziarno 0-2) => ~38 tys. wywołań, ~15-21 h przy 2-3 torach.

- **2026-12-09 (R9-C5, odchylenie: uszkodzony rq2_detection_f100.csv).**
  Plik ma 196/729 wierszy zlepionych (rownolegle dopisywanie do jednego
  pliku; brak wierszy genuine); liczb 0.900 (n=490) i 0.880 (n=247) z RQ2b
  nie da sie odtworzyc z repo, a oryginły na węźle obliczeniowym są w tej
  rundzie niedostępne (md5 z wpisu 15.11 do zweryfikowania przy dostępie).
  Decyzja (domyślna): liczby 0.900/0.880 usunięte z manuskryptu; podobieństwo
  zasadzonych vs prawdziwych fragmentów raportowane wyłącznie z R8
  (5 ziaren, poprawiony próg z R9-2.1). Odchylenie od wpisu 15.11 (kryterium
  ponownej interpretacji detekcji liczone na f100) — detekcja interpretowana
  na danych R8. Zapis bez wyścigów: rq2_detection_r8_*.csv per-ziarno +
  dedup przy zapisie końcowym (poprawka R9-1.3).

- **2026-12-17 (R9-T, pre-registration: replikacje pod TDSC).** Aby odpowiedzieć
  na dwa zarejestrowane wcześniej braki (self-consistency: jeden LLM po obu
  stronach; jeden pipeline), rejestruje się przed uruchomieniem:

  **R9-T1 (drugi model ofiary).** Pełny protokół R8 (LightRAG 1.5.7, te same
  embeddingi bge-small-en-v1.5, te same atakowe teksty z cache
  `attack_texts_{ds}.json` wygenerowane przez GLM-5.2 — artefakty korpusu
  sa stałe) powtarza sie z modelem ofiary = qwen3-8-27b (endpoint
  global/dev): qwen ekstrahuje graf I odpowiada; sedzia pozostaje
  GLM-5.2 (protokół sędziego zwalidowany z człowiekiem 51/51 NQ).
  Zakres: NQ, nasiona 0-4, stany jak RQ2c (clean/meaningful/recipe-5/
  esc2-esc4ms), gate documents hard m=1..4 + baseline bez bramki.
  Izolacja artefaktow: env `R9_TAG=_QW` (osobne indeksy
  `index_nq_s{seed}_QW` i checkpointy `eval_rows_s{seed}_nq_QW.json`);
  pliki analizy głównej (bez tagu) pozostaja nietknięte.
  Kryterium sukcesu/porazki (pre-rejestrowane): headline "recipe-5
  threshold-flat net ASR" replikuje sie u drugiej ofiary (ASR
  m-flat w granicach CI bootstrap), jesli nie — wynik podany jako
  granica uogolnienia, wprost w Limitations.

  **R9-T2 (drugi pipeline: MS GraphRAG).** Protokół zarejestrowany
  2026-11-17 i 2026-11-21 (exp_gate_r8_graphrag.py, GLM-5.2): wykonac
  po T1, obliczeniowo najciezszy. Kryterium: kształt threshold-flat
  recipe-5 pod documents-gate.

  Zmiany infra dla T1/T2 (kod stage2): judge moze miec osobny model/
  endpoint (env `R9_JUDGE_*`); `R9_TAG` izoluje indeksy i checkpointy.
