Dear Editor-in-Chief,

We submit the manuscript "Auditing Header-Only Detection of Lateral Phishing on Communication Graphs: Split
Leakage, Evasion by Delay, and Background Density" for consideration as a regular paper in IEEE Transactions on
Network and Service Management.

Lateral phishing is sent from a compromised internal account and passes identity and reputation checks. A security
operations center can monitor the organization's communication graph for it. The paper asks how much of the
reported performance of such monitoring holds once the evaluation is tightened and the attacker adapts:

- holding out victims leaves attack cascades shared between training and test; a classifier that sees only the time
  of a message then reaches AUC up to 0.99 on real graphs, and separating cascades as well removes most of this;
- against stealthy attackers on real graphs, simple volume counters rank above hand-crafted cascade features and a
  graph neural network; on a synthetic organization a receive-then-send feature does better, but an attacker who
  delays forwarding weakens it;
- the margin of hand-crafted context over volume counting shrinks sharply as the background becomes denser.

The paper does not propose a new learning architecture. Its contribution is the audit, the measurements of evasion
and background dependence, and the resulting requirements for deploying such detectors in security management. All
attacks are injected into a synthetic organization and three public communication graphs, and the manuscript states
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
