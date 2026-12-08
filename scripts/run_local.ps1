# Start Royal Seventeen locally (serves API + built frontend at http://localhost:8000)
$ErrorActionPreference = "Stop"

Push-Location backend
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Pop-Location
