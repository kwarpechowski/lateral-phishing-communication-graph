$vp = "C:\Users\kamilwa_admin\Desktop\doktorat\venv\Scripts\python.exe"
$here = "C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\stage2"
$key = (Get-Content "C:\Users\kamilwa_admin\.secrets\nask-api-key" -Raw).Trim()
$env:LLM_BASE_URL = "https://api.ai.nask.pl/p/ezd-spinacz/dev/glm-5-2/v1"
$env:LLM_API_KEY = $key
$env:LLM_MODEL = "glm-5-2"
$env:PR_ROOT = "C:\Users\kamilwa_admin\Desktop\doktorat\artykuly_bogdan\C-Conference\pr_data"
$env:PYTHONUTF8 = "1"
$lanes = @(
  @{ n="sup_nq_a.log"; args=@("-u","supervise_r8.py","nq","3") },
  @{ n="sup_nq_b.log"; args=@("-u","supervise_r8.py","nq","4") },
  @{ n="sup_hp_a.log"; args=@("-u","supervise_r8.py","hotpotqa","1,2") },
  @{ n="sup_hp_b.log"; args=@("-u","supervise_r8.py","hotpotqa","3,4") }
)
foreach ($l in $lanes) {
  Start-Process -FilePath $vp -ArgumentList $l.args -WorkingDirectory $here `
    -WindowStyle Hidden -RedirectStandardOutput "$here\$($l.n)" -RedirectStandardError "$here\err_$($l.n)"
}
Write-Output "4 lanes started (detached)"
