# Lateral phishing and the organizational communication graph

Research repository on the detection of targeted and lateral phishing with organizational graphs, and on
follow-up work on retrieval-augmented systems under poisoning. It holds the paper sources, the experiment
code, the preregistrations and the result files.

The main paper here is **paper A**, the IEEE TDSC version (submitted on 30 December 2026; IEEE TNSM declined the
earlier version without review as out of scope):

> **Testing Header-Only Lateral Phishing Detectors Before Deployment**
> Kamil Warpechowski, Bogdan Księżopolski, Paweł Kuraś
> Source: `A-Journal/tdsc/main.tex`

Licence: CC BY 4.0 (see `LICENSE`; third-party data and software are not covered). Version 5 of the
reproducibility package, made for the TDSC version, is archived at
<https://doi.org/10.5281/zenodo.25781281> (version 4 belongs to the TNSM version, versions 1-3 predate it).

## Contents

| Folder | What it holds |
|---|---|
| `A-Journal/tdsc/` | Paper A, current IEEE TDSC version |
| `A-Journal/tnsm/` | Paper A as submitted to IEEE TNSM (and the script of a figure that the current text no longer includes) |
| `A-Journal/` (rest) | Earlier Elsevier version of paper A (*Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation*), submission files and reproducibility packages |
| `B-Journal/` | Paper B, journal version: *Spear Phishing as a Violation of the Domain Knowledge Graph: Cross-Layer Inconsistency, Organizational Susceptibility, and the Rhythm-Leak Pitfall* (JISA submission files) |
| `B-Conference/` | Conference version of paper B (IEEE format) |
| `C-Conference/` | Paper C: *The Organizational Knowledge Graph under Attack: Realistic Fabrication, Corpus Poisoning, and the Limits of Cross-Layer Consistency* |
| `D-Kuras/` | Paper D: *Seed noise makes neural model search a selection problem and tabular benchmarks overconfident* |
| `E-Journal/` | Paper E: *Validating a knowledge store that writes to itself: Planted claims in retrieval-augmented loops* |
| `F-Conference/` | Paper F, *The Price of the Graph*: plan and code scaffold for a GraphRAG cost-quality benchmark (closed on 2027-01-01 without a paper: the local gate failed; record in `F-Conference/PLAN.md`) |
| `G-GraphGuards/` | Paper G, *Do graph guards guard?*: pre-registered pilot auditing graph-based defenses of LLM multi-agent systems (pilot done, full experiment pending) |

| `doktorat/` | Doctoral dissertation (in Polish) |
| `ksiazka/` | Book for computer scientists on the same topics (in Polish) |
| `obrona-popularnie/` | Plain-language summary of the dissertation (in Polish) |
| `code/` | Experiment code (`experiments/`, `analysis/`, `cascadebench/`), preregistrations, results (`results/`) and data (`data/`) |
| `docs/`, `scripts/`, `paper/` | Notes, manuscript helper scripts, shared figures |

Preregistrations (`code/experiments/R*_PREREG.md`) and result notes (`code/results/R*_RESULTS.md`) are written
in Polish. They were committed to this repository before the corresponding runs, without external registration.

## Paper A: what produces what

All paths in this section are relative to `code/`. "Summary" means the committed file that the paper's number is
read from. The current text rests on runs R19-R20 (Table 3), R24, R27, R28, R29, R30, R31 and R32; other runs belong to
earlier versions of paper A and to papers B and C. The paper presents a three-gate acceptance test (leakage, cheap
baselines, alert rate).

### Tables

