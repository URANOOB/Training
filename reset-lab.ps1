$answer = Read-Host 'This removes all local lab data. Type RESET to continue'
if ($answer -ne 'RESET') { Write-Host 'Cancelled.'; exit 0 }
docker compose down -v
Remove-Item .env -ErrorAction SilentlyContinue
& "$PSScriptRoot/start-lab.ps1"

