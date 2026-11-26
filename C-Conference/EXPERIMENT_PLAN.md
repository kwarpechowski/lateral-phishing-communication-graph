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
