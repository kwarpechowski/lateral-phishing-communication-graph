# Cover letter — Computer Networks

---

Dear Editor-in-Chief,

Please find attached our manuscript "Detecting Email Impersonation on an
Organizational Multiplex Network: Cross-Layer Inconsistency and the
Rhythm-Leak Pitfall", which we submit to Computer Networks as a full-length
article, with supplementary material.

The paper addresses a network security problem: detecting external email
impersonation without reading message content. The organization's
communication network is modelled as a multiplex over its accounts, and an
attack is detected through its inconsistency with the layers and with the
sender's weekly rhythm.

Main findings. On a synthetic organization of 150 personas, the structural and
OSINT layers raise AUC from 0.70 (contacts only) to 0.88 and, at a 1%
false-positive rate, remove the false alarms on legitimate new senders.
Sensitivity to cold impersonation stays low (0.06), so the detector is a triage
aid and not a standalone filter; forged identities reduce it to the
contacts-only level. On Enron headers we show that estimating the sender rhythm
on the whole history inflates the sensitivity of a rhythm-only detector from
0.03 to 0.73, a pitfall relevant to any rhythm-based email detector. The OSINT
layers are synthetic, and the paper states this limit throughout.

Disclosure of a related manuscript. A companion manuscript, "Testing
Header-Only Lateral Phishing Detectors Before Deployment" (Warpechowski,
Księżopolski and Kuraś), is submitted to IEEE Transactions on Dependable and
Secure Computing. It studies an internal account that has been taken over,
whereas the present paper studies external impersonation. The two share the
public Enron corpus and the idea of a weekly-slot sender rhythm, but no
experiments or results.

The synthetic personas and the two text corpora used in the case study were
generated with a large language model (GLM 5.2, temperature-0 decoding); the
use of AI assistance in preparing the work is declared in the manuscript. The
data are public (Enron) or produced by the reproducibility package archived on
Zenodo (https://doi.org/10.5281/zenodo.25427621), which carries the paper's
earlier working title.

The manuscript is not under consideration elsewhere, and the authors declare no
competing interests.

Sincerely,
Kamil Warpechowski (corresponding author), Bogdan Księżopolski, Paweł Kuraś
