# make_zenodo_archive.ps1 - BJ6: pakuje pakiet powtarzalnosci pracy B do depozytu Zenodo.
#
# Co pakuje (zgodnie z deklaracja Data availability w main.tex B):
#   - generator populacji syntetycznej (code/graph, code/data: 150 personas + realgraphs)
#     i generator korpusow tekstowych (code/data/twin_generator.py; korpusy w code/results)
#   - caly kod eksperymentow i analizy (code/experiments, code/analysis, code/cascadebench,
#     code/tests, code/gen_tables - wygenerowane tabele)
#   - wyniki, z ktorych powstaja tabele i figury (code/results/*.csv + ci/)
#   - skrypty weryfikacji (scripts/)
#   - README-ZENODO.md + MANIFEST.sha256 (sumy kontrolne)
#
# Czego NIE pakuje: zrodel PDF-ow prac (B-Journal itd. - osobno w repo), .git, _tools,
# __pycache__, logow przebiegow (logs_r9), katalogow submission/.
#
# DECYZJE AUTORA PRZY UPLOADZE (zenodo.org, konto ORCID; osobny rekord lub nowa
# wersja rekordu pracy A — zgodnie z TODO-AUTOR w bibliography.bib):
#   - licencja (sugerowane: MIT dla kodu, CC-BY 4.0 dla danych),
#   - metadane: tytul "Reproducibility package for: <tytul pracy B>", autorzy, data,
#     keywords (spear phishing, multiplex graph, email security, reproducibility),
#   - po uploadzie: wstawic DOI do \bibitem warpechowski2026zenodoB (pole doi/
#     note w bibliography.bib) i przebudowac main.pdf.
#     BJ8: DONE — paczka wgrana, DOI 10.5281/zenodo.24949665 wstawione do
#     bibliography.bib (nie przebudowywac paczki bez potrzeby: ZIP w rekordzie
#     Zenodo ma zostac zgodny z wyslana wersja; nowa wersja paczki = nowy upload
#     do tego samego rekordu).
#
# Uzycie:  powershell -ExecutionPolicy Bypass -File make_zenodo_archive.ps1

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot        # repo root (B-Journal/..)
$stage = Join-Path $PSScriptRoot "zenodo_package"
$zip   = Join-Path $PSScriptRoot ("B_JISA_reproducibility_package_" + (Get-Date -Format "yyyy-MM-dd") + ".zip")

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage | Out-Null

# 1) kod + dane + wyniki (code/ bez smieci)
$codeDst = Join-Path $stage "code"
New-Item -ItemType Directory -Path $codeDst | Out-Null
robocopy (Join-Path $repo "code") $codeDst /E /XD __pycache__ logs_r9 /XF *.log | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy code/ zakonczyl sie kodem $LASTEXITCODE" }

# 2) skrypty weryfikacji (bez wyjsciowych _wc.txt)
robocopy (Join-Path $repo "scripts") (Join-Path $stage "scripts") /E /XD __pycache__ /XF *_wc.txt | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy scripts/ zakonczyl sie kodem $LASTEXITCODE" }

# 3) README pakietu
$readme = @"
# Reproducibility package (paper B, Journal of Information Security and Applications submission)

Contents:
- `code/`  - synthetic population generator (`code/graph`, `code/data`: 150 twin
  personas, organizational graph, real Enron-derived graphs), the text-corpus
  generator (`code/data/twin_generator.py`; the two corpora of the content
  experiment are archived as `code/results/benign_corpus.csv` and
  `code/results/generated_corpus.csv`), experiment and analysis code
  generated with GLM 5.2 at temperature 0 (the ready-made persona files
  ship in the package: `code/data/twins/`), (`code/experiments` - multiplex/fabrication/susceptibility/baselines/
  late-fusion/Enron experiments, `code/analysis` - table and figure
  generation, `code/cascadebench`, `code/tests` - anti-leak tests), and all
  computed results (`code/results/*.csv`, bootstrap CIs in `code/results/ci/`)
  from which the paper's tables and figures are generated
  (`code/analysis/gen_tables.py`, `code/analysis/plot_figures.py`,
  `code/analysis/plot_org_case.py`).
- `scripts/` - verification entry points (`verify.sh` builds the paper,
  runs the leak tests, the oracle guard, the word counter and the PDF checks).

Requirements: Python 3.10+ with numpy, pandas, scikit-learn, lightgbm
  (exact versions in `code/requirements.txt`); tectonic (any recent version)
  to rebuild the PDFs.

Reproduce:  python code/analysis/gen_tables.py
           python code/analysis/plot_figures.py
           python code/analysis/plot_org_case.py
Verify:     bash scripts/verify.sh
  (builds the B-Journal main + supplementary PDFs, runs the anti-leak tests,
  the temporal-oracle guard, the abstract/word limits and the PDF hygiene
  checks; exit code 0 = everything clean)

Generated tables are checked against `code/gen_tables/*.tex`; every number in
the paper traces to a CSV in `code/results/` (see the paper's Data
availability section). Integrity: `MANIFEST.sha256` (SHA-256 of every file).
"@
Set-Content -Path (Join-Path $stage "README-ZENODO.md") -Value $readme -Encoding UTF8

# 4) manifest SHA-256
$files = Get-ChildItem $stage -Recurse -File
$lines = foreach ($f in $files) {
    $h = (Get-FileHash $f.FullName -Algorithm SHA256).Hash
    ($h + "  " + $f.FullName.Substring($stage.Length + 1))
}
Set-Content -Path (Join-Path $stage "MANIFEST.sha256") -Value $lines -Encoding UTF8

# 5) zip
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zip
$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "OK: $zip ($mb MB)"
Write-Host "BJ8: DOI paczki B przydzielony: 10.5281/zenodo.24949665 (juz w bibliography.bib — warpechowski2026zenodoB)."
