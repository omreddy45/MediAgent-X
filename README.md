# 🏥 MediAgent-X

**Multi-Agent, Context-Aware Healthcare AI System**

> ⚠️ **Disclaimer:** This system is for informational purposes only. It does **not** provide medical diagnoses or exact medication dosages. Always consult a qualified healthcare professional.

---

## 🏗️ Architecture

```mermaid
graph TB
    subgraph Frontend
        ST[Streamlit UI]
    end

    subgraph Backend
        API[FastAPI Server]
        ORCH[Agent Orchestrator]
    end

    subgraph Agents
        SA[Symptom Analyzer]
        DIC[Drug Interaction Checker]
        RA[Risk Assessor]
        TA[Treatment Advisor]
    end

    subgraph External
        LLM[OpenAI / Claude]
        FDA[OpenFDA API]
        MED[MedlinePlus]
        FB[Firebase Firestore]
    end

    ST --> API
    API --> ORCH
    ORCH --> SA & DIC & RA & TA
    SA & TA --> LLM
    DIC --> FDA
    RA --> MED
    API --> FB
```

## 🚀 Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/omreddy45/MediAgent-X.git
cd MediAgent
pip install -r requirements.txt
```

### 2. Configure
```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Run Backend
```bash
uvicorn backend.main:app --reload --port 8000
```

### 4. Run Frontend
```bash
streamlit run frontend/app.py
```

## 📁 Project Structure

```
MediAgent/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings & configuration
│   ├── routers/             # API endpoints
│   ├── models/              # Data models
│   ├── schemas/             # Request/Response schemas
│   ├── services/            # LLM, Firebase, etc.
│   ├── agents/              # Multi-agent framework
│   └── utils/               # Logger, safety utils
├── frontend/
│   ├── app.py               # Streamlit application
│   └── config.py            # Frontend config
├── requirements.txt
└── .env.example
```

## 🛡️ Safety Features
- **No exact dosages** — always uses "age-appropriate dosage"
- **Disclaimers** on every output
- **Drug interaction detection** via OpenFDA
- **Age-aware** risk assessment (child, adult, elderly)

## 📋 Build Phases
| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Foundation & Core Structure | ✅ Done |
| 2 | Patient Context & Report Upload | ✅ Done |
| 3 | 11-Agent Reasoning Engine & Database Persistence | ✅ Done |
| 4 | Safety, OpenFDA, PDF Report & Email Delivery | ✅ Done |
| 5 | UI/UX Polish & Production Readiness | ✅ Done |
