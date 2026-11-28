# ✈️ FlightGuard Autonomous Systems

**FlightGuard Autonomous Systems** is a full-stack aerospace telemetry monitoring, predictive maintenance, Remaining Useful Life (RUL) estimation, Explainable AI (XAI) attribution, and multi-agent compliance auditing platform.

Built with a clean **HTML/CSS/JS** frontend deployed on **Vercel**, a **FastAPI** backend service, modular **multi-agent** and **ensemble ML** pipelines, and **MongoDB** persistence with an automatic local **SQLite** fallback.

---

## 🚀 Key Capabilities

* 🎯 **Failure Risk Classification:** Stacking ensemble classifier (`RandomForestClassifier` + `GradientBoostingClassifier` + `LogisticRegression` meta-learner inside a `StandardScaler` pipeline) trained on telemetry features (`operating_hours`, `vibration_level`, `egt_celsius`, `ambient_temp_c`).
* ⏳ **Remaining Useful Life (RUL) Estimation:** Physics-informed and risk-adjusted RUL estimator computing expected operating hours remaining under thermal, vibration, and airframe stress.
* 🔍 **Explainable AI (XAI) Attribution:** Local feature attribution engine ranking each telemetry input by impact direction and percentage contribution so maintenance teams know *why* a risk score was raised.
* 🤖 **Decoupled Multi-Agent Layer (`agents/`):**
  * `telemetry_agent.py` (`TelemetryMonitoringAgent`): Detects threshold anomalies and assigns `NOMINAL`, `MODERATE`, `ELEVATED`, or `CRITICAL` tiers.
  * `xai_audit_agent.py` (`XAIAuditAgent`): Maps risk tier and RUL to actionable maintenance windows (`Immediate Action (< 48 Hours)`, `Schedule Within 2 Weeks`, `Routine Next Check`, `Nominal / Healthy`) and compiles compliance audit summaries.
  * `orchestrator.py` (`FlightGuardOrchestrator`): Coordinates `ml_models/` and `agents/` into a single unified audit payload.
* 🗄️ **Dual-Mode Persistence (`db/`):** Uses **MongoDB** (`MONGODB_URI` / `MONGO_DB_NAME`) for cloud deployments and seamlessly falls back to local **SQLite** (`db/flightguard.db`) when `MONGODB_URI` is unset.
* 🖥️ **Zero-Streamlit Web Console (`frontend/`):** Lightweight HTML, CSS, and Vanilla JS dashboard with one-click telemetry presets (`Nominal`, `Elevated`, `Critical`), live API health checks, XAI driver breakdown, risk-tier filtering, and persisted audit history.

---

## 🛠️ Technology Stack

| Layer | Technologies & Tools |
| :--- | :--- |
| 🎨 **Frontend** | HTML5, CSS3, Vanilla JavaScript (`async/await`, Fetch API, `localStorage`) |
| ▲ **Frontend Hosting** | Vercel (`frontend/vercel.json` SPA/static routing) |
| ⚡ **Backend API** | Python 3.11+, FastAPI, Uvicorn, Pydantic v2, Starlette CORSMiddleware |
| 🧠 **Machine Learning & XAI** | scikit-learn (`StackingClassifier`, `RandomForestClassifier`, `GradientBoostingClassifier`, `LogisticRegression`, `StandardScaler`, `Pipeline`), NumPy, pandas |
| 🤖 **Multi-Agent Architecture** | Custom Python agent classes (`TelemetryMonitoringAgent`, `XAIAuditAgent`, `FlightGuardOrchestrator`) |
| 🗄️ **Database** | MongoDB (`pymongo`, `telemetry_audits` collection) with automatic local SQLite (`sqlite3`) fallback |
| 🧪 **Testing & Tooling** | `pytest`, FastAPI `TestClient`, `httpx`, Git, `.gitignore`, `.gitattributes` |

---

## 📁 Repository Structure

```text
flightguard-autonomous-systems/
├── agents/
│   ├── __init__.py
│   ├── telemetry_agent.py            # Telemetry anomaly detection & risk tier classification
│   ├── xai_audit_agent.py            # Maintenance window directives & compliance audit text
│   └── orchestrator.py               # End-to-end ML + agent orchestration pipeline
├── backend/
│   ├── __init__.py
│   ├── api.py                        # FastAPI application, routes & CORS middleware
│   ├── schemas.py                    # Pydantic request/response validation schemas
│   └── engine.py                     # Service layer bridging orchestrator and database
├── db/
│   ├── __init__.py
│   └── database.py                   # MongoDB (MONGODB_URI) + local SQLite fallback
├── frontend/
│   ├── index.html                    # Telemetry input, XAI readout & audit history UI
│   ├── styles.css                    # Responsive dark telemetry dashboard styling
│   ├── app.js                        # Presets, API client, state rendering & filters
│   └── vercel.json                   # Vercel routing configuration
├── ml_models/
│   ├── __init__.py
│   ├── stacking_ensemble_engine.py   # Stacking ensemble risk probability model
│   ├── rul_estimator.py              # Remaining Useful Life (RUL) estimator
│   └── xai_explainer.py              # Local XAI feature attribution engine
├── data/
│   └── aircraft_telemetry_dataset.csv
├── tests/
│   ├── __init__.py
│   └── test_flightguard.py           # Unit, orchestrator & FastAPI endpoint tests
├── .gitignore
├── .gitattributes
├── requirements.txt
└── README.md
```

