Dear Editor-in-Chief,

We are writing about our submission "Testing Header-Only Lateral Phishing Detectors Before Deployment", submitted on
24 December 2026. After submitting it we found two limitations that change how its main comparison should be read, and
we ask to replace the manuscript with a corrected version before it goes to reviewers.

The manuscript reports that, on three real graphs, a volume counter leads in 13 of 14 attack regimes, and that on the
synthetic organization local features (contact, rhythm, degrees) beat volume counters. Analyses that we ran after
submission show that both leads depend strongly on how the attack is injected. On the real graphs, injected mail goes
to earlier addressees regardless of how often they were written to, so it is practically never a sender's first
message to a recipient, and a stealthy account sends one message at a time whereas legitimate deliveries cluster. On
the synthetic organization, under the deterministic schedule with at most two messages per account and under the
empirical schedule, the lead comes from a single input, a bit saying whether the sender has written in the same weekly
slot before, which the injected attack ignores and legitimate mail mostly follows. In addition, the way we sample
legitimate test messages favors volume counters by up to 0.07 AUC.

The corrected version states this in the abstract, in the data description, in the results of the second gate with the
measured values, in the third gate, in the decision table, among the threats to validity and in the conclusion. The
measured values of the original submission are unchanged; we add the measurements made after submission, and the
scripts that produce them will be added to the public repository.

If a replacement is not possible at this stage, please let us know whether you prefer that we withdraw the submission
and submit the corrected version as a new one, or that we make the change during revision.

We apologize for the inconvenience.

Sincerely,
Kamil Warpechowski (corresponding author)
kwarpechowski@kozminski.edu.pl
on behalf of all authors
