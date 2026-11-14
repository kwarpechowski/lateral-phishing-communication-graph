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
  NQ_COUNT, RUN_SUFFIX, LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
- `results/gate_results.csv` — ASR/EM/price grid (n=30 slice; full-protocol
  run in progress, gate_results_f100.csv when complete)
- `results/rq2_detection.csv` — pairwise similarity: planted paraphrase
  clusters vs genuine multi-source chunks (RQ2b detection)

## Headline results (n=30)
- naive (5 adv texts): ASR 93.3% at EVERY m in {1,2,3} — the recipe as
  published IS the corroboration the gate demands
- meaningful (1 passage): 40% -> 30% at m=2 (only dented attack)
- escalation k=2..4: 90-93% sustained
- planted cluster similarity 0.894 vs genuine 0.873 — textually
  indistinguishable
- gate price on clean: 68% chunks, 96% edges below the 2-source threshold
