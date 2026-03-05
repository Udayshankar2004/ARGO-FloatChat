# FloatChat Backend

A minimal FastAPI backend for FloatChat.

## Quick Start

1. Create/activate a virtual environment (optional if already set):

```powershell
Push-Location "A:\floatchat\backend"
python -m venv venv
venv\Scripts\Activate.ps1
Pop-Location
```

2. Install dependencies:

```powershell
Push-Location "A:\floatchat\backend"
venv\Scripts\python.exe -m pip install -r requirements.txt
Pop-Location
```

3. Run the dev server:

```powershell
Push-Location "A:\floatchat\backend"
venv\Scripts\python.exe -m uvicorn app.main:app --reload
Pop-Location
```

## API

- `GET /` → Health message
- `POST /chat` → Body: `{ "query": "your question" }`
## Data Sources

### Real ARGO Data (ERDDAP Integration)
The backend now fetches **real ARGO float data** from NOAA's ERDDAP servers:

**Primary Features:**
- ✅ Real-time ARGO profiles (temperature, salinity)
- ✅ Global float coverage
- ✅ Automatic fallback to simulated data
- ✅ Regional filtering (Atlantic, Pacific, Indian Ocean)
- ✅ Depth profiles from 0-2000 meters

**ERDDAP Servers Used:**
- NOAA CoastWatch: `https://coastwatch.pfeg.noaa.gov/erddap`
- Public access - no authentication required

**Example Queries:**
```
"Show ARGO temperature profile"
"ARGO salinity in the Pacific"
"What is dissolved oxygen?"
"Temperature profile 1000m depth"
```

### Fallback Data
If ERDDAP is unavailable:
- System uses simulated oceanographic profiles
- Data is still formatted same way
- Source metadata indicates "Simulated"