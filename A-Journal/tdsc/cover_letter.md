Dear Editor-in-Chief,

We submit the manuscript "Testing Header-Only Lateral Phishing Detectors Before Deployment" for consideration as a
regular paper in IEEE Transactions on Dependable and Secure Computing.

The paper addresses how to evaluate a security mechanism before it is relied on. Lateral phishing is sent from a
compromised internal account and passes identity and reputation checks, and benchmark figures for header-only
detectors of it are easy to overrate. We propose a three-gate acceptance test that an operator can run on its own
header logs with injected attacks, and apply it to four detector families:

- leakage: a split by recipient alone lets a classifier that sees only time reach AUC up to 0.99 on real graphs;
- cheap baselines: volume counters lead on the real graphs, and local features lead on a synthetic organization; both
  leads depend largely on how the attack mail was injected, and the rankings did not transfer between testbeds;
- alert rate: thresholds set once on past traffic missed a budget of one false alarm per 1000 messages by up to 100
  times; only one detector held it in every regime, and it notices few campaigns.

The paper does not propose a new learning architecture. Its contribution is the test with its pass criteria and a
script that runs it on a header log, the evidence of what each gate catches, and the resulting advice on deploying such
detectors. All attacks are injected into a synthetic organization and three public communication graphs, and the
manuscript states this limit and the other threats to validity.

An earlier version of this work was submitted to IEEE Transactions on Network and Service Management
(TNSM-2026-13252), which declined it without review as outside its scope.

A related manuscript by the first two authors, on spear phishing and domain knowledge graphs, is under review at the
Journal of Information Security and Applications. It studies external impersonation, while this submission studies
attacks from compromised internal accounts, and its research questions and reported results are different. The two
studies do share material: the synthetic organization (the same contact graph of 150 accounts and 556 edges), the
Enron corpus and the estimator of a sender's weekly rhythm. Both are part of the first author's doctoral research. The
use of generative AI tools is disclosed in the Acknowledgments.

This research received no external funding. ORCID iDs: Kamil Warpechowski 0009-0007-2538-3123, Bogdan Ksiezopolski
0000-0003-1904-3222, Pawel Kuras 0000-0002-8658-0821.

The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors declare
no competing interests.

Sincerely,
Kamil Warpechowski (corresponding author)
kwarpechowski@kozminski.edu.pl
on behalf of all authors
