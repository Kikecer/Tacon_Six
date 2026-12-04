# Tacon Six frontend

The HTML/CSS/JavaScript prototype is the runnable frontend. It uses no
JavaScript packages. `app.jsx` is a separate, unfinished React prototype and is
not loaded by `index.html`.

## Run locally

Start PostgreSQL and the FastAPI backend first. In PowerShell:

```powershell
Set-Location 'C:\Users\ASIA\OneDrive\Documents\Arduino\tacon-six\Backend'
& 'C:\tacon-six-venv\Scripts\Activate.ps1'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

In another PowerShell window:

```powershell
Set-Location 'C:\Users\ASIA\OneDrive\Documents\Arduino\tacon-six\Frontend'
python -m http.server 5500 --bind 127.0.0.1
```

Open <http://127.0.0.1:5500/index.html>. The frontend requests the API at
`http://127.0.0.1:8000/api`; the backend must allow the `127.0.0.1:5500` CORS
origin.

The dashboard loads recent matches, teams, and competitions from the API.
Historical-results files can be uploaded and processed through the existing
dataset endpoints. Login is only a local demo gate; processing analytics,
AI, and reports are labeled as demonstrations because the current backend
does not provide those APIs. When the API is unavailable, live metrics remain
empty rather than being replaced with sample values.