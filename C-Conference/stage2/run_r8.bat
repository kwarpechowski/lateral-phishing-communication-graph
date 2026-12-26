@echo off
rem =====================================================================
rem  R8 - jednorazowe uruchomienie (NIE uruchamiac dwa razy!)
rem  Postep wznawiany z r8_work (doc_status + cache LLM).
rem =====================================================================
cd /d "%~dp0"

set LLM_BASE_URL=https://api.ai.nask.pl/p/kamilwarpechowski/tst/glm-5-2/v1
for /f "usebackq delims=" %%k in (`powershell -NoProfile -Command "(Get-Content $env:USERPROFILE\.secrets\nask-api-key-tst -Raw).Trim()"`) do set LLM_API_KEY=%%k
set LLM_MODEL=glm-5-2
set PR_ROOT=C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data
set DATASET=nq
set N_QUESTIONS=100
rem SEEDS domyslnie 0,1,2,3,4 (prerejestracja R8-C2)

echo [R8] env OK, startuje python (logi ponizej, Ctrl+C = przerwanie; postep nie ginie)
python -u run_r8_local.py
echo.
echo [R8] proces zakonczyl sie. Nacisnij klawisz, aby zamknac okno.
pause >nul
