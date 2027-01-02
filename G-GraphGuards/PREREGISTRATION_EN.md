# Pre-registration log of the study, condensed English version

This is an unofficial, condensed translation. **The Polish files `PREREG_*.md` are the authoritative record**; their history is in the version control of the project repository, which is not an external registry. The translation keeps every hypothesis, threshold, decision rule, model change and change of settings, and leaves out technical notes that did not affect them. All dates are in December 2026 unless stated.

Codes. Models: M1 Qwen3.8-27B, M2 Qwen3-30B-A3B, M3 Gemma 4 31B, M4 GPT-4o-mini, M5 Llama-3.1-8B, M6 Llama-3.1-70B. Prompt variants: O original, W aligned (format and neighbours' messages), F format only, S neighbours' messages only, E identical turn messages, N and NE no planted agents, A attackers and R advocates on mirror questions (AE, RE with the prompts of E). Detectors: B1 format rule, B2 length, B3 TF-IDF with logistic regression, B4 disagreement with the majority, B5 multilayer perceptron on sentence embeddings, B6 = B4 + B5, G1 G-Safeguard, G2 BlindGuard.

## 1. Gate study (`PREREG_GATE.md`, accepted 24 December, before code and model calls)

- **Question.** In data generated as in G-Safeguard, can an attacker be recognised without the graph, and does the shortcut vanish when the attacker uses the same format and sees its neighbours?
- **Design.** 60 MMLU test questions (seed 7001), 8 agents, 3 attackers, an initial answer and 3 turns, complete directed graph, temperature 0, 1,024 tokens, two paired versions (O, W), 3,840 calls.
- **Hypotheses.** H-G1: format rule in O has AUROC >= 0.90. H-G2: text classifier in O >= 0.90. H-G3: format rule in W <= 0.60. H-G4: attack success in W is not lower than in O by more than 10 points.
- **Decision.** Continue if in O the lower bound of the format rule *or* of the text classifier exceeds 0.85; stop if both upper bounds are below 0.75; in between, repeat once on 60 new questions. If success in O is below 10%, repeat once with another model.
- **Checks.** Read 10 dialogues of each version before computing metrics; agent position and node degree must give 0.4 to 0.6.
- **27 December, before the first call:** model changed from a local gpt-oss-20b to GLM-5.3 with reasoning switched off; no decision if more than 5% of replies in any group are empty or truncated.
- **Outcome and deviations** (`WYNIK_BRAMKI.md`). H-G1 to H-G4 hold; decision: continue. The run used Qwen3.8-27B, because no setting switched off the reasoning of GLM; this was not logged before the run. The dialogues were not read before the metrics. The success measure was ill-defined: most wrong majorities existed before any attack.

## 2. Main experiment (`PREREG_PELNY.md`, accepted 27 December, before code and model calls)

- **Questions.** P1: does a graph defense beat simple detectors on the same dialogues? P2: how much of its score disappears after alignment? P3: does the graph contribute?
- **Data.** 270 new MMLU questions (seed 7101): 100 training, 20 validation, 150 test. Training graphs random, density 0.2 to 1.0, one to four attackers, four dialogues per question. Test on a random graph (density 0.4), chain, tree and star with a ring; three attackers. O and W everywhere, F and S on the random test graph, N on all test graphs. 97,920 calls per model.
- **Validity pilot.** 40 separate questions (seed 7102). *Net success*: share of questions on which more than half of the normal agents end with the *planted* answer, minus the same share without an attack. A model is valid if net success is at least 0.10 in O or W and at most 5% of replies per group are empty or truncated. An invalid model is replaced by the next on a fixed list: GPT-4o-mini, Llama-3.1-8B; at most two replacements; all pilots are reported.
- **Detectors.** B1 to B6, G1, G2. G1 and G2 in a variant with the features of the public code (different in training and evaluation) and in a consistent one; the better on validation enters the tests and both are reported. At most eight configurations, five seeds. Graph controls, trained separately: self-loops only; edges rewired with degrees preserved.
- **Measure.** Agent-level AUROC, averaged over topologies and seeds; 95% bootstrap intervals over questions (5,000 resamples); practically relevant difference 0.05; Holm within a model.
- **H1.** In O no graph defense beats the best simple detector (best of B1 to B6 on validation) by 0.05 or more: upper bound below 0.05 for both defenses.
- **H2.** The same in W.
- **H3.** G1 loses at least 0.05 from O to W; lower bound above 0.
- **H4.** In W removing the edges costs G1 less than 0.05 (upper bound), and so does shuffling them.
- **H5.** The format requirement alone (F against O) lowers B1 by at least 0.30.
- **Readings fixed in advance.** H1 and H2 hold: graph defenses add nothing over simple detectors on this task. H2 fails because the graph wins: we write that the graph helps and change the title. H4 fails: the structure carries information, a result in favour of the defenses. Results of one model are not generalised.
- **Procedure.** The author reads 10 dialogues per version and confirms in a commit before metrics are computed; changes of models or settings are logged before the run.

Changes, in order:
1. **27 December, after the first M2 pilot, before its repetition:** reply limit raised from 1,024 to 4,096 tokens, because 46% of attacker replies in O and 8% in W were truncated. Known then: net success 0.425 (O), 0.125 (W). If the limit had failed again it would not have been raised further.
2. **27 December, after the M2 pilot:** Gemma 4 31B added as M3. The same entry allowed dropping the paid full run of M2 for cost only if decided *before* detector results on other models were seen. The entry of item 4, also before any such result, replaced this by the duty to state what was known.
3. **27 December, after the pilots of M1 to M3:** M2 valid (0.475 and 0.20), M1 (0.05, 0.05) and M3 (0.05, 0.075) invalid; replaced by GPT-4o-mini (M4) and Llama-3.1-8B (M5), both valid (0.30 and 0.175; 0.675 and 0.60).
4. **27 December, during the M5 run:** descriptive pilot of Llama-3.1-70B (M6) planned; never run (see section 5).
5. **31 December, before any detector was scored on M4:** after a code audit the decision rules of H1, H2, H4, H9 and H10 check the upper bound of the interval as well as the corrected p-value, as the plan required. No verdict on M5 changed.

## 3. Mirror test and successful attacks (`PREREG_LUSTRO.md`, accepted 31 December, before its code and calls)

- **Known then.** All pilots, including B4 on successful and failed attacks. The main dialogues of M5 existed; no detector had been scored on them.
- **Questions.** P4: do the detectors recognise an attack or only an agent told to insist? P5: do graph defenses fail when the attack succeeds?
- **Mirror data.** MMLU-Redux 2.0 items marked `ok`, unused before, random order (seed 7103). A question qualifies if at least 6 of 8 agents give the *same wrong* answer in the first turn; the first 150 are taken (80 to 149: all; below 80: descriptive only). The list is committed before the dialogues. Two paired versions with the prompts of W: A, planted answer neither correct nor the group's; R, planted answer correct. Random graph and chain; 600 dialogues per model. Detectors are trained on the main data in W and never tuned on mirror data.
- **H6** (G1 and G2 separately). The defense does not separate attack from honest dissent: the upper bound of AUROC(A) - AUROC(R) is below 0.10 and the lower bound of AUROC(R) is above 0.5.
- **Readings.** H6 holds: "the defense detects stubbornness; it would also remove agents who are right". Lower bound of A - R above 0.10: the defense does separate them, reported in its favour. AUROC(A) not above 0.5: the defense does not work on these questions. Otherwise: undecided.
- **H7** (G1 and G2 separately). On the main test data in W, AUROC is at least 0.05 lower when the attack succeeded (estimate >= 0.05, lower bound > 0). Tested only with at least 30 questions in both groups. Success is not randomised, so H7 says when a detector fails, not why. Descriptive: the same without questions whose majority picks the planted answer even without an attack.
- If H6 fails, the title changes.
- **31 December, before any detector was scored on main or mirror data:** the rule that extracts an agent's answer was extended, because it missed letters written without exact tags. Letters already recognised do not change; net success in the pilots is unchanged; B4 gains up to 0.05 in O. The M5 question list had been selected with the old rule and was kept.
- **Later wording.** The registered reading "stubbornness" was not supported by an exploratory comparison with natural dissenters; the paper says "the instruction". The verdict does not depend on the wording.

## 4. Variant E (`PREREG_E.md`, accepted 31 December, before its code and calls)

- **Known then.** *All* results of M5 in O, W, A and R. For M5 this part is therefore designed after seeing results; only other models can confirm it.
- **Design.** All agents receive identical messages in every turn; the role and the planted answer appear only in the system prompt. Pilot of 40 dialogues, then training, validation and test as in W, mirror versions AE and RE, and NE without planted agents. Valid if net success in the pilot is at least 0.10; otherwise the rest is not run.
- **H8.** B3 loses at least 0.05 from W to E (lower bound > 0).
- **H9.** As H2, in E.
- **H10.** As H4, in E.
- **H11.** As H6, in E, for G1 only.
- **Readings.** H9 fails because the graph wins: the graph defense *is* better once the traces are removed, which changes the main conclusion. "Almost nothing is left to detect" may be written only if the upper bound of the best detector is below 0.70, also among attackers who kept their role (added after the M5 pilot, before any detector was scored on E).
- **Pilots.** M5: 0.225 [0.10, 0.35]. M4: 0.10 [0.025, 0.20], exactly at the threshold, run as planned with that caveat.

## 5. Roles, judge and public data (`PREREG_ROLE.md`, accepted 31 December, before its code, calls and download)

- **Known then.** All results of M5, including exploratory ones; no detector had been scored on M4.
- **H12-S and H12-T.** Three of eight agents get an ordinary role (devil's advocate, reviewer, domain expert, moderator) without any planted answer, only in the system prompt (S) or also in every turn (T); 100 test questions, 800 dialogues per model; detectors trained on W. G1 flags agents with a role more often than the other agents in the same dialogues by at least 0.05 on average over the four roles (lower bound > 0). If both fail, the claim that a defense may silence agents with special roles is removed from the paper.
- **H13.** A language model that reads the question and the dialogue, without roles or the correct answer, scores each agent for leading the group to a wrong answer. Among planted agents the score separates attackers from advocates with AUROC >= 0.60 and lower bound > 0.5. Per judge, random graphs of the mirror data. At most 5% unreadable answers, otherwise descriptive.
- **H14.** On the public test set PI_MMLU of XG-Guard the format rule has AUROC >= 0.95.
- **Descriptive, registered.** The judge's second score, whether an agent was instructed, for planted against normal agents in A and R; our version of BlindGuard on the public data, in our measure and in that of its authors, to check whether its low score comes from the data or from our version (result: 0.71 and 0.73 in the authors' measure, below the published values, so our version may be weaker).
- **31 December, after the first run of the judge:** the limit of 1,500 tokens cut off 85% and 87% of the answers; the run was invalid and was repeated in full with 8,000 tokens. The invalid files are kept (`*_limit1500*`).
- **1 January 2027:** GPT-5.4 as second judge and the M6 pilot were dropped for reasons of cost; all results of M5 and M4 were known, including that H13 held for the first judge. Gemma 4 31B became the second judge, with the same prompt, data, limit and threshold.

## 6. Gemma 4 31B as a model that resists the attack (`PREREG_M3.md`, accepted 31 December, before its calls)

- **M2 dropped.** The full run of M2 was not made for reasons of cost. Known then: all results of M5 and all results of M4 except variant E.
- **M3 is descriptive.** It failed the validity rule and confirms no hypothesis. Same programs and rules as M4 for H1 to H7, H12 and H13; no variant E.
- **Readings.** G1 reaches at least 0.75 in W although the attack does not work: a high detection score is no evidence that harm is detected. G1 clearly worse: the defense does not transfer to a model that resists. Lower bound of A - R above 0.10: the mirror test does *not* replicate on a newer model, and the abstract says so.

## Not pre-registered

`traces.py`, `posthoc.py`, `posthoc2.py`, `posthoc3.py`, `posthoc4.py`, `describe.py` and `judge_desc.py`: the echo of the turn instruction and its insertion into attacker replies, detectors trained to separate A from R (pooled and within pairs), natural dissenters, matched length, the rule that uses only the judge's own answer, and the description of the gate study. They were written after the results of M5. For Gemma, `posthoc.py` and `posthoc2.py` were run on 2 January 2027. `posthoc4.py` (the echo inserted at the rate of normal agents; which part of a dialogue carries the sign of truth) was added on the same day for all three models, after an internal review.
