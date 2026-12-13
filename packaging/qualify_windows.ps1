# Run from a checkout with the pinned dependencies installed and its venv active.
# Writes the tested wheel, logs and genuine graphics frames to a fresh folder.
param([string]$OutputDirectory = (Join-Path $env:TEMP ("evlab-qualification-" + [guid]::NewGuid())))
$ErrorActionPreference = "Stop"
$sourceRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
New-Item -ItemType Directory -Path $OutputDirectory -ErrorAction Stop | Out-Null
$qualificationRoot = (Resolve-Path $OutputDirectory).Path
$previousPath = $env:PYTHONPATH
Push-Location $qualificationRoot
try {
    Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber |
        Out-File system.txt
    Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion |
        Out-File -Append system.txt
    python -m pip wheel --no-deps --no-build-isolation --wheel-dir . $sourceRoot
    if ($LASTEXITCODE -ne 0) { throw "Wheel build failed" }
    $wheel = (Get-ChildItem *.whl).FullName
    Get-FileHash $wheel | Out-File wheel-hash.txt
    python -m pip install --no-deps --target installed $wheel
    if ($LASTEXITCODE -ne 0) { throw "Wheel installation failed" }
    $env:PYTHONPATH = (Resolve-Path installed).Path
    python -m evlab --smoke smoke
    if ($LASTEXITCODE -ne 0) { throw "Installed application smoke checks failed" }
    python (Join-Path $sourceRoot "tools/lab3d_render_check.py") --out frames > rendering.json
    if ($LASTEXITCODE -ne 0) { throw "Rendering or interaction check failed" }
    Write-Output "Qualification evidence saved to $qualificationRoot"
} finally {
    $env:PYTHONPATH = $previousPath
    Pop-Location
}
