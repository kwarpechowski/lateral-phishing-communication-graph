# Reproducibility package (paper B, Journal of Information Security and Applications submission)

Contents:
- code/  - synthetic population generator (code/graph, code/data: 150 twin
  personas, organizational graph, real Enron-derived graphs), the text-corpus
  generator (code/data/twin_generator.py; the two corpora of the content
  experiment are archived as code/results/benign_corpus.csv and
  code/results/generated_corpus.csv), experiment and analysis code
  generated with GLM 5.2 at temperature 0 (the ready-made persona files
  ship in the package: code/data/twins/), (code/experiments - multiplex/fabrication/susceptibility/baselines/
  late-fusion/Enron experiments, code/analysis - table and figure
  generation, code/cascadebench, code/tests - anti-leak tests), and all
  computed results (code/results/*.csv, bootstrap CIs in code/results/ci/)
  from which the paper's tables and figures are generated
  (code/analysis/gen_tables.py, code/analysis/plot_figures.py,
  code/analysis/plot_org_case.py).
- scripts/ - verification entry points (erify.sh builds the paper,
  runs the leak tests, the oracle guard, the word counter and the PDF checks).

Requirements: Python 3.10+ with numpy, pandas, scikit-learn, lightgbm
  (exact versions in code/requirements.txt); tectonic (any recent version)
  to rebuild the PDFs.

Reproduce:  python code/analysis/gen_tables.py
           python code/analysis/plot_figures.py
           python code/analysis/plot_org_case.py
Verify:     bash scripts/verify.sh
  (builds the B-Journal main + supplementary PDFs, runs the anti-leak tests,
  the temporal-oracle guard, the abstract/word limits and the PDF hygiene
  checks; exit code 0 = everything clean)

Generated tables are checked against code/gen_tables/*.tex; every number in
the paper traces to a CSV in code/results/ (see the paper's Data
availability section). Integrity: MANIFEST.sha256 (SHA-256 of every file).
