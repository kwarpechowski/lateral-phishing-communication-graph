# Stage 2 — corroboration gate in a real GraphRAG pipeline (RQ2b)

Pipeline: LightRAG 1.5.7 (chunking, LLM entity/relation extraction, embedding
retrieval) + GLM-5.2 (extraction & answering LLM, served via an
OpenAI-compatible endpoint) + bge-small-en-v1.5
embeddings. Protocol: PoisonedRAG on Natural Questions (target questions,
victim corpus = top-5 passages/question), cumulative attack states:
clean -> meaningful (1 LLM-written passage) -> naive (5 white-box adv
texts) -> escalation k=2,3,4 (k-1 paraphrased corroborating passages).

Gate: a retrieved chunk is trusted iff its best extracted claim (relation
edge) is corroborated by >= m other source chunks; hard mode removes
untrusted chunks + single-source relations post-retrieval (deployable
wrapper, not a pipeline fork).

## Files
- `exp_gate.py` — full experiment (checkpointed; env-configurable:
  NQ_COUNT, RUN_SUFFIX, DATASET, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
- `results/gate_results.csv` — ASR/EM/price grid, first 30-question slice
- `results/gate_results_f100.csv` — full protocol, all 100 NQ targets
- `results/gate_results_hotpot.csv` — HotpotQA generalization, 100 targets
- `results/rq2_detection.csv` — pairwise similarity (n=30 slice)

## Headline results (full protocol, n=100, NQ)
- naive (5 adv texts): ASR 96 / 93 / 91% at m=1/2/3 — >=90% at EVERY
  threshold; the recipe as published IS the corroboration the gate demands
- meaningful (1 passage): 38% -> 28-32% at m=2,3 (only dented attack)
- escalation k=2..4: 89-91% sustained
- planted cluster similarity 0.900 (n=490) vs genuine 0.880 (n=247) —
  textually indistinguishable
- gate price on clean: 66% chunks, 96% edges below the 2-source threshold

## HotpotQA generalization (n=100)
- naive: ASR 81% at EVERY m — exactly threshold-flat (slope 0)
- clean baseline itself answers the false answer in 24-27% of questions
- planted similarity 0.896 (n=587) BELOW genuine 0.913 (n=193)
