# One command from a fresh checkout to a checked installation, in a virtual environment of its own (.venv).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m venv .venv
$py = ".venv\Scripts\python.exe"
& $py -m pip install --quiet --upgrade pip
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py -m pip install --quiet -r requirements-dev.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $py scripts\check_setup.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output "Next:  $py -m demo.live     (a small shop, a broken day, and the console at http://127.0.0.1:8460)"
