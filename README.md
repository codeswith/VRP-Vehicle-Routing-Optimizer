# 🚚 Vehicle Routing Optimizer

### AI-Powered Supply Chain & Vehicle Route Optimization Platform

![Next.js](https://img.shields.io/badge/Next.js-16-black?logo=next.js)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![OR-Tools](https://img.shields.io/badge/Google-OR--Tools-4285F4)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql)
![Neo4j](https://img.shields.io/badge/Neo4j-5-008CC1?logo=neo4j)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow)

---

## 📌 Overview

**Vehicle Routing Optimizer** is an application for planning and comparing vehicle routes across a supply chain.

Import supplier, depot, and customer locations using CSV files, create a traditional baseline routing plan, and generate an optimized plan using Google OR-Tools.

The application provides interactive dashboards, route maps, supply-chain graphs, and sensitivity analysis to evaluate different fleet and delivery scenarios.

Its integrated **AI Studio** uses PostgreSQL full-text retrieval and Neo4j graph lookups to answer questions using project and optimization run data.

## ✨ Features

- 🔐 **User Authentication:** Secure user accounts with JWT authentication.
- 📁 **CSV Data Management:** Import and manage supplier, depot, and customer locations.
- 🚛 **Vehicle Route Optimization:** Capacitated vehicle routing using Google OR-Tools.
- 🏭 **Multiple Depots:** Support for multiple depots and mixed vehicle types.
- ⏱️ **Time Windows:** Delivery time windows and route-duration constraints.
- 📊 **Baseline Comparison:** Compare traditional routing strategies against optimized plans.
- 🗺️ **Interactive Maps:** Visualize vehicle routes and delivery locations.
- 🔗 **Supply Chain Graph:** Explore supplier, depot, and customer relationships.
- 📈 **Sensitivity Analysis:** Evaluate changes in fleet and delivery assumptions.
- 🤖 **AI Studio:** Ask questions using retrieved project and optimization data.

## 🛠️ Technology Stack

| Area | Technology |
|---|---|
| Frontend | Next.js 16, React 19 |
| UI Framework | Material UI 9 |
| Data Fetching | TanStack Query |
| Map Visualization | MapLibre GL |
| Backend API | FastAPI |
| Programming Language | Python 3.10+ |
| ORM | SQLAlchemy 2 |
| Validation | Pydantic Settings |
| Routing Optimization | Google OR-Tools |
| Relational Database | PostgreSQL 17 |
| Graph Database | Neo4j 5 |
| Authentication | JWT, Argon2 |
| Containerization | Docker, Docker Compose |

## 🏗️ System Architecture

The application follows a frontend-backend architecture with separate relational and graph databases.

1. **Frontend:** Next.js provides the user interface, dashboards, maps, and configuration pages.
2. **Backend:** FastAPI manages authentication, datasets, optimization requests, and application logic.
3. **Optimization Engine:** Google OR-Tools calculates optimized vehicle routes.
4. **PostgreSQL:** Stores user accounts, datasets, and application information.
5. **Neo4j:** Supports supply-chain graph relationships and AI Studio graph retrieval.
6. **AI Studio:** Retrieves relevant information and generates answers using a configured LLM.

## 🚀 Quick Start (Windows PowerShell)

### Prerequisites

Make sure the following software is installed:

- Docker with Docker Compose
- Python 3.10 or later
- Node.js 20 or later
- npm

### 1. Clone the Repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd <PROJECT_FOLDER>
```

### 2. Start the Databases

From the project root:

```powershell
docker compose up -d
Copy-Item .env.example .env
```

Database ports:

- PostgreSQL: `5433`
- Neo4j Browser: `7474`
- Neo4j Bolt: `7687`

### 3. Start the Backend

Open a new terminal:

```powershell
Set-Location backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
```

The API creates its tables and initial administrator on startup. Its settings load from the `.env` file in the project root.

### 4. Start the Frontend

Open another terminal from the project root:

```powershell
Set-Location frontend

Copy-Item .env.local.example .env.local

npm install

npm run dev
```

The installation process copies the MapLibre worker into `public/` through a postinstall script.

### 5. Access the Application

| Service | URL |
|---|---|
| Frontend Application | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Documentation | http://localhost:8000/docs |
| Neo4j Browser | http://localhost:7474 |

### Default Development Login

```text
Email: admin@vrp.local
Password: ChangeMe123!
```

**Security Note:** Change the default credentials, JWT secret, and database credentials before using the application in a shared or deployed environment.

Account registration is enabled by default using `ALLOW_SIGNUP=true`.

## 🔄 Typical Application Workflow

1. Sign in and open **Data & Network**.
2. Load a sample dataset or upload your own CSV file.
3. Choose a dataset and configure fleet and routing parameters in **Optimise**.
4. Run the optimization solver.
5. Review baseline-versus-optimized results in **Dashboard**.
6. Explore routes using **Supply Chain Graph**.
7. Run **Sensitivity Analysis** against a completed optimization.
8. Ask project-specific questions using **AI Studio**.

## 📂 CSV Input Requirements

The application supports CSV-based location imports.

### Required Columns

| Column | Description |
|---|---|
| `lat` | Latitude |
| `lon` | Longitude |

### Optional Columns

| Column | Description |
|---|---|
| `id` | Unique location identifier |
| `name` | Location name |
| `type` | Supplier, depot, or customer |
| `demand` | Customer demand |
| `tw_start` | Delivery time-window start |
| `tw_end` | Delivery time-window end |
| `service_min` | Service time in minutes |
| `parent` | Related supplier or preferred depot |

Supported header aliases include `latitude`, `longitude`, `quantity`, and `role`.

Location types include:

- `supplier`
- `depot`
- `customer`

If `type` is omitted, the first data row is treated as a depot and the remaining rows as customers.

### Upload Limitations

- Maximum file size: **5 MB**
- Maximum locations: **500**

Invalid rows are reported during upload.

### Sample Datasets

Built-in sample datasets are available in the `sample-data/` directory:

- `bengaluru_fmcg_55_stores.csv`
- `chicago_distribution_40.csv`
- `chicago_distribution_90.csv`
- `delhi_ncr_fmcg_58_stores.csv`

## 🚛 Optimization Capabilities

The application uses Google OR-Tools to solve vehicle routing problems with multiple operational constraints.

### Supported Features

- Capacitated Vehicle Routing Problem (CVRP).
- Multiple depots.
- Mixed vehicle types.
- Vehicle capacity and distance constraints.
- Delivery time windows.
- Maximum route-duration constraints.
- Driver and service-time costs.
- Optional unserved customers with penalties.
- Cost-based and distance-based objectives.
- Route balancing.
- Configurable OR-Tools search strategies.

### Baseline vs Optimized Routing

**Baseline Routing**

- Preferred or nearest depot assignment.
- Sequential loading strategy.
- Nearest-neighbour stop ordering.

**Optimized Routing**

- Google OR-Tools-based route optimization.
- Vehicle capacity and delivery constraints.
- Optimized route costs and distances.

Both plans are evaluated using a shared route evaluator to ensure consistent comparisons.

## 📈 Sensitivity Analysis

Sensitivity analysis evaluates how changes in operational assumptions affect routing performance.

Supported scenario adjustments include:

- Vehicle capacity.
- Customer demand.
- Fleet size.
- Vehicle speed.
- Transportation costs.
- Service time.
- Time-window width.
- Maximum route duration.

The system re-solves scenarios to compare their impact on the routing plan.

## 🤖 AI Studio

AI Studio provides an intelligent question-answering interface using retrieved project and optimization data.

### Retrieval Sources

- PostgreSQL full-text search.
- Neo4j graph lookups.
- Project knowledge and optimization run information.

### Supported LLM Configurations

**1. Ollama (Local LLM)**

Install Ollama and pull a chat model:

```bash
ollama pull llama3.2
```

Default OpenAI-compatible endpoint:

```text
http://localhost:11434/v1
```

**2. OpenAI-Compatible Hosted Services**

Configure the following environment variables:

```env
LLM_BASE_URL=
LLM_API_KEY=
LLM_MODEL=
```

Compatible services include Groq, Gemini, and OpenRouter.

**3. Anthropic**

```env
ANTHROPIC_API_KEY=
```

**4. Retrieval-Only Mode**

If no model is configured or reachable, the application returns relevant facts and their sources without generating additional prose.

Supported provider settings:

```env
LLM_PROVIDER=auto
```

Available options:

- `auto`
- `anthropic`
- `openai`
- `none`

## 🧪 Development and Testing

### Backend Unit Tests

Run from the project root:

```powershell
backend\.venv\Scripts\python.exe -m pytest backend\tests
```

### End-to-End Smoke Test

The API, PostgreSQL, and Neo4j must be running:

```powershell
backend\.venv\Scripts\python.exe scripts\smoke_e2e.py
```

### Frontend Type Checking

Run inside the `frontend/` directory:

```bash
npm run typecheck
```

### Production Build

```bash
npm run build
```

### API Health Check

```text
http://localhost:8000/api/health
```

Neo4j-backed graph views fall back to stored PostgreSQL data if Neo4j is unavailable.

## 🔧 Extending the Application

### Adding Optimization Parameters

Modify `RunParams` in:

```text
backend/app/services/vrp.py
```

Update sensitivity support in:

```text
backend/app/services/sensitivity.py
```

Expose parameter metadata through:

```text
/api/params/schema
```

### Adding AI Knowledge

Add shared AI knowledge as Markdown files inside:

```text
backend/app/knowledge/
```

### Adding Frontend Pages

Add pages under:

```text
frontend/src/app/(app)/
```

Update navigation entries in:

```text
frontend/src/components/AppShell.tsx
```

## ⚠️ Known Limitations

- Route lines connect stops using straight segments rather than actual road-network directions.
- Distance calculations use haversine distances multiplied by a configurable road-circuity factor.
- The default basemap uses public OpenStreetMap tiles.
- AI-generated answers depend on the configured language model.
- Retrieval-only mode provides relevant facts and sources without generated responses.

---

<p align="center">
  <strong>🚚 Vehicle Routing Optimizer</strong><br>
  Making supply-chain transportation smarter through intelligent route optimization.
</p>
