# One command from a fresh checkout to a checked installation, in a virtual environment of its own (.venv).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m venv .venv
$py = ".venv\Scripts\python.exe"
Write-Output "Fetching the packages. On a slow connection this takes a few minutes."
& $py -m pip install --quiet --disable-pip-version-check --timeout 60 --retries 10 -r requirements.txt
if ($LASTEXITCODE) {
    Write-Output "The packages could not be fetched. If the message above says 'from versions: none', pypi.org did not answer in time: run this script again. What it already has is not fetched twice."
    exit $LASTEXITCODE
}
& $py scripts\check_setup.py
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output "Next:  $py -m demo.live     (a small shop, a broken day, and the console at http://127.0.0.1:8460)"
Write-Output "Tests: $py -m pip install -r requirements-dev.txt, then $py -m pytest -q"
