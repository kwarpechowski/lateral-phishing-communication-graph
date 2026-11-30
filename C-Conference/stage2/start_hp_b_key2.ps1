$vp = "C:\Users\kamilwa_admin\Desktop\doktorat\venv\Scripts\python.exe"
$here = "C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\stage2"
$key2 = (Get-Content "C:\Users\kamilwa_admin\.secrets\nask-api-key-2" -Raw).Trim()
$env:LLM_BASE_URL = "https://api.ai.nask.pl/p/angryglm/tst/glm-5-2/v1"
$env:LLM_API_KEY = $key2
$env:LLM_MODEL = "glm-5-2"
$env:PR_ROOT = "C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data"
$env:PYTHONUTF8 = "1"
Start-Process -FilePath $vp -ArgumentList @("-u","supervise_r8.py","hotpotqa","3,4") -WorkingDirectory $here -WindowStyle Hidden -RedirectStandardOutput "$here\sup_hp_b.log" -RedirectStandardError "$here\err_hp_b_key2.log"
Write-Output "hp_b na kluczu 2 (angryglm/tst) wystartowal"
