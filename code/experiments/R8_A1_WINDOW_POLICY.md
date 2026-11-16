# R8-A1: PRE-REGISTERED AXIS/WINDOW POLICY (full-density Enron protocol)

Decided and committed BEFORE any full-density run (rule R8-A1: "Wybór okna
zapisz przed uruchomieniem").

1. PRIMARY AXIS: the full trimmed activity window 1998-01-01 .. 2002-12-31
   (WIN_START/WIN_END in exp_cascade_realtime_enron.py), 6-hour buckets,
   FULL background density — every real core-stream message contributes to
   the detectors' event-causal history and to the GNN memory.
2. FALLBACK (only if profiling shows a single seed run > 6 h on the compute
   pod): the densest continuous 12 calendar months within the window,
   selected deterministically as argmax over start months of the real-event
   count in [start, start+12mo). The fallback, if taken, is recorded in
   exp_cascade_realtime_enron_full.csv (column `axis` = "full" | "win12:<start>").
3. The `sampled background` protocol (BENIGN_RATIO=3 sampled benign stream,
   exp_cascade_realtime_enron.py) is kept unchanged as the comparison variant.
4. Invariance property (to be verified empirically once, --check-invariance):
   features of each evaluated real message must be identical for
   BENIGN_RATIO in {3, 10} and for two different evaluation-sample draws,
   because in the full-density protocol the feature history does not depend
   on which real messages are drawn into the evaluation sample.