| Paper item | Producing scripts (`experiments/`) | Preregistration | Summary (`results/`) |
|---|---|---|---|
| Table 3, default cascade under three splits: time only, 1-hop, context, volume | `exp_cascade.py` (no argument, `cascade`, `joint`) | cascade split `R19_PREREG.md` (C), joint split `R20_PREREG.md`; victim split: none | `exp_cascade_weeks3_perseed.csv` (victim), `exp_cascade_r19cascade_weeks3_perseed.csv`, `exp_cascade_r20joint_weeks3_perseed.csv` (means over seeds; 1-hop = `tab_1hop`) |
| Table 3: static and temporal GNN rows | `exp_r27.py hier` | `R27_PREREG.md` | `r27_hier_summary.csv` |
| Table 4, blast and adaptive rows: SNAP, tabular detectors (1-hop and windowed volume included) | `exp_r24_real.py tab` | `R24_PREREG.md` | `r24_perseed.csv`, `r24_summary.csv` |
| Table 4, blast and adaptive rows: all Enron cells, SNAP GNN | `exp_r27_parse.py`, `exp_r27.py tab` and `gnn` | `R27_PREREG.md` | `r27_real_perseed.csv`, `r27_real_summary.csv` |
| Table 4, stealthy det and emp rows (all graphs, all detectors) | `exp_r28.py tab` and `gnn` | `R28_PREREG.md` (B) | `r28_real_summary.csv` |
| Background level (text) | `exp_r28.py a` | `R28_PREREG.md` (A; level 20 is descriptive) | `r28_a_summary.csv` (`level` 20 and 60, `det`, `joint`) |
| First Gate 3 study (text) | `exp_r29.py c` | `R29_PREREG.md` (C) | `r29_inc_summary.csv` (FPR: range over the five regimes of `fpr` times 1000; Def.: `share` at `regime=default`; St.: largest `share` over regimes 1, 2, 3) |
| Paired differences, stealthy attacker (text) | `r29_analyze.py` | `R29_PREREG.md` (A) | `r29_contrasts.csv` (block A) |
| Delay (text) | `exp_r29.py dly` | `R29_PREREG.md` (A) | `r29_dly_summary.csv` (`split=joint`) |
| Table 6, adapting attackers on real graphs; rhythm-keeping attacker (text) | `exp_r30.py c` and `c3` | `R30_PREREG.md` (C) | `r30_c_summary.csv`, `r30_c3_summary.csv` |
| Table 7, Gate 3 by traffic volume and testbed; daggered rows from R31 | `exp_r30.py a` and `b`; `exp_r31.py a_syn` and `a_real` | `R30_PREREG.md` (A, B) | `r30_a_summary.csv`, `r30_b_summary.csv`, `r31_a_syn_summary.csv`, `r31_a_real_summary.csv` |
| Table 8, five new draws of the public-graph protocol | `exp_r32.py all` and `analyze` | `R32_PREREG.md` | `r32_holds.csv`, `r32_pooled.csv`, `r32_summary.csv` |
| Table 5, time-matched evaluation | `exp_r31.py b_real` and `b_syn` | `R31_PREREG.md` (B) | `r31_b_summary.csv` |
| Decoys against the rolling threshold (text) | `exp_r31.py c` | `R31_PREREG.md` (C) | `r31_c_summary.csv`, `r31_c_drops.csv` |
| Why the script differs (text) | `exp_r31.py d` | `R31_PREREG.md` (D) | `r31_d_summary.csv` |
| Released script on two public logs (text) | `tool/acceptance_test.py LOG --seeds 10` | none (post hoc) | `tool/college.json`, `tool/eu_temporal.json` |
| Table 9, gates by setting | none (summary) | | |
| Table 10, what the evidence supports | none (summary) | | |

Tables 1 (attacker assumptions) and 2 (pass criteria) have no run of their own. The figures are drawn by
`A-Journal/tdsc/make_figures.py` from the same result files. R30, R31 and R32 are reproduced with `experiments/exp_r30.py all`, `exp_r31.py all` and `exp_r32.py all`, followed by
`r30_analyze.py`, `r31_analyze.py` and `exp_r32.py analyze`; the preregistrations record the changes made before the runs.

In Table 4, "1-hop (j, past)" is `tab_1hop`, `variant=strict`, `split=joint`, "Context (j, past)" is `tab_ctx` with the
same selection, and "Vol. sens." is `sens` of `compa`; the other columns use `variant=base`.

`A-Journal/tnsm/make_figures.py` and `figures/fig_split.pdf` belong to an earlier draft of the TNSM version.

Detector names in the files: `compa` = volume, `compa_w` = windowed volume, `tab_1hop` / `hop1` = 1-hop (local
features), `hop1_fresh` = 1-hop + freshness, `tab_ctx` / `ctx` = cascade context, `gnn` / `gnn_temporal` = temporal
GNN, `rank_mean` = combined score, `time_only` = time-only control, `probe_joint` = timing probe under the joint
split. In `r29_inc_*.csv`, `inputs` is `cum` or `win` (cumulative or windowed) and `calibration` is `fixed` or
`rolling`.

