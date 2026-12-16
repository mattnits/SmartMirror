$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $repoRoot 'backend'
$frontendDir = Join-Path $repoRoot 'frontend'

foreach ($command in @('uv', 'node', 'npm.cmd')) {
    if (-not (Get-Command $command -ErrorAction SilentlyContinue)) {
        throw "$command is missing. See the README quick start."
    }
}

$requiredNode = (Get-Content -LiteralPath (Join-Path $repoRoot '.nvmrc') -Raw).Trim()
$actualNode = (& node --version).Trim()
if ($LASTEXITCODE -ne 0 -or $actualNode -ne "v$requiredNode") {
    throw "Expected Node v$requiredNode; found $actualNode."
}

$uvVersion = (& uv --version).Trim()
if ($LASTEXITCODE -ne 0 -or $uvVersion -notmatch '^uv 0\.13\.15(\s|$)') {
    throw "Expected uv 0.13.15; found $uvVersion."
}

Push-Location -LiteralPath $backendDir
try {
    & uv python install
    if ($LASTEXITCODE -ne 0) { throw 'Python installation failed.' }

    & uv sync --locked
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }

    $requiredPython = (Get-Content -LiteralPath '.python-version' -Raw).Trim()
    $actualPython = (& uv run --locked python --version).Trim()
    if ($LASTEXITCODE -ne 0 -or $actualPython -ne "Python $requiredPython") {
        throw "Expected Python $requiredPython; found $actualPython."
    }
}
finally {
    Pop-Location
}

& npm.cmd --prefix $frontendDir ci
if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }

Push-Location -LiteralPath $repoRoot
try {
    & uv run --project $backendDir --locked pre-commit install
    if ($LASTEXITCODE -ne 0) {
        throw 'Pre-commit hook installation failed.'
    }
}
finally {
    Pop-Location
}

Write-Host 'Development dependencies are ready.'
