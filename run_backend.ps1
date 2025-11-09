# run_backend.ps1
# Convenience script to start the FastAPI backend in development on Windows PowerShell.
# It activates the project's virtual environment, sets DATABASE_URL (if provided),
# and starts uvicorn with reload enabled.

# set these in your current PowerShell session
$env:REMOTE_REFINER_URL = "https://openrouter.ai/api/v1/chat/completions"
$env:REMOTE_REFINER_KEY = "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"
$env:REMOTE_REFINER_MODEL = "meta-llama/llama-3.3-70b-instruct:free"


param(
    [string]$DatabaseUrl = $env:DATABASE_URL
)

Write-Host "Activating virtual environment..."
. .\.venv\Scripts\Activate.ps1

if (-not $DatabaseUrl -or $DatabaseUrl -eq "") {
    # Example default. Edit this line to match your local MySQL user/password/host.
    $DatabaseUrl = "mysql+pymysql://dbuser:secret@127.0.0.1:3306/ai_class_whisperer"
    Write-Host "No DATABASE_URL provided; using example MySQL URL."
    Write-Host "To override, run: $env:DATABASE_URL = 'mysql+pymysql://user:pass@host:3306/db'`nOr pass -DatabaseUrl to this script."
}

$env:DATABASE_URL = $DatabaseUrl

Write-Host "Starting backend on http://127.0.0.1:8000"
Write-Host "DATABASE_URL = $DatabaseUrl"

python -m uvicorn backend.main:app --reload --port 8000