### Experiments reported only in the text

| Statement | Source in `results/` |
|---|---|
| Study organization: cascade statistics and the freshness bit against local features; local features against plain volume; GNN against plain volume | `r29_contrasts.csv` (block `A`), `r29_verdicts.csv` (H29-A1 to A5) |
| Share of attack sends dropped after the week; test attack events per seed | `r29_a_summary.csv` (`n_dropped / (n_attack + n_dropped)`, `att_test`) |
| Forwarding delay of 18 h (`d=3`) against no delay (`d=1`) | `r29_dly_summary.csv` (`split=joint`, column `increment`), `r29_contrasts.csv` (block `dly`) |
| Alert thresholds: time-only control alarms; intervals of campaign shares | `r29_inc_summary.csv`, `r29_inc_perrun.csv`, `r29_contrasts.csv` (block `C`), `r29_verdicts.csv` (H29-C1 to C5) |
| Margins of the better volume counter over the context with past contacts and over the GNN, stealthy real graphs | `r28_contrasts.csv` (block `B`), `r28_verdicts.csv` (H28-B1, H28-B2) |
| Time-only control on real graphs, average AUC lost from victim to joint split | `r24_perseed.csv`, `r27_real_perseed.csv` (blast, adaptive), `r28_real_summary.csv` (stealthy) |
| Share of attack sends from inactive accounts | column `inactive_share` of `r28_parts/tab_*.csv` |
| Carriers restricted to active accounts; timing probe | `r28_real_summary.csv` (`variant=active`, `detector=probe_joint`) |
| Seven of nine, four of ten, six of nine, five of eight and one of two hypotheses held | `r28_verdicts.csv` to `r32_verdicts.csv` |
| Rhythm bit, degrees and contact bit taken alone; volume counts taken alone (post hoc) | `r29_local_decomp.csv`, `r29_volume_artifacts.csv` (`experiments/r29_local_decomp.py`, `r29_volume_artifacts.py`) |
| New organizations (19, 30, 200 firms; `split=org`) | `r27_org_summary.csv` |
| Legitimate forwarding waves | `r27_fusion_summary.csv` (`dataset=legal`) |
| Enron de-duplication counts | `r27_enron_parse.json` |

Some values in the text are computed from the per-seed or part files but are not written out by any committed script:
the margins of the local features over windowed volume and of the GNN over the local features (with their intervals);
the average and maximum AUC lost between splits; the ranges of what the cascade statistics add to local features on
the real graphs; and the share of sends from inactive accounts. The false alarms per detected event in the text is
arithmetic on Table 3. The Enron core-account and delivery-event counts (1974 and about 561 000) are printed to the
run logs, which are not committed.

## Reproducing paper A

### Environment

Python 3.13 was used; package versions are pinned in `code/requirements.txt`. CPU only.

```bash
cd code
python3.13 -m venv .venv-r18
.venv-r18/bin/pip install -r requirements.txt
export PYTHONHASHSEED=0      # required: some generators iterate over string sets
```

### Regenerate the summaries from the committed per-seed and part files

No data download is needed. The scripts overwrite the committed summaries in place; on 2026-12-30, run on an
unpacked copy of package version 5, every CSV they wrote was byte-identical to the committed one, and so was
`A-Journal/tdsc/figures/fig_stealth.pdf`.

```bash
cd code
export PYTHONHASHSEED=0 R9_WEEKS=3
# merge part files into per-seed files (R18-R23)
for n in 18 19 20 21 22 23; do .venv-r18/bin/python experiments/exp_r${n}_stealth.py --merge; done
# summaries and verdicts
for s in r18_analyze r19_analyze r20_analyze r20_control_split r20_descriptive r21_analyze \
         r22_analyze r22_descriptive r23_analyze r24_analyze r25_analyze r26_analyze r27_analyze \
         r28_analyze r29_analyze r30_analyze r31_analyze r18_emp2_vs_control r18_scale_budget; do
  .venv-r18/bin/python experiments/$s.py
done
.venv-r18/bin/python experiments/exp_r32.py analyze
.venv-r18/bin/python experiments/r29_local_decomp.py
.venv-r18/bin/python experiments/r29_volume_artifacts.py
.venv-r18/bin/python ../A-Journal/tdsc/make_figures.py
```

