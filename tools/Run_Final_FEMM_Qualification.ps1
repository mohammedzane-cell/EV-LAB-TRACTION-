param([string]$Output="qualification_ME3", [switch]$Resume)
$ErrorActionPreference = "Stop"
Push-Location (Join-Path $PSScriptRoot "..")
try {
    $python = ".\.venv\Scripts\python.exe"
    if (!(Test-Path $python)) { $python = (Get-Command python -ErrorAction Stop).Source }
    if (!(Test-Path "Registry::HKEY_CLASSES_ROOT\femm.ActiveFEMM")) {
        throw "Install FEMM 4.2 and launch it once to register femm.ActiveFEMM."
    }
    $env:PYTHONPATH = "$PWD\src"
    $env:MPLBACKEND = "Agg"
    & $python -c "import sys, femm, numpy, scipy, matplotlib, evlab; print(sys.version)"
    if ($LASTEXITCODE) { throw "Activate the project environment and install requirements.txt and pyfemm." }
    $flags = @()
    if ($Resume) { $flags += "--resume" }
    & $python -m tools.final_femm $Output @flags
    if ($LASTEXITCODE) { throw "Inspect the last solver error. Retain partial data and use -Resume with unchanged settings." }
    Write-Host "Review summary.md, study.json and convergence.csv under $Output."
} finally { Pop-Location }
