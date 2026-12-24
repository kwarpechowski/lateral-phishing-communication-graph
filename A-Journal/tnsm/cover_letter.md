Dear Editor-in-Chief,

We submit the manuscript "Can Mail Headers Reveal Lateral Phishing? A Leakage-Aware Evaluation for Security
Operations" for consideration as a regular paper in IEEE Transactions on Network and Service Management.

Lateral phishing is sent from a compromised internal account and passes identity and reputation checks. A security
operations center can monitor the organization's communication graph for it. The paper asks three questions that an
operator has to answer before deploying such a detector:

- does the measured performance survive an evaluation that shares no campaign between training and test? Holding out
  recipients alone leaves campaigns shared, and a classifier that sees only the time bucket of a message then reaches
  AUC up to 0.99 on real graphs.
- which detector should be run? Volume counters lead on the real graphs; cascade features, largely a
  receive-then-send bit at two messages per account, do better on a sparse synthetic background, and their advantage
  shrinks with denser traffic and with a delaying attacker.
- what may the output be used for at a realistic alert budget? Triage, not blocking.

The paper does not propose a new learning architecture. Its contribution is the leakage-aware evaluation protocol, the measurements of evasion
and background dependence, and the resulting requirements for deploying such detectors in security management. All
attacks are injected into a synthetic organization and three public communication graphs, and the manuscript states
this limit and the other threats to validity.

A related manuscript by the first two authors, on spear phishing and domain knowledge graphs, is under review at
the Journal of Information Security and Applications. It studies external impersonation and shares no experiments
or results with this submission. Both are part of the first author's doctoral research. The use of generative AI
tools is disclosed in the Acknowledgment.

The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors
declare no competing interests.

Sincerely,
Kamil Warpechowski (corresponding author)
on behalf of all authors
