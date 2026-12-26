@echo off
rem =====================================================================
rem  R8 - sekwencja 5 procesow, po jednym seedzie (bug LightRAG 1.5.7:
rem  druga instancja w procesie nie zapisuje danych -> 1 seed/proces).
rem  Kazdy proces wznawia sie z checkpointow; Ctrl+C nie traci postepu,
rem  ale przenosi do nastepnego seeda tylko po jego zakonczeniu.
rem =====================================================================
cd /d "%~dp0"

set LLM_BASE_URL=https://api.ai.nask.pl/p/kamilwarpechowski/tst/glm-5-2/v1
for /f "usebackq delims=" %%k in (`powershell -NoProfile -Command "(Get-Content $env:USERPROFILE\.secrets\nask-api-key-tst -Raw).Trim()"`) do set LLM_API_KEY=%%k
set LLM_MODEL=glm-5-2
set PR_ROOT=C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data
set DATASET=nq
set N_QUESTIONS=100

for %%s in (0 1 2 3 4) do (
    echo ================================================================
    echo [R8] seed %%s ...
    echo ================================================================
    set SEEDS=%%s
    python -u run_r8_local.py
    echo [R8] seed %%s zakonczyl sie.
)

echo.
echo [R8] WSZYSTKIE SEEDY ZAKONCZONE - wyniki w results\*r8*.csv
echo Nacisnij klawisz, aby zamknac okno.
pause >nul
