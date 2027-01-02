Dear Editor-in-Chief,

We submit the manuscript "Testing Header-Only Lateral Phishing Detectors Before Deployment" for consideration as a
regular paper in IEEE Transactions on Dependable and Secure Computing.

The paper addresses how to evaluate a security mechanism before it is relied on. Lateral phishing is sent from a
compromised internal account and passes identity and reputation checks, and ranking scores of header-only detectors do
not say whether they can be operated. We propose a three-gate acceptance test based on attacks injected into mail logs:

- leakage: when campaigns are shared between training and test, a classifier that sees only time reaches AUC up to 0.99
  on public communication graphs;
- cheap baselines: volume counters rank first by AUC on public graphs and stay ahead of the cascade context when legitimate examples are
  matched to attacks in time; local features lead on a synthetic organization, by little once the attacker keeps the sender's weekly rhythm;
- alert rate: with daily recalibration, over five repeated draws the false-alarm budget was kept in all five draws by every detector on one
  public graph and by none on the other, so one replay does not settle this gate; on the public graphs, volume with short-window counts noticed
  far more regularly paced stealthy campaigns than the other detectors, irregular ones went almost unnoticed.

The paper does not propose a new learning architecture. Its contribution is the test with its pass criteria and a
script that runs a reduced version of it on a header log, the evidence of what each gate catches, and the limits of replay-based evaluation.
All attacks are injected, they are not a model of measured attacker behavior, and the manuscript states this and the
other threats to validity.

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
