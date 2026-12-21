<!-- SZKIC (21.12.2026). Do uzupelnienia przed zgloszeniem:
  [RUN2]  akapit o bramce korroboracji po wynikach runu 2 (PLAN.md Wpis 14a); wariant A albo B nizej, drugi usunac
  [DOI]   DOI archiwum Zenodo pracy E
  [C/D]   decyzja autorow: czy dolaczamy rekopisy C i D jako material dla recenzentow
  [EMAIL] adres korespondencyjny: w main.tex jest kwarpechowski@kozminski.edu.pl, w liscie A kamil.warpechowski@kozminski.edu.pl - ujednolicic
  [KLECZ] e-mail D. Kleczynskiego
  Sprawdzic recznie w Guide for Authors Information Sciences (strona blokuje automatyczny dostep):
  limit slow streszczenia (teraz 244), highlights (5 x <= 85 znakow), liczba slow kluczowych (6),
  wymagania dla rysunkow, czy recenzja jest single- czy double-anonymized (od tego zalezy strona tytulowa). -->

# Cover letter — Information Sciences

Dear Editor-in-Chief,

We submit the manuscript **"Iterate, Test, Poison: Convergence of Retrieval Loops under Memory Poisoning"** for consideration as a research article in *Information Sciences*.

**The question.** Agentic retrieval-augmented generation (RAG) systems write their own conclusions back to memory, so each round partly reads the output of earlier rounds. Memory poisoning, in which an attacker plants notes in that memory or in the corpus, is a known threat to such systems. It has so far been measured empirically: how often an attack succeeds and how that rate rises with the number of planted notes. There is no account of *when* a self-correcting loop should resist poisoning and when it should not.

**The approach.** We show that a memory-writing retrieval loop is an iterate–test loop in the sense of a recent convergence theorem for iterative improvement processes, and that memory poisoning breaks exactly one of the theorem's assumptions: that tests are unbiased. This mapping turns a security question into a question about learning loops with memory. It predicts a *threshold* in the attack strength rather than a slope, centred on the utility gap between the best genuine claim and the planted one, and it states which defences should and should not move that threshold. A short capture condition (Proposition 1) makes the role of the gap precise.

**Main findings.** All experiments were pre-registered, with hypotheses and decision thresholds frozen before each run, and failed criteria are reported as failed.

- On a synthetic knowledge landscape (about 28,000 runs over five rounds) the threshold exists, is sharp and tracks the gap: at fixed noise it grows one for one with the gap (slope 1.04), and on a crossed design of six landscapes and six noise levels it lies within 0.7–1.4 times the gap in 32 of 36 cells, with a systematic drift from undershoot to overshoot as noise grows.
- Append-only memory makes decaying, one-shot poison sticky, so end-of-run success rates understate exposure.
- The two defences split cleanly. A corroboration gate raises the attacker's cost from one to *m* sources without moving the threshold. An evidence gate that re-tests the leading claims, the standard remedy for selection noise, *lowers* the threshold at high noise, because resolving the top comparison faster serves a biased leader.
- On a live channel, with an LLM judge reading retrieved text (GLM-5.2, 48 SciQ questions), the threshold law does not transfer: the operative dose is repetition, a plain "according to the course textbook" cue is enough, and the believed gap does not protect. The theory holds where tests are measurements and fails, in a predictable way, where tests are reading.
- [RUN2 — wariant A, jeśli H10a i H10b spełnione:] A corroboration gate whose sources are counted by the judge itself separates truth from near-duplicate poison when genuine answers have independent support, [and resists / but does not resist] paraphrased poison that forges the corpus's own source labels.
- [RUN2 — wariant B, jeśli nie:] A corroboration gate whose sources are counted by the judge itself is not fooled by notes that merely name different journals, but it withholds the truth as well, turning a poisoning attack into a denial of answers.

**Fit to the journal.** The paper connects a formal result on iterative learning processes with a controlled empirical study of intelligent information systems that learn from their own outputs. Its contribution is methodological as much as applied: it shows how a convergence theorem can be used to predict, before deployment, the attack strength at which a learning loop with memory changes its belief, and it identifies the condition (score-additive tests versus text-reading judges) under which such predictions hold. This places it within the journal's scope of machine learning, knowledge-based and intelligent information systems.

**Rigor and reproducibility.** The pre-registration log, with all frozen configurations and recorded deviations, is part of the reproducibility package together with the code, the per-run records and the scripts that generate every table and figure from them. The pre-registration is internal to the project repository and archived with the data, not held by an external registry; the manuscript says so. Live-layer confidence intervals come from a bootstrap over questions, because runs of the same question are strongly correlated. The package is deposited on Zenodo (DOI [DOI]).

**Related manuscripts.** The convergence theorem the paper builds on is a preprint by the second author and colleagues (arXiv:2611.03034). The evidence gate and the noise-to-gap law are taken from a manuscript by the three authors submitted to *Neurocomputing* ("Seed Noise Makes Neural Model Search a Selection Problem and Tabular Benchmarks Overconfident"), and the corroboration gate from a manuscript in preparation by the first author and B. Księżopolski on attacks on organizational knowledge graphs. The present paper defines all assumptions and both gates in its own text, shares no experiments or results with these manuscripts, and does not depend on them for its conclusions. [C/D: We can provide both manuscripts to the reviewers as confidential supplementary material.] This work is part of the first author's doctoral research; the dissertation has not been published.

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
