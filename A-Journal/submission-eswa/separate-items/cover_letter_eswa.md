# Cover letter — Expert Systems with Applications

Dear Editor-in-Chief,

We submit the manuscript **"Detecting Lateral Phishing on Organizational Communication Graphs: Cascade Signals, Detector Fusion, and Leak-Aware Evaluation"** for consideration as a full-length research article in *Expert Systems with Applications*.

**The problem.** Lateral phishing is sent from a genuinely compromised internal account. Sender, address, relationship and often the content are legitimate, so content and reputation filters let it through. Business Email Compromise, of which lateral phishing is the inside-out variant, caused adjusted losses of about USD 3.05 billion in 2025 according to the FBI's Internet Crime Complaint Center.

**The system.** We design and test an intelligent triage system for a security operations center. It scores every message event on the organization's communication graph from headers alone, without reading content. Three complementary detectors run side by side: a volumetric detector, a hand-crafted receiving-side cascade context, and a temporal graph network. A pre-registered, out-of-fold logistic fusion layer merges their percentile ranks and hands a ranked queue to analysts.

**Main findings.** We test the system on a synthetic organization and on three real communication graphs (Enron, email-Eu-core, CollegeMsg) under a leak-aware protocol.

- No single detector wins everywhere. On a sparse background the cascade context ranks stealthy attacks at every pacing level (AUC 0.61–0.79) while volume stays near chance. On full-density real streams volume catches every plain attacker (AUC 0.87–0.99), but an adaptive insider who writes only to past contacts cuts its sensitivity at a 1% false-positive rate nearly four-fold.
- The supervised fusion is the best or statistically tied with the best detector in 23 of 26 regimes, so the defender does not have to pick one detector in advance. The paper reports the three regimes where it fails, as fixed by the pre-registration.
- The protocol exposes an evaluation trap that inflates rhythm features: the sender's true schedule flags stealthy attacks (AUC 0.77–0.79), while a label-blind estimate from earlier weeks does not (0.53–0.69).
- Section 6.2 turns these results into five guidelines for building and running such a system.

**Fit to the journal.** The manuscript reports the design, testing and practical guidelines of an intelligent system applied to an organizational problem: risk assessment and information management in an organization's own e-mail traffic, drawing on network analysis, neural networks and knowledge discovery from communication data. Its contribution is a tested detection system and the map of conditions under which each of its signals holds, not a new metaphor-based algorithm.

**Rigor and reproducibility.** The fusion procedure, hypotheses and success criterion were pre-registered, and the results are reported whether they confirm the hypotheses or not. Key comparisons are reported with bootstrap 95% confidence intervals over random seeds and with time-shuffle controls. The reproducibility package (code, generator, population and all result files) is deposited on Zenodo; its DOI is given on the title page and withheld from the anonymized manuscript.

**Related manuscript.** A companion manuscript by the first two authors, "Spear Phishing as a Violation of the Domain Knowledge Graph: Cross-Layer Inconsistency, Organizational Susceptibility, and the Rhythm-Leak Pitfall", is under review at the *Journal of Information Security and Applications*. Its cover letter refers to the present work under an earlier working title, "Lateral Phishing as a Violation of the Organizational Communication Graph: Cascade Dynamics and Leak-Aware Evaluation". The two papers share the public Enron corpus and the weekly-slot rhythm estimator, but address different threats and share no experiments or results. The present paper studies an internal account taken over by an attacker whose phishing cascades through the contact graph. The companion studies external impersonation that violates the consistency of a multiplex of domain-knowledge layers. Both papers observe that rhythm features computed from a sender's true schedule inflate results, each in its own experiments: here for cascade detectors on the synthetic stealth harness, there for the multiplex detector on Enron. Both papers are part of the first author's doctoral research; the dissertation has not been published.

**Declarations.** The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors declare no competing interests. The use of generative AI tools is disclosed in the manuscript, in the section before the references. Under the journal's double-anonymized review, author details, the CRediT statement, the competing-interests declaration and the data DOI are on the separate title page.

Sincerely,

Kamil Warpechowski (corresponding author)
Kozminski University, ul. Jagiellońska 57/59, 03-301 Warsaw, Poland; NASK National Research Institute, Warsaw, Poland
kamil.warpechowski@kozminski.edu.pl

Bogdan Księżopolski
Kozminski University, Warsaw, Poland

Paweł Kuraś
Kozminski University, Warsaw, Poland
pkuras@kozminski.edu.pl
