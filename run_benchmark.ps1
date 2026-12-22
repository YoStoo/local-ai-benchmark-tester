# Local AI Speed & Accuracy Tester launcher for Windows.
# Usage:
#   powershell -ExecutionPolicy Bypass -File .\run_benchmark.ps1
#   powershell -ExecutionPolicy Bypass -File .\run_benchmark.ps1 --demo
#   powershell -ExecutionPolicy Bypass -File .\run_benchmark.ps1 --models llama3.1:8b,qwen2.5:14b

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

function Get-Python {
    foreach ($candidate in @("py -3", "python", "python3")) {
        try {
            if ($candidate -eq "py -3") {
                $version = & py -3 -c "import sys; print(sys.version_info[0])" 2>$null
                if ($version -eq "3") { return @("py", "-3") }
            } else {
                $version = & $candidate -c "import sys; print(sys.version_info[0])" 2>$null
                if ($version -eq "3") { return @($candidate) }
            }
        } catch {
            continue
        }
    }
    throw "Python 3.10+ was not found. Install it from https://www.python.org/downloads/ and tick 'Add python.exe to PATH'."
}

$pythonCmd = Get-Python

if (-not (Test-Path ".venv")) {
    Write-Host "Creating a local virtual environment in .venv ..."
    if ($pythonCmd.Count -eq 2) {
        & $pythonCmd[0] $pythonCmd[1] -m venv .venv
    } else {
        & $pythonCmd[0] -m venv .venv
    }
}

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    throw "Virtual environment Python was not found at $venvPython"
}

& $venvPython -m pip install --upgrade pip | Out-Null
& $venvPython -m pip install -e . | Out-Null

$demo = $false
$forward = @()
foreach ($arg in $args) {
    if ($arg -eq "--demo") { $demo = $true }
    $forward += $arg
}

if ($demo) {
    Write-Host "Running demo benchmark (no GPU required)..."
} else {
    Write-Host "Running live benchmark against Ollama or LM Studio..."
}

& $venvPython -m local_ai_bench @forward
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Open report.html in your browser, or read BENCHMARK_RESULTS.md."
