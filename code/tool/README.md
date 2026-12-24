# Acceptance test for header-only lateral-phishing detectors

Runs the three gates of the paper on your own header log. Input: one delivery per line, `sender recipient unix_time`
(spaces or commas); identifiers may be pseudonyms. The log is read locally and only aggregate figures are written.

```
pip install numpy==2.4.2 scikit-learn==1.8.0 lightgbm==4.7.0
python acceptance_test.py LOG --seeds 5 --json report.json
```

Options: `--candidate {volume,local,context}`, `--weeks` (window length, at least 4), `--budget`, `--tolerance`
(gate 3), `--margin` (gate 2), `--control-margin` (gate 1). Choose them before looking at the output.

Limits: attacks are injected, so this says how detectors behave on your traffic under this attack model, not how they
detect real intrusions. Tabular detectors only (no graph network). It uses six weeks by default (`--weeks`, at least 4): history, then one
week of training, one of calibration and one of operation.
This script is separate from the experiment code that produced the figures in the paper, and its output is not
reported there.
