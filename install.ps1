# Sets up a local virtual environment and installs the project (with test
# dependencies) into it. Safe to re-run.
$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment in .venv ..."
    python -m venv .venv
}

$pip = ".venv\Scripts\pip.exe"

& $pip install --upgrade pip
& $pip install -e ".[dev]"

Write-Host ""
Write-Host "Setup complete. Activate the environment with:"
Write-Host "  .venv\Scripts\Activate.ps1"
Write-Host "Then run the tests with: pytest"
