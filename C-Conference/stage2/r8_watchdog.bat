@echo off
setlocal
rem Watchdog for paper-C R8 experiments (run by Task Scheduler every 10 min).
rem Usage: r8_watchdog.bat <dataset> <seeds> <logfile>
set DATASET=%1
set SEEDS=%2
set LOG=%~dp0%3
set /p KEY=<C:\Users\kamilwa_admin\.secrets\nask-api-key

powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object {$_.CommandLine -match ('supervise_r8.py ' + '%DATASET%')}).Count" > "%TEMP%\r8_cnt.txt"
set /p CNT=<"%TEMP%\r8_cnt.txt"
if "%CNT%"=="0" (
  echo [%DATE% %TIME%] starting %DATASET% >> "%LOG%"
  start "" /min cmd /c "set PYTHONUTF8=1&& set LLM_BASE_URL=https://api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1&& set LLM_API_KEY=%KEY%&& set LLM_MODEL=glm-5-2&& set PR_ROOT=C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data&& python -u supervise_r8.py %DATASET% %SEEDS% >> %LOG% 2>&1"
)
exit /b 0