---

## 🔄 Architecture & Request Flow

1. **Client** (`frontend/`) sends a telemetry payload via `POST /audit` to the FastAPI backend.
2. **Validation** (`backend/schemas.py`) validates numeric bounds and required fields using `TelemetryAuditRequest`.
3. **Orchestration** (`agents/orchestrator.py`) runs `StackingRiskEnsemble`, `RULEstimator`, and `XAIAttributionEngine` from `ml_models/`, then passes results through `TelemetryMonitoringAgent` and `XAIAuditAgent`.
4. **Persistence** (`db/database.py`) stores the audit record in MongoDB (`telemetry_audits`) if `MONGODB_URI` is configured, or in SQLite (`db/flightguard.db`) locally.
5. **Response & UI** returns structured JSON (`TelemetryAuditResponse`) to the frontend, updating risk badges, RUL hours, XAI drivers, and the audit history table.

---

## 💻 Local Setup & Execution

### 1️⃣ Clone & Install Dependencies

```bash
git clone https://github.com/pushkars17/flightguard-autonomous-systems.git
cd flightguard-autonomous-systems
pip install -r requirements.txt
```

### 2️⃣ Configure Environment Variables

**Windows (PowerShell):**

```powershell
$env:MONGODB_URI="mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
$env:MONGO_DB_NAME="flightguard_db"
$env:ALLOWED_ORIGINS="*"
```

**Linux / macOS / Git Bash:**

```bash
export MONGODB_URI="mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
export MONGO_DB_NAME="flightguard_db"
export ALLOWED_ORIGINS="*"
```

**Local Fallback:** If `MONGODB_URI` is not set, `db/database.py` automatically creates and uses `db/flightguard.db` (SQLite).

### 3️⃣ Start the FastAPI Backend

```bash
uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000
```

Interactive OpenAPI docs will be available at <http://127.0.0.1:8000/docs>.

### 4️⃣ Launch the Frontend

Open `frontend/index.html` directly, or serve `frontend/` via a static server:

```bash
python -m http.server 5500 --directory frontend
```

Then confirm **Backend API URL** is set to `http://127.0.0.1:8000`.

### 5️⃣ Run Tests

```bash
pytest -v
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Service health and active database backend status |
| `GET` | `/health` | Health probe returning API status and DB metadata |
| `POST` | `/audit` | Runs ML + multi-agent audit on telemetry input and persists the record (`201 Created`) |
| `GET` | `/audits` | Lists saved audits (`?limit=50&risk_tier=CRITICAL\|ELEVATED\|MODERATE\|NOMINAL\|ALL`) |

### 📨 Sample `POST /audit` Request

```json
{
  "aircraft_id": "FG-A320-01",
  "operating_hours": 2450.0,
  "vibration_level": 1.85,
  "egt_celsius": 685.0,
  "ambient_temp_c": 31.0
}
```

---

## 🌐 Hosting & Platforms

| Part | Platform | Platform Link | Live URL |
| :--- | :--- | :--- | :--- |
| 📦 **Source Code** | GitHub | [github.com](https://github.com/) | [pushkars17/flightguard-autonomous-systems](https://github.com/pushkars17/flightguard-autonomous-systems) |
| 🎨 **Frontend** (HTML/CSS/JS) | ▲ Vercel | [vercel.com](https://vercel.com/) | [flightguard-autonomous-systems.vercel.app](https://flightguard-autonomous-systems.vercel.app) |
| ⚡ **Backend** (FastAPI) | 🚀 Render | [render.com](https://render.com/) | [flightguard-api.onrender.com](https://flightguard-api.onrender.com) |
| 🗄️ **Database** (cloud) | 🍃 MongoDB Atlas | [mongodb.com/atlas](https://www.mongodb.com/atlas) | Connected via `MONGODB_URI` |
| 💾 **Database** (local fallback) | SQLite | [sqlite.org](https://www.sqlite.org/) | `db/flightguard.db` |

> Interactive API docs: [flightguard-api.onrender.com/docs](https://flightguard-api.onrender.com/docs)

---

## 👨‍💻 Author

**Pushkar Sharma**

GitHub: [@pushkars17](https://github.com/pushkars17)
