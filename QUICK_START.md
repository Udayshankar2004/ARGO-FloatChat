# FloatChat - Quick Start

A full-stack ocean science chatbot with React frontend and FastAPI backend.

## Prerequisites

- Python 3.8+
- Node.js 14+

---

## 📦 Installation Steps

### **Step 1: Clone/Navigate to Project**

```powershell
cd "c:\Users\Mani ssd\Downloads\Floatchat-main\Floatchat-main"
```

## 🔧 Backend Setup

```powershell
cd backend
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend runs on `http://localhost:8000`

## 🎨 Frontend Setup

```powershell
cd frontend
npm install
npm start
```

Frontend runs on `http://localhost:3000`

## 📊 API Endpoints

- `GET /` → Health check
- `POST /api/chat` → Query marine data

**Example:**
```powershell
curl -X POST http://localhost:8000/api/chat `
  -H "Content-Type: application/json" `
  -d '{"query":"Give numeric SST value","session_id":"web"}'
```

## 🎯 Supported Queries

- "Give numeric SST value"
- "Show SST trend last 7 days"
- "Detect SST anomaly"
- "Show min max SST"
- "What is sea surface temperature?"

## 🛠️ Troubleshooting

**Port already in use:**
```powershell
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

**Dependencies not installing:**
```powershell
pip install -r requirements.txt --force-reinstall
```

**Frontend won't start:**
```powershell
npm cache clean --force
rm -r node_modules
npm install
```

## 📁 Data Source

- NOAA Tides & Currents API (public, no authentication required)
- Real-time sea surface temperature data
- Fallback to simulated data if API is unavailable

---

## 📚 Next Steps

After successful setup:

1. **Explore the code:**
   - Backend: `backend/app/routes/chat.py` - Main API logic
   - Frontend: `frontend/src/App.js` - React UI
   - Services: `backend/app/services/` - Core functionality

2. **Test the API:**
   - Use Postman or curl to test endpoints
   - Read `test_queries.py` for example requests

3. **Modify & Extend:**
   - Add new query types
   - Integrate real AI/LLM service
   - Add database support
   - Deploy to cloud

4. **Read Full Documentation:**
   - `PROJECT_ANALYSIS_REPORT.md` - Complete technical analysis
   - `backend/README.md` - Backend setup details
   - `frontend/README.md` - Frontend details

---

## 💡 Quick Reference

| Task | Command |
|------|---------|
| Activate venv | `venv\Scripts\Activate.ps1` |
| Install Python deps | `pip install -r requirements.txt` |
| Start backend | `python -m uvicorn app.main:app --reload` |
| Install npm packages | `npm install` |
| Start frontend | `npm start` |
| Test backend | `curl http://localhost:8000/` |
| View logs | Check terminal output |
| Clear npm cache | `npm cache clean --force` |
| Kill port 8000 | `netstat -ano \| findstr :8000` then `taskkill /PID X /F` |

---

## ✅ Checklist

- [ ] Python 3.8+ installed
- [ ] Node.js 14+ installed
- [ ] Project cloned/extracted to local machine
- [ ] Backend venv created and activated
- [ ] Backend dependencies installed (`pip install -r requirements.txt`)
- [ ] Backend running on port 8000 (`python -m uvicorn ...`)
- [ ] Backend health check passes (`curl http://localhost:8000/`)
- [ ] Frontend dependencies installed (`npm install`)
- [ ] Frontend running on port 3000 (`npm start`)
- [ ] Browser opens to `http://localhost:3000`
- [ ] Can submit queries and receive responses
- [ ] Check terminal logs for any errors

