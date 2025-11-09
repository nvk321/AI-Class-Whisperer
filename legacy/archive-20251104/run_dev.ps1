# Run the development Flask server for AI-Class-Whisperer
# Usage: .\.venv\Scripts\Activate.ps1; .\run_dev.ps1
if (-not (Test-Path -Path .venv)) {
    Write-Host "No virtualenv found in .venv. Create one first: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}
Write-Host "Activating virtualenv and starting Flask dev server on http://127.0.0.1:5000" -ForegroundColor Green
. .\.venv\Scripts\Activate.ps1
# Disable Flask's file-watching reloader to avoid repeated restarts triggered by
# changes inside the virtualenv (for example, heavy packages like torch writing
# metadata files). The app checks DISABLE_FLASK_RELOADER and will not use the
# reloader if set to "1".
$env:DISABLE_FLASK_RELOADER = '1'
python app.py
