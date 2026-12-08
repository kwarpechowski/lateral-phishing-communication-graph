$ErrorActionPreference = 'Stop'
$src = 'B-Journal/submission'
$stage = Join-Path $env:TEMP 'jisa_stage'
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory $stage | Out-Null
Copy-Item "$src\*" $stage -Exclude *.aux -Recurse -Force

New-Item -ItemType Directory "$stage\manuscript" | Out-Null
$man = @('main.tex','main.bbl','main.pdf','supplementary.tex','supplementary.bbl',
         'supplementary.pdf','bibliography.bib','cas-sc.cls','cas-common.sty',
         'cas-model2-names.bst','tables','figures','thumbnails')
foreach ($f in $man) { Move-Item (Join-Path $stage $f) "$stage\manuscript\" }
Move-Item "$stage\Figure_1.pdf","$stage\Figure_2.pdf","$stage\Figure_3.pdf","$stage\Figure_4.pdf" "$stage\manuscript\"

# vitae: wymog JISA — edytowalne pliki osobno (docx + txt)
Move-Item "$stage\vitae.docx" "$stage\vitae\"

# glowny poziom: cover_letter.md, highlights.txt, abstract_plain.txt, vitae/
$zip = 'B-Journal/JISA_submission_package_2026-12-08.zip'
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$stage\*" -DestinationPath $zip
Remove-Item -Recurse -Force $stage
Write-Host ("OK: " + $zip + " (" + [math]::Round((Get-Item $zip).Length/1MB,1) + " MB)")
