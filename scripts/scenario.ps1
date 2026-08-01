param([Parameter(Position=0)][string]$Command='list',[Parameter(Position=1)][string]$Scenario)
if ($Scenario) { docker compose exec -T api python -m app.cli.scenarios $Command $Scenario } else { docker compose exec -T api python -m app.cli.scenarios $Command }

