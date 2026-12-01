# make_zenodo_archive.ps1 - R12: pakuje pakiet powtarzalnosci pracy A do depozytu Zenodo.
#
# Co pakuje (zgodnie z deklaracja Data availability w main.tex):
#   - generator populacji syntetycznej (code/graph, code/data: 150 personas + realgraphs)
#   - caly kod eksperymentow i analizy (code/experiments, code/analysis, code/cascadebench,
#     code/tests, code/rhythm_est.py, code/gen_tables - wygenerowane tabele)
#   - wyniki, z ktorych powstaja tabele i figury (code/results/*.csv + ci/)
#   - skrypty weryfikacji (scripts/)
#   - README-ZENODO.md + MANIFEST.sha256 (sumy kontrolne)
#
# Czego NIE pakuje: zrodel PDF-ow prac (A-Journal itd. - osobno w repo), .git, _tools,
# __pycache__, logow przebiegow, katalogow submission/.
#
# DECYZJE AUTORA PRZY UPLOADZE (zenodo.org, konto ORCID):
#   - licencja (sugerowane: MIT dla kodu, CC-BY 4.0 dla danych),
#   - metadane: tytul "Reproducibility package for: <tytul pracy A>", autorzy, data, keywords,
#   - po uploadie: wstawic DOI do sekcji Data availability w main.tex i przebudowac PDF.
#
# Uzycie:  powershell -ExecutionPolicy Bypass -File make_zenodo_archive.ps1

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot        # repo root (A-Journal/..)
$stage = Join-Path $PSScriptRoot "zenodo_package"
$zip   = Join-Path $PSScriptRoot ("A_JNCA_reproducibility_package_" + (Get-Date -Format "yyyy-MM-dd") + ".zip")

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage | Out-Null

# 1) kod + dane + wyniki (code/ bez smieci)
$codeDst = Join-Path $stage "code"
New-Item -ItemType Directory -Path $codeDst | Out-Null
robocopy (Join-Path $repo "code") $codeDst /E /XD __pycache__ logs_r9 /XF *.log | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy code/ zakonczyl sie kodem $LASTEXITCODE" }

# 2) skrypty weryfikacji
robocopy (Join-Path $repo "scripts") (Join-Path $stage "scripts") /E /XD __pycache__ | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy scripts/ zakonczyl sie kodem $LASTEXITCODE" }

# 3) README pakietu
$readme = @"
# Reproducibility package (paper A, JNCA submission)

Contents:
- `code/`  - synthetic population generator (`code/graph`, `code/data`), experiment and
  analysis code (`code/experiments`, `code/analysis`, `code/cascadebench`), unit and
  leak tests (`code/tests`), and all computed results (`code/results/*.csv`,
  bootstrap CIs in `code/results/ci/`) from which the paper's tables and figures
  are generated (`code/analysis/gen_tables.py`, `code/analysis/plot_cascade.py`).
- `scripts/` - verification entry points (`verify.sh`).

Requirements: Python 3.10+ with numpy, pandas, scikit-learn, lightgbm, torch;
tectonic (any recent version) to rebuild the PDFs.

Reproduce:  python code/analysis/gen_tables.py && python code/analysis/plot_cascade.py
Verify:     bash scripts/verify.sh   (builds A main + supplementary, runs the leak tests)

Generated tables are checked against `code/gen_tables/*.tex`; every number in the
paper traces to a CSV in `code/results/` (see the paper's Data availability section).
Integrity: `MANIFEST.sha256` (SHA-256 of every file).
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
Write-Host "Nastepny krok (autor): upload na zenodo.org -> DOI -> wstaw do Data availability w main.tex."