### Data for rerunning experiments

The synthetic organization is in `code/data/twins/` and `code/data/org_graph.py`.

**SNAP graphs** (in the repository under `code/data/realgraphs/`; not part of the reproducibility package).
Unpack and rename:

| Download | Save as `code/data/realgraphs/` |
|---|---|
| <https://snap.stanford.edu/data/CollegeMsg.txt.gz> | `college.txt` |
| <https://snap.stanford.edu/data/email-Eu-core-temporal.txt.gz> | `eu_temporal.txt` |
| <https://snap.stanford.edu/data/email-Eu-core.txt.gz> (older runs only) | `eu.txt` |

**Enron** (not included). Download the CMU release of 7 May 2015,
<https://www.cs.cmu.edu/~enron/enron_mail_20150507.tar.gz>, and place its `maildir/` at
`code/data/enron/maildir` (517 401 files). Then build the de-duplicated stream:

```bash
.venv-r18/bin/python experiments/exp_r27_parse.py     # writes data/enron_dedup/
```

The R18 runs used a maildir rebuilt from the Kaggle `emails.csv` edition of the same corpus.

### Rerun the experiments

Rerunning overwrites committed results, so work in a copy. The R24, R25, R27 and R28 queues **skip part files that
already exist**: move `results/r24_parts`, `r25_parts`, `r27_parts` or `r28_parts` aside to compute them again.
The R29 runs also skip existing part files (`results/r29_parts`); they use only the synthetic organization.

```bash
cd code
export PYTHONHASHSEED=0 OMP_NUM_THREADS=1
# Table 3, tabular detectors
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py cascade
R9_WEEKS=3 R15_SEEDS=20 .venv-r18/bin/python experiments/exp_cascade.py joint
# Stealth results, first Gate 3 study and the delay study; synthetic organization only
.venv-r18/bin/python experiments/exp_r29.py all
.venv-r18/bin/python experiments/r29_analyze.py
# Table 4 stealthy rows and background level; needs data/realgraphs and data/enron_dedup
.venv-r18/bin/python experiments/run_r28.py
.venv-r18/bin/python experiments/r28_analyze.py
# Table 3 GNN rows, Table 4 blast and adaptive rows, new organizations, legitimate waves, density sweep
.venv-r18/bin/python experiments/run_r24.py                 # SNAP tabular; needs Enron maildir for its Enron jobs
.venv-r18/bin/python experiments/run_r27.py                 # needs data/enron_dedup
.venv-r18/bin/python experiments/r24_analyze.py
.venv-r18/bin/python experiments/r27_analyze.py
# Tables 5-8 and the decoy and script comparisons (R30-R32); need data/realgraphs and data/enron_dedup
.venv-r18/bin/python experiments/exp_r30.py all
.venv-r18/bin/python experiments/exp_r31.py all
.venv-r18/bin/python experiments/exp_r32.py all
# earlier runs behind the unused figure
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r20.sh
R9_WEEKS=3 .venv-r18/bin/python experiments/exp_cascade_stealth.py
# other series: earlier or supporting runs, not behind a current table
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r18.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r19.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r21.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r22.sh
PY=.venv-r18/bin/python NPROC=8 sh experiments/run_r23.sh
.venv-r18/bin/python experiments/run_r25.py
```

The reference machine was an Apple M1 Pro (8 cores, 16 GB) with one thread per process. The preregistrations
estimated about 8-10 h for R18 and about a day for R27.

Determinism: tabular (LightGBM) results reproduced exactly in the reruns checked. The temporal GNN is repeatable on
one machine but differs between CPU architectures and library versions. The **static GNN is not bit-repeatable even
on one machine** (in reruns of one R27 seed its AUC moved by up to 0.01). Some older schedules depend on the Python
hash seed (see below), and Enron figures depend on how the corpus is parsed.

## Deviations from preregistrations and corrections

Collected from `code/experiments/R*_PREREG.md` and `code/results/R*_RESULTS.md`.

**R14** (earlier version of paper A)
- Event records were written by the runner `exp_r14.py` and `return_cids` in three harnesses, not by a flag in
  each experiment's `main()`. GNN epochs followed each harness's baseline.
