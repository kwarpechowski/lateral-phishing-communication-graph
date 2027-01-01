<!-- SZKIC (27.12.2026), cel: Knowledge-Based Systems. Do uzupelnienia przed zgloszeniem:
  [C/D]   decyzja autorow: czy proponujemy recenzentom powiazane rekopisy
  Osobno: highlights.txt, deklaracja konfliktu interesow (.docx z narzedzia Elsevier). Recenzja single anonymized. -->

# Cover letter — Knowledge-Based Systems

Dear Editor-in-Chief,

We submit the manuscript **"Validating a knowledge store that writes to itself: Planted claims in retrieval-augmented loops"** for consideration as a research article in *Knowledge-Based Systems*.

**The question.** Systems built on retrieval-augmented generation increasingly store their own conclusions and retrieve them later. Such a store needs maintenance rules: which claims to believe, which to re-test, when to ask for several sources, what to remove as redundant. We ask how four such rules behave when someone plants a false claim.

**The approach.** We combine a synthetic loop with known utilities (27,945 runs, including repeated configurations), where the strength of an attack can be measured against theory, with a live loop in which a language model judges retrieved text (17,042 runs, one small store per question).

**Main findings.**

- In the synthetic loop a planted claim takes over once its bias exceeds a threshold that scales with the utility gap to the best genuine claim. Re-testing the leading claims, sound advice against noise, lowers this threshold at high noise.
- In the live loop, storing conclusions is a trade-off. With three poison copies it lowers the share of runs that adopt the planted answer from 0.90 to 0.50, but without an attack it lowers accuracy from 0.86 to 0.65 (0.88 to 0.76 in a pre-registered test on 120 new questions).
- A judge that counts the sources it reads withholds true answers that have one source. When each has three, it raises the attacker's success, in fixed and in random order.
- A count of source identifiers recorded when notes are stored protects the true answer while the attacker uses one account (gold wins 0.87 of runs against 0.48 without a gate), and does worse than no gate with three accounts. It needs several genuine sources per answer, and it was not compared with a judge count over the whole store.
- Removing near-duplicates raises clean accuracy by 0.23 (two corpora pooled). Its effect on the attack cannot be separated from that repair, and paraphrased poison passes it.

**Fit to the journal.** The paper treats the validation and maintenance of a knowledge store that a system both reads and writes, and relates it to the classical anomalies of rule bases, truth maintenance and truth discovery. Its practical result is a set of checks for operating such a store.

**Limits stated in the manuscript.** The live loop uses one judge, one source of questions and a separate small store per question, and most of its outcomes are decided at a claim's first test. The recorded identifiers are correct by construction; how to issue them and keep them from being taken over was not studied.

**Rigor and reproducibility.** Hypotheses and decision thresholds were frozen before each run in an internal, version-controlled log (in Polish), not an external registry. For the early synthetic rounds and the first two live sets the log and the results entered version control together. Table S2 of the supplement lists every verdict, including those that failed; analyses made after seeing the data are marked. Code, the log, per-run records and the scripts behind all tables and figures are deposited on Zenodo (DOI 10.5281/zenodo.25866298).

**Related manuscripts.** The convergence theorem is a preprint by the second author and colleagues (arXiv:2611.03034). The evidence gate comes from a manuscript by the first three authors submitted to *Neurocomputing* ("Seed Noise Makes Neural Model Search a Selection Problem and Tabular Benchmarks Overconfident"), and the corroboration gate from a manuscript in preparation by the first and fourth authors on attacks on organizational knowledge graphs. The present paper defines both gates in full, says that they come from our unpublished work, and shares no experiments or results with these manuscripts. [C/D: We can provide both manuscripts to the reviewers as confidential supplementary material.] This work is part of the first author's doctoral research; the dissertation has not been published.

**Declarations.** The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors declare no competing interests. The use of generative AI tools is disclosed in the manuscript; this includes the support passages written for one of the live runs, which are released with the data.

Sincerely,

Kamil Warpechowski (corresponding author)
Kozminski University, ul. Jagiellońska 57/59, 03-301 Warsaw, Poland; NASK National Research Institute, Warsaw, Poland
kwarpechowski@kozminski.edu.pl

Paweł Kuraś
Kozminski University, Warsaw, Poland
pkuras@kozminski.edu.pl

Daniel Kleczyński
Rzeszów University of Technology, Rzeszów, Poland
d.kleczynski@prz.edu.pl

Bogdan Księżopolski
Kozminski University, Warsaw, Poland
bogdan.ksiezopolski@kozminski.edu.pl
