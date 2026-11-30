# Highlights + cover letter (Neurocomputing, Elsevier)

## Highlights

Elsevier: 3–5 punktów, **max 85 znaków każdy** (ze spacjami). Propozycja:

1. `Every configuration of three MLP search spaces is trained 24 times (73,728 runs)` — 82 ✓
2. `After a few hundred runs, 96-98% of efficient searches' regret is selection` — 76 ✓
3. `Single-evaluation search overstates shipped accuracy by 0.3-2.9 pp` — 66 ✓
4. `Re-training five finalists matches the 1,000-run quality with about 240 runs` — 76 ✓
5. `Tabular benchmarks halve reported regret and change the winner on 7/8 datasets` — 79 ✓

## Cover letter (EN, do wklejenia w Editorial Manager)

> Dear Editor,
>
> We are pleased to submit our manuscript "Seed noise makes neural model search a
> selection problem and tabular benchmarks overconfident" for consideration in
> Neurocomputing.
>
> Neural architecture search and hyperparameter optimization typically train each
> candidate configuration once and ship the best-scoring one. We show that this
> practice, and the tabular benchmarks used to study it, systematically misreport
> both the quality and the accuracy of the shipped model. To measure this against a
> ground truth the search never sees, we trained every configuration of three
> neural-network search spaces 24 times (73,728 runs) and re-analysed the HPOBench
> tabular benchmark with held-out folds.
>
> Our main findings: (1) once a few hundred training runs have been spent, almost
> all of the regret of standard optimizers is selection among near-ties, not
> discovery; (2) shipping on a single run overstates reported accuracy by 0.3-2.9
> percentage points; (3) budget-neutral remedies -- re-training five finalists,
> shipping by a lower confidence bound, or an evidence gate -- remove this excess,
> letting regularized evolution reach its 1,000-run quality with 76% fewer runs;
> (4) tabular benchmarks that score a search on the runs it re-reads report
> roughly half the true regret and change the winning method on seven of eight
> datasets.
>
> The work is empirical, concerned with neural-network training and its evaluation,
> and has direct implications for how Neurocomputing readers run and report model
> searches; we believe it fits the journal's scope. All data (73,728 runs), the
> testbed, and scripts reproducing every figure and table are public at
> https://github.com/zxhouse/iterate-test-ml under the MIT license. The manuscript
> is not under consideration elsewhere, and all authors have approved the
> submission. A generative AI usage declaration is included, per Elsevier policy.
>
> Suggested reviewers (no collaborations or conflicts; all cited in the manuscript):
> - C. Bouthillier (variance in ML benchmarks; Ref. [10]) — Mila, Université de Montréal
> - M. Lindauer (SMAC, NAS best practices; Refs. [20], [33], [43]) — Leibniz University Hannover / LAION
> - K. Jamieson (best-arm identification, Hyperband; Refs. [29], [38]) — UW-Madison
>
> Thank you for your consideration.
>
> Sincerely,
> Paweł Kuraś (corresponding author), Daniel Kleczyński, Kamil Warpechowski

**Uwagi przed użyciem:**
- Zweryfikować afiliacje sugerowanych recenzentów przed wysyłką (Lindauer przeniósł się do LAION/AEW — sprawdzić aktualność).
- Link do repo w liście działa tylko po wykonaniu checklisty repo (`repo-checklista.md`) — **push przed wysyłką**.
- Elsevier wymaga osobno: declaration of interests (jest w manuskrypcie ✓), AI declaration (jest ✓), author statement CRediT (jest ✓).
