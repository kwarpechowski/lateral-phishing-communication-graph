Dear Editor-in-Chief,

We submit the manuscript "Auditing Header-Only Detection of Lateral Phishing on Communication Graphs: Split
Leakage, Evasion by Delay, and Background Density" for consideration as a regular paper in IEEE Transactions on
Network and Service Management.

Lateral phishing is sent from a compromised internal account and passes identity and reputation checks. A security
operations center can monitor the organization's communication graph for it. The paper asks how much of the
reported performance of such monitoring holds once the evaluation is tightened and the attacker adapts:

- splitting by victim, a common safeguard, leaves attack cascades shared between training and test; separating
  cascades as well removes much of the apparent advantage of learned graph models in the stealthier synthetic regimes,
  and on single-sender campaigns in a second harness takes a temporal graph network from AUC 0.93 to chance;
- under a deterministic attack schedule, the surviving hand-crafted signal rests mainly on the sender having received mail shortly before sending, and an
  attacker who delays forwarding by 18 hours removes most of the information it adds beyond attack timing;
- on three real graphs, a control that sees only the time of a message reaches AUC 0.99 under a victim split, and
  simple volume counters rank first in 13 of 14 regimes once cascades are separated.

The paper does not propose a new learning architecture. Its contribution is the audit, the measurements of evasion
and background dependence, and the resulting requirements for deploying such detectors in security management. All
attacks are injected into a synthetic organization and three public communication graphs; the manuscript states
this limit and the remaining artifacts.

A related manuscript by the first two authors, on spear phishing and domain knowledge graphs, is under review at
the Journal of Information Security and Applications. It studies external impersonation and shares no experiments
or results with this submission. Both are part of the first author's doctoral research. The use of generative AI
tools is disclosed in the Acknowledgment.

The manuscript is not under consideration elsewhere, and all authors have approved its submission. The authors
declare no competing interests.

Sincerely,
Kamil Warpechowski (corresponding author)
on behalf of all authors
