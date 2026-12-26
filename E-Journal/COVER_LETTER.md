<!-- SZKIC (22.12.2026), cel: Knowledge-Based Systems. Do uzupelnienia przed zgloszeniem:
  [DOI]   DOI archiwum Zenodo pracy E
  [C/D]   decyzja autorow: czy dolaczamy rekopisy C i D jako material dla recenzentow
  [EMAIL] adres korespondencyjny: w main.tex jest kwarpechowski@kozminski.edu.pl, w liscie A kamil.warpechowski@kozminski.edu.pl - ujednolicic
  [KLECZ] e-mail D. Kleczynskiego
  NIESPRAWDZONE w Guide for Authors KBS (strona wydawcy blokuje automatyczny dostep): limit slow streszczenia
  i dlugosci artykulu, highlights, liczba slow kluczowych, wymagania dla rysunkow, rodzaj recenzji
  (od niego zalezy strona tytulowa). -->

# Cover letter — Knowledge-Based Systems

Dear Editor-in-Chief,

We submit the manuscript **"Iterate, Test, Poison: Convergence of Retrieval Loops under Memory Poisoning"** for consideration as a research article in *Knowledge-Based Systems*.

**The question.** Agentic retrieval-augmented generation (RAG) systems write their own conclusions back to the store they later retrieve from. A false entry, once accepted, can become evidence for itself. Work on poisoning mostly reports how often an attack succeeds. We ask what a planted claim does to the loop: at what strength it takes over, how long it stays, and which knowledge-validation rules stop it.

**The approach.** We map a memory-writing retrieval loop onto a recent convergence theorem for iterate–test processes. Memory poisoning breaks one of its assumptions, that tests are unbiased, which suggests a threshold in attack strength centred on the utility gap between the best genuine claim and the planted one. The formal step is a direct consequence of the strong law of large numbers. The contribution is empirical: how far finite loops deviate from this prediction, what common defences do to the threshold, and where the prediction stops applying.

**The message.** Validation done inside a self-writing loop (re-testing the leading claim, letting the judge count sources, storing the loop's own conclusions) did not protect it from planted claims, and in some regimes helped the attacker. Collapsing repeated notes helped against copies. Provenance has to be checked outside the text.

**Main findings.**

- In a synthetic knowledge landscape (27,945 runs in five rounds) the threshold scales with the gap: over a sixfold range of gaps at fixed noise it stays within 0.58–1.07 of the gap, and across six landscapes and six noise levels it lies within 0.7–1.4 times the gap in 32 of 36 cells. It drifts upward with noise mainly because the attacker must outbid the luckiest of many barely tested claims (an optimizer's curse).
- At low noise and with sparse re-testing, poison that decays after one injection can stay in place, so end-of-run success understates exposure.
- Re-testing the two leading claims, a remedy for selection noise, removes that accidental protection and lowers the threshold at high noise. A corroboration gate raises the attacker's cost from one to *m* fabricated sources, by construction, and leaves the threshold unchanged.
- With an LLM judge reading retrieved text (GLM-5.3, SciQ, 13,682 runs) the dose is the number of poison copies rather than an additive bias (fixation 0.40, 0.65 and 0.90 at one, two and three copies without write-back in retrieval). One copy is most dangerous on questions whose answer string is missing from the retrieved corpus (0.81 of runs against 0.20); a pre-registered run on 120 new questions confirmed the association with the gap that led to this finding.
- A corroboration gate whose sources are counted by the judge itself is not a defence in this channel. When each answer has one source, it withholds the truth on all 48 clean questions. When each answer has three, it admits the truth on 46 of 48 clean questions but raises fixation by 0.10–0.13 at two or three poison copies. Both gate runs tested the true answer first.

- Writing conclusions back to memory amplifies whichever claim leads, true or planted, and without any attacker it lowers clean accuracy from 0.86 to 0.65. With the loop's own notes kept out of retrieval, three poison copies win in 0.90 of runs.
- Deduplicating retrieval, the loop's own notes included, reduces the effect of three copies (fixation 0.48 to 0.33, borderline after correction) and raises clean accuracy by 0.23, but paraphrased poison passes it. An embedding-cluster filter lowers fixation mainly by leaving the judge without evidence.

In the live layer, 319 of 321 captures with random proposal order happen at the target's first test. It therefore measures one early comparison and whether its result is kept, not convergence, and the manuscript says so.

**Fit to the journal.** The paper is about how a knowledge-based system maintains a store that it both reads and writes, and about which acceptance rules keep false knowledge out of it. Its practical message is that corroboration has to be verified outside the retrieved text, that re-validating the leading claim is not a protection against poisoning, and that a store fed by its own conclusions should be deduplicated even when no attacker is present.

**Rigor and reproducibility.** Hypotheses and decision thresholds were frozen before each run. Several failed, and Table 4 of the manuscript lists every verdict, including those that failed or were met only in part. The pre-registration is internal to the project repository and archived with the data, not held by an external registry; the manuscript says so. Confidence intervals for the live layer come from a bootstrap over questions, because runs of the same question are correlated. Code, the pre-registration log, per-run records and the scripts behind the tables and figures are deposited on Zenodo (DOI [DOI]).

**Related manuscripts.** The convergence theorem is a preprint by the second author and colleagues (arXiv:2611.03034). The evidence gate comes from a manuscript by the three authors submitted to *Neurocomputing* ("Seed Noise Makes Neural Model Search a Selection Problem and Tabular Benchmarks Overconfident"), and the corroboration gate from a manuscript in preparation by the first author and B. Księżopolski on attacks on organizational knowledge graphs. The present paper defines both gates in its own text, does not cite the two manuscripts because they are not yet published, and shares no experiments or results with these manuscripts. [C/D: We can provide both manuscripts to the reviewers as confidential supplementary material.] This work is part of the first author's doctoral research; the dissertation has not been published.

**Declarations.** The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors declare no competing interests. The use of generative AI tools is disclosed in the manuscript, in the section before the references; this includes the support passages written for one of the live runs, which are released with the data.

Sincerely,

Kamil Warpechowski (corresponding author)
Kozminski University, ul. Jagiellońska 57/59, 03-301 Warsaw, Poland; NASK National Research Institute, Warsaw, Poland
[EMAIL]

Paweł Kuraś
Kozminski University, Warsaw, Poland
pkuras@kozminski.edu.pl

Daniel Kleczyński
Rzeszów University of Technology, Rzeszów, Poland
[KLECZ]
