Dear Editor-in-Chief,

We submit the manuscript "Testing Header-Only Lateral Phishing Detectors Before Deployment" for consideration as a
regular paper in IEEE Transactions on Network and Service Management.

The paper addresses the management of a network application, the mail service: which header-only detector of lateral
phishing to admit into operation, how to test it beforehand, how to set and maintain its alert threshold, and what load
and actions its alerts entail. Lateral phishing is sent from a compromised internal account and passes identity and
reputation checks, and benchmark figures for detectors of it are easy to overrate. We propose a three-gate acceptance
test that an operator can run on the service's delivery logs with injected attacks, and apply it to four detector
families:

- leakage: a split by recipient alone lets a classifier that sees only time reach AUC up to 0.99 on real graphs;
- cheap baselines: volume counters lead on the real graphs; on a synthetic organization local features lead, mostly
  through a weekly-rhythm property of the injected attack, and volume's lead on the real graphs also depends on how attack mail was injected; rankings did not transfer between testbeds;
- alert rate: thresholds set once on past traffic missed a one-per-1000 budget by up to 100 times; only one detector
  held it in every regime, and it notices few campaigns.

The paper does not propose a new learning architecture. Its contribution is the test with its pass criteria and a script that
runs it on a header log, the evidence of what each gate catches, and the resulting advice for deploying such detectors in security management. All attacks are injected into a
synthetic organization and three public communication graphs, and the manuscript states this limit and the other
threats to validity.

A related manuscript by the first two authors, on spear phishing and domain knowledge graphs, is under review at
the Journal of Information Security and Applications. It studies external impersonation, while this submission studies
attacks from compromised internal accounts, and its research questions and reported results are different. The two
studies do share material: the synthetic organization (the same contact graph of 150 accounts and 556 edges), the
Enron corpus and the estimator of a sender's weekly rhythm. Both are part of the first author's doctoral research. The
use of generative AI tools is disclosed in the Acknowledgment.

This research received no external funding. ORCID iDs: Kamil Warpechowski 0009-0007-2538-3123, Bogdan Ksiezopolski
0000-0003-1904-3222, Pawel Kuras 0000-0002-8658-0821.

The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors
declare no competing interests.

Sincerely,
Kamil Warpechowski (corresponding author)
kwarpechowski@kozminski.edu.pl
on behalf of all authors