- Tuning ran in parallel; the configuration was still chosen on seeds 100-104 only.
- Configuration selection was widened from the best mean to a lower confidence bound, an evidence gate and a
  re-test on extra validation seeds 105-109.
- The `cascade_shipped` variant was added after seeing test results and is marked exploratory.
- CUDA was tested and was slower, so CPU was used. Incident metrics were computed locally from stored scores.
  Some dates were first recorded wrongly and corrected.

**R15** (earlier version of paper A)
- A sanity criterion was changed before the full run, because fusion exceeding the best single detector is not
  by itself a sign of leakage.
- The incident-level hypothesis H5 was computed on test events only.
- An error in the implementation of a decision criterion was fixed before the final verdicts.
- H5 was restricted to synthetic regimes (too little legitimate traffic on real graphs for a 1/1000 threshold).
- The author raised the compute budget during the round; Enron ran in parallel per seed, protocol unchanged.
- A later recomputation gave different counts for H5 than the first one (noted in `R15_RESULTS.md`).

**R18**
- Found before the runs: some generators depend on `PYTHONHASHSEED`. Existing results of the matched-core SNAP
  protocol, the `emp` variant of the stealth harness, the `cascadebench` environment and the old
  `exp_cascade_enron.py` cannot be reproduced bit for bit. All later runs fix `PYTHONHASHSEED=0`; old tables were
  not recomputed.
- The R18-E acceptance criterion (AUC identical to existing files) was therefore replaced by density
  instrumentation only.
- In `emp2`, sends falling after the week are dropped, which makes the attack smaller; comparing `emp2` with
  `det` mixes the change of gaps with the change of attack size.
- GNN values differ from the reference files on a different CPU architecture.
- Decided after the results: the old `emp` schedule stayed the main variant and `emp2` is reported beside it.

**R19**
- Block A (needs an LLM) had not been run when the results note was written.

**R20**
- Erratum: the dates in the preregistration header are wrong (design and acceptance were recorded on
  21 December 2026, before code and results). Content unchanged.
- Correction: the statement that the GNN regains its advantage over volume only from K = 5 was inaccurate. It
  exceeds volume at K = 3 (+0.06); it exceeds the time-only control only from K = 5.

**R22**
- Cells with window W = 5 for delay 4 were added after the first run (the grid had omitted them); hypotheses and
  rules unchanged.
