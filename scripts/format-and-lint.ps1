$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $repoRoot 'backend'
$frontendDir = Join-Path $repoRoot 'frontend'
$scriptsDir = Join-Path $repoRoot 'scripts'
$ruffConfig = Join-Path $backendDir 'pyproject.toml'
$failedSteps = [System.Collections.Generic.List[string]]::new()

foreach ($command in @('uv', 'npm')) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "$command is missing. Run the project setup first."
    }
}

function Invoke-QualityStep {
    param(
        [string]$Name,
        [scriptblock]$Command
    )

    Write-Host "`n$Name"
    & $Command
    if ($LASTEXITCODE -ne 0) {
        $failedSteps.Add($Name)
    }
}

Invoke-QualityStep 'Fix Python lint and imports' {
    & uv run --project $backendDir --locked ruff check --config $ruffConfig --fix $backendDir $scriptsDir
}
Invoke-QualityStep 'Format Python' {
    & uv run --project $backendDir --locked ruff format --config $ruffConfig $backendDir $scriptsDir
}
Invoke-QualityStep 'Fix frontend lint' {
    & npm --prefix $frontendDir run lint -- --fix
}
Invoke-QualityStep 'Format TypeScript' {
    & npm --prefix $frontendDir run format
}

Invoke-QualityStep 'Lint Python' {
    & uv run --project $backendDir --locked ruff check --config $ruffConfig $backendDir $scriptsDir
}
Invoke-QualityStep 'Check Python formatting' {
    & uv run --project $backendDir --locked ruff format --check --config $ruffConfig $backendDir $scriptsDir
}
Invoke-QualityStep 'Lint frontend' {
    & npm --prefix $frontendDir run lint
}
Invoke-QualityStep 'Check frontend formatting' {
    & npm --prefix $frontendDir run format:check
}

if ($failedSteps.Count -gt 0) {
    throw "Quality checks failed: $($failedSteps -join ', ')"
}

Write-Host "`nFormatting and lint checks passed. Review and stage any changed files before committing."
