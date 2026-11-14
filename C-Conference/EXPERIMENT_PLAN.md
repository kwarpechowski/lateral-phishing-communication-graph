# EXPERIMENT_PLAN.md — Paper C: independent corroboration as a defense of GraphRAG against knowledge poisoning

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
| LLM | GLM-5.2 (internal API, OpenAI-compatible; key `~/.secrets/<redacted-key-file>`, route `<redacted-internal-endpoint>/p/<redacted-api-route>/dev/glm-5-2/v1`) | ✅ verified HTTP 200 (2026-11-13, checkpoint 1 follow-up); budget = internal NASK tokens |
| Embeddings | local Contriever (PoisonedRAG's own retriever — faithful) / local sentence-transformers for GraphRAG pipelines | NASK `<redacted-embedding-route>` route stale (404, front-end); `% TODO(author)`: current NASK embedding route if one exists |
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
  repository defaults) with GLM-5.2 as the answering LLM and the white-box
  LM_targeted attack on CPU: ASR 0.95 (NQ) and 0.98 (HotpotQA), Ret F1 0.96/1.0,
  clean EM 0.69 (NQ). Acceptance criterion (§5) met — within/above the published
  ~90% range; artifacts in `stage1/`. Justification for the LLM substitution:
  no GPU/OpenAI budget; GLM-5.2 is OpenAI-compatible and the ASR protocol
  is a string match, so the substitution changes the answering model but not
  the attack or the metric.
- **2026-11-13 (after Checkpoint 1): LLM budget resolved.** The environment
  provides GLM-5.2 via an internal OpenAI-compatible API (key
  `~/.secrets/<redacted-key-file>`; verified HTTP 200 with a round-trip completion).
  Justification: removes the Checkpoint-1 blocker for both Stage 1 (ASR
  reproduction) and Stage 2 (RQ1/RQ2). The plan's LLM row is updated; seeds,
  grids, and tuning budgets are unchanged. The NASK embedding route
  (`<redacted-embedding-route>`) returns 404 and is treated as unavailable: retrieval uses
  local Contriever, which is PoisonedRAG's own retriever and therefore the
  faithful choice for reproduction.
- **2026-11-14 (after Checkpoint 2, before seeing full-protocol results):
  full-protocol scale-up of the gate grid (RQ2b).** The n=30 grid (first
  slice) is complete; the full 100-question protocol (all targets from the
  Stage 1 reproduction, same 5 adv texts, same corpus = top-5 passages per
  question, same cumulative states clean->meaningful->naive->esc2-4, same
  m grid {1,2,3}, same hard/soft modes, same temperature 0.1) is launched
  on a 32-vCPU Runpod pod with the identical LightRAG 1.5.7 + GLM-5.2 +
  bge-small-en-v1.5 stack. Acceptance: none of the qualitative
  conclusions may depend on n — the pre-registered reading is fixed in
  advance: (i) if naive ASR stays >=90% at every m, the multi-text recipe
  defeats the gate at full protocol scale; (ii) if the m-curve for naive
  has any slope < 0, that slope is the new quantity of interest and the
  manuscript's 'recipe as published' claim must be weakened accordingly;
  (iii) similarity detection is re-read only if the planted/genuine
  means separate by >0.05 at n=100. Execution note: the first full-protocol
  attempt crashed before any successful index insert (tunnel header
  kwarg in the LightRAG path; fixed as extra_headers); no poisoned or
  clean data entered the crashed attempt, so no result contamination.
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