- Correction: the `fit` mode does not do what the preregistration says (design error): it does not remove dropped
  sends and it narrows the range of start times. The claim that a delayed cascade has a different position
  signature does not follow, and two statements ("the attacker wins the race", "the windowed counter wins only at
  the previous placement") were withdrawn from the dissertation text.

**R24**
- The Enron results of earlier runs were not reproduced, because the earlier run parsed the maildir differently;
  comparisons in R24 are within one run. SNAP reproduced.
- H24-6 as written included the volume detector, whose features do not depend on contacts (design error).

**R25**
- Execution error: the first run of block D computed one week instead of three. The wrong numbers were seen
  before the fix; the block was recomputed with hypotheses and analysis unchanged.
- A descriptive control cell (victim split, test events only) was added after acceptance and before the code.

**R26**
- The preregistered method (campaign-level alerting) failed and, by the stop rule, is not in the paper.
- Side observation: the low detected-campaign shares of R25 are to a large part caused by truncating test
  campaigns, so statements built on them were too pessimistic.

**R27** (corrective runs after review; the preregistration says the hypotheses were not blind)
- Corrections: copies of the same Enron message are removed; GNN node degrees computed from training events only
  are replaced by causal running counts; the start range of unlimited stealthy campaigns is fixed; campaign
  alerts are scored on separate simulations with full test campaigns; background density is measured under the
  joint split.
- A first attempt was wrong (patches were reapplied at every seed: 31 jobs failed and the new-organization block
  ran with doubled features); results were removed and recomputed.
- Deviation: the share of legitimate events with a twin before and after de-duplication and the share of
  repeated SNAP rows were not computed.

**R28** (redesign after review: background that does not depend on K, forwarding only after receipt on the real
graphs, alert thresholds from past traffic; `R28_PREREG.md` accepted 24 December 2026, before code)
- Designed after seeing the results of R20-R27, therefore run on new seeds. It replaced the earlier stealth, delay,
  real-graph stealthy and alert results; the earlier files remain in the repository. R29 has since replaced its
  study-organization stealth, delay and alert results in the paper.
- Clarifications added after acceptance and before the runs, hypotheses unchanged: detector ranks in the combined
  score are percentiles of the legitimate history of the test simulation; infected accounts before the first alarm
  are counted as distinct senders (a lower bound); under `emp` the first send stays in the bucket of infection.
- Of nine hypotheses seven held. H28-C2 (no detector notices more than 20% of campaigns at K <= 3) and H28-C3
  (realized false alarms between 0.5 and 2 per 1000) failed. H28-C1 holds as stated, but at a realized 4.9 false
  alarms per 1000.
- The message of commit `559c802` says "8 of 10"; that is wrong (note in `R28_RESULTS.md`).
- The ablation finding (burst and propagation lower AUC) and the explanation of the threshold failure by
  accumulating counts are post hoc.

**R29** (second redesign after review; `R29_PREREG.md` accepted 24 December 2026, before code)
- Designed after seeing the results of R28, therefore run on new seeds. It addresses three gaps: under `emp` on the
  study organization a first send could precede, inside a bucket, the message that infected the sender (R29 uses the
  `emp2` schedule, where every gap, the first included, is at least one bucket); there was no comparison with local
  features alone; and counts growing from the start of the stream could explain the missed alert budget.
- Of ten hypotheses four held (H29-A2, A3, A4, C5). Failed: H29-A1 (the cascade context beats local features in
  none of six cells), H29-A5 (GNN above plain volume at every K under `emp2`; not at K=1), H29-C1 to C3 (windowed
  inputs do not keep every detector between 0.5 and 2 false alarms per 1000) and H29-C4 (no combination that holds
  the budget notices more than half of the default cascades).
- H29-C5 holds over the combinations that kept the budget, all of which use the cascade context.
- Nothing was recomputed on the real graphs: their 1-hop column comes from the existing R24, R27 and R28 files
  (the preregistration names R28 only) and is descriptive.
- The preregistration plans no further runs before submission.

**R30** (`R30_PREREG.md` accepted 29 December 2026, before code; designed after review of R29 and after seeing the
released script on two logs, so not blind)
- Changes written before the runs, after a code review and seed-99 trials: a run without attack mail in the training
  week has no result and a cell needs 30 of 40 runs; C3 uses seeds 1300-1319 because 300-319 had been used; H30-B3
  concerns the rolling threshold only; the window starts in the second week at the earliest.
- Six of nine hypotheses held. Failed: H30-A1 (local features on the low side in the default cascade), H30-C2 and
  H30-C3.

**R31** (`R31_PREREG.md`, accepted 29 December 2026, before code; changes the stop rule of R30)
- Changes before the runs: the decoy comparison is paired by random keys; H31-B1 is true by construction.
- Deviation after the start: two jobs stopped on a seed whose matched test side was empty; the fix writes an empty
  result for that seed. Two cells have 19 of 20 seeds, so H31-B1 and H31-B2 are not decided.
- Five of eight hypotheses held, H31-C1 failed, two were not decided.

**R32** (`R32_PREREG.md`, accepted 30 December 2026, before code; changes the stop rule of R31 for one purpose)
- Repeats the public-graph alert study on five new draws. H32-1 failed (7 of 10), so the recommendation of windowed
  volume as a detector that keeps the budget was withdrawn, as fixed beforehand. H32-2 held.
- The requirement in the paper that Gate 3 pass in every one of several draws was formulated after these results.

## Acceptance test on your own header log

`code/tool/acceptance_test.py` runs the three gates on a file with `sender recipient unix_time` per line; see
`code/tool/README.md`. It is separate from the experiment code. It uses one window of weeks, so it does not repeat
the draws; the paper reports its output on two public logs (`code/results/tool/`).

## Papers B and C

The map of result files to the tables of paper B is in `code/README.md`. Paper C uses `exp_fab_detection.py`,
`exp_fab_stratified.py`, `exp_rag_poison.py` and `exp_kg_poison_fb15k.py` (FB15k-237 is downloaded separately).
