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
