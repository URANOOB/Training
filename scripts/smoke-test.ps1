$ErrorActionPreference='Stop'
$checks=@('http://localhost:8000/health/live','http://localhost:8000/docs','http://localhost:9090/-/healthy','http://localhost:3001/api/health','http://localhost:3100/ready','http://localhost:3000/api/health','http://localhost:8080')
foreach($url in $checks) {
  $ready=$false
  for($attempt=1; $attempt -le 12; $attempt++) {
    try { Invoke-WebRequest $url -UseBasicParsing *> $null; $ready=$true; break } catch { Start-Sleep -Seconds 3 }
  }
  if(-not $ready) { throw "Smoke test failed: $url did not become ready." }
  Write-Host "OK $url"
}
$login=Invoke-RestMethod http://localhost:8000/api/v1/auth/login -Method Post -ContentType application/json -Body '{"email":"support@noclab.local","password":"training123"}'
if (-not $login.access_token) { throw 'Login smoke test failed' }; Write-Host 'OK login'
$metrics=Invoke-RestMethod 'http://localhost:9090/api/v1/query?query=http_requests_total'
if ($metrics.status -ne 'success') { throw 'Prometheus metric query failed' }; Write-Host 'OK Prometheus metrics'
$grafanaUser=$env:GRAFANA_ADMIN_USER; if (-not $grafanaUser) { $grafanaUser='admin' }
$grafanaPassword=$env:GRAFANA_ADMIN_PASSWORD; if (-not $grafanaPassword) { $grafanaPassword='noclabadmin' }
$basic=[Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("${grafanaUser}:${grafanaPassword}"))
$dashboards=$null
for($attempt=1; $attempt -le 12; $attempt++) {
  try {
    $dashboards=Invoke-RestMethod 'http://localhost:3001/api/search?query=API%20Golden%20Signals' -Headers @{Authorization="Basic $basic"}
    if ($dashboards | Where-Object {$_.title -eq 'API Golden Signals'}) { break }
  } catch {
    # Grafana can report healthy before its migrations and dashboard provisioning finish.
  }
  Start-Sleep -Seconds 3
}
if (-not ($dashboards | Where-Object {$_.title -eq 'API Golden Signals'})) { throw 'Grafana dashboard was not provisioned after waiting for startup' }; Write-Host 'OK Grafana dashboard'
docker compose exec -T api python -m app.cli.scenarios activate retry_storm_rate_limit
docker compose exec -T api python -m app.cli.scenarios deactivate retry_storm_rate_limit
Write-Host 'OK scenario engine'
