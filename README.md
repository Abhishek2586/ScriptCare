# 🩺 ScriptCare — AI-Powered Prescription Analyser

<div align="center">

![ScriptCare Banner](https://img.shields.io/badge/ScriptCare-AI%20Prescription%20Analysis-6c63ff?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0xOSAzSDVhMiAyIDAgMDAtMiAydjE0YTIgMiAwIDAwMiAyaDE0YTIgMiAwIDAwMi0yVjVhMiAyIDAgMDAtMi0yem0tNyAxNGgtMnYtNEg4di0yaDJ2LTJoMnYyaDJ2MmgtMnY0eiIvPjwvc3ZnPg==)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18%2B-61dafb?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5%2B-646cff?style=flat-square&logo=vite&logoColor=white)](https://vitejs.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)

**Upload a handwritten prescription → Get a structured, enriched medication report in seconds.**

[Features](#-features) · [Architecture](#-architecture) · [Quick Start](#-quick-start) · [API Docs](#-api-reference) · [Contributing](#-contributing)

</div>

---

## 📋 Overview

ScriptCare is an end-to-end AI system for analysing handwritten medical prescriptions. It combines computer vision, Handwritten Text Recognition (HTR), Named Entity Recognition (NER), and Large Language Models to extract, validate, and enrich medication data from prescription images — making them safe, readable, and actionable.

> ⚠️ **Medical Disclaimer**: ScriptCare is an assistive tool for educational and research purposes **only**. It is **not** a replacement for clinical judgment. Always verify medications and dosages with a licensed doctor or pharmacist.

---

## ✨ Features

| Feature | Details |
|---|---|
| 📸 **Image Upload** | Accepts JPEG, PNG, WebP, BMP prescription scans |
| 🔍 **YOLO Detection** | Detects and crops individual drug-line regions |
| 🔤 **TrOCR HTR** | Handwritten text recognition with prescription-tuned models |
| 🧠 **Gemini Vision** | Direct LLM-based prescription parsing (fast path) |
| 🏷️ **NER Pipeline** | Extracts drug name, dosage, frequency, duration |
| ✅ **Drug Validation** | Validates against RxNorm/DrugBank database |
| 🔄 **Alternatives** | Suggests alternatives for invalid/unavailable drugs |
| 📄 **PDF/JSON Reports** | Downloadable structured reports |
| 🔐 **Auth System** | JWT-based user registration & login |
| 📱 **WhatsApp Bot** | Optional Twilio WhatsApp integration |
| 🐳 **Docker** | Full containerised deployment |

---

## 🏗️ Architecture

```
                    ┌────────────────────────────────┐
                    │        React Frontend           │
                    │   (Vite + TailwindCSS)          │
                    └──────────────┬─────────────────┘
                                   │  REST API
                    ┌──────────────▼─────────────────┐
                    │        FastAPI Backend           │
                    └──┬──────────┬──────────┬───────┘
                       │          │          │
          ┌────────────▼──┐  ┌────▼────┐  ┌─▼──────────────┐
          │  YOLO Detector │  │  TrOCR  │  │  Gemini Vision  │
          │  (drug lines)  │  │  (HTR)  │  │  (fast path)    │
          └────────────┬──┘  └────┬────┘  └─┬──────────────┘
                       │          │          │
                    ┌──▼──────────▼──────────▼──────┐
                    │       NER Pipeline             │
                    │  (drug / dose / freq / dur)    │
                    └──────────────┬────────────────┘
                                   │
                    ┌──────────────▼────────────────┐
                    │   Drug Validator + Enricher    │
                    │   (RxNorm · DrugBank · LLM)   │
                    └──────────────┬────────────────┘
                                   │
                    ┌──────────────▼────────────────┐
                    │    SQLite DB  +  PDF Report    │
                    └───────────────────────────────┘
```

### Processing Pipeline (per upload)

1. **Preprocessing** — CLAHE contrast, skew correction, denoising
2. **Detection** — YOLO (drug-line detection) or OpenCV projection-profile fallback
3. **OCR** — TrOCR (prescription-tuned `fathurfrs/trocr-large-handwritten-prescription`)
4. **Gemini Vision** *(runs in parallel with steps 2–3)* — direct image-to-JSON extraction
5. **NER** — rule-based + fuzzy + ML entity extraction
6. **Enrichment** — validation, alternatives, intake instructions
7. **Persistence** — SQLite via SQLAlchemy, PDF report via ReportLab

---

## 📁 Project Structure

```
ScriptCare/
├── backend/                    # FastAPI application
│   ├── app.py                  # Main API + full pipeline logic
│   ├── analysis_report.py      # Report generation helpers
│   ├── auth.py                 # JWT authentication
│   ├── crud.py                 # Database operations
│   ├── database.py             # SQLAlchemy setup
│   ├── bot_responses.py        # WhatsApp bot response builder
│   └── whatsapp_bot.py         # Twilio WhatsApp webhook
│
├── frontend/                   # React + Vite frontend
│   ├── src/
│   │   ├── pages/              # Home, Dashboard, Login, Register, History, Profile, About
│   │   ├── components/         # AnalysisReport, TopNav, BoundingBoxImage, etc.
│   │   ├── api.js              # Axios API client
│   │   └── App.jsx             # Router entry point
│   ├── package.json
│   └── vite.config.js
│
├── src/                        # Core AI/ML modules
│   ├── htr/                    # Handwritten Text Recognition
│   │   ├── model.py            # TrOCR model wrapper
│   │   ├── trainer.py          # Fine-tuning trainer
│   │   ├── inference.py        # Inference utilities
│   │   └── dataset.py          # Dataset loaders
│   ├── ner/                    # Named Entity Recognition
│   │   ├── pipeline.py         # Main NER orchestrator
│   │   ├── model.py            # NER model (BiLSTM-CRF / HuggingFace)
│   │   ├── validation.py       # Drug name validation (RxNorm/DrugBank)
│   │   ├── rule_based.py       # Regex & rule-based extractor
│   │   ├── llm_extractor.py    # LLM-based extraction (Llama-3)
│   │   ├── vision_extractor.py # Gemini Vision extractor
│   │   ├── drug_info.py        # Drug info & alternatives
│   │   └── offline_fallback.py # Offline NER fallback
│   ├── preprocessing/          # Image preprocessing pipeline
│   └── utils/                  # Shared utilities
│
├── configs/                    # YAML configuration files
│   ├── data_config.yaml
│   └── preprocessing_config.yaml
│
├── Report/                     # Academic EDI-2 LaTeX report
│
├── .env.example                # ← Copy to .env and fill in API keys
├── requirements.txt            # Python dependencies
├── docker-compose.yml          # Docker orchestration
├── Dockerfile.backend          # Backend container
├── Dockerfile.frontend         # Frontend container
└── start_all.bat               # Windows one-click launcher
```

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version |
|---|---|
| Python | 3.10 or higher |
| Node.js | 18 or higher |
| pip | latest |

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/ScriptCare.git
cd ScriptCare
```

### 2. Set Up Environment Variables

```bash
cp .env.example .env
# Edit .env and fill in your API keys (see Environment Variables section below)
```

### 3. Install Python Dependencies

```bash
# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 4. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Run the Application

**Windows (one-click):**
```
Double-click  start_all.bat
```

**Manual (any OS):**
```bash
# Terminal 1 — Backend
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd frontend && npm run dev
```

### 6. Open the App

| Service | URL |
|---|---|
| Frontend UI | http://localhost:5173 |
| Backend API | http://127.0.0.1:8000 |
| API Docs (Swagger) | http://127.0.0.1:8000/docs |

---

## 🔑 Environment Variables

Create a `.env` file in the project root (copy from `.env.example`):

```env
# LLM Enrichment (NVIDIA / FastRouter — for Llama-3 via Claude)
NVIDIA_API_KEY="your_nvidia_api_key_here"
FASTROUTER_API_KEY="your_fastrouter_api_key_here"

# Google Gemini (Vision Analysis — primary fast path)
GEMINI_API_KEY=your_gemini_api_key_here

# WhatsApp Bot (Twilio) — optional
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

> The system degrades gracefully — it will still work without API keys, falling back to offline NER.

---

## 🐳 Docker Deployment

```bash
# Build and start both services
docker-compose up --build -d

# Frontend → http://localhost
# Backend  → http://localhost:8000
# API Docs → http://localhost:8000/docs

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for full instructions including GPU support.

---

## 📡 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/register` | Register a new user |
| `POST` | `/api/token` | Login & get JWT |
| `POST` | `/api/analyze` | Upload prescription image for analysis |
| `GET` | `/api/prescriptions` | List all user prescriptions |
| `GET` | `/api/prescriptions/{id}` | Get single prescription result |
| `DELETE` | `/api/prescriptions/{id}` | Delete a prescription |
| `GET` | `/api/report/{id}` | Download PDF report |
| `GET` | `/api/health` | Backend health check |

Full interactive docs available at `http://127.0.0.1:8000/docs` when the backend is running.

---

## 🤖 AI Models Used

| Model | Purpose | Source |
|---|---|---|
| `fathurfrs/trocr-large-handwritten-prescription` | Primary HTR (handwriting) | HuggingFace |
| `microsoft/trocr-base-handwritten` | HTR fallback | HuggingFace |
| `YOLOv8` (custom trained) | Drug-line detection | Ultralytics |
| `gemini-1.5-flash` / `gemini-2.0-flash` | Vision-based extraction | Google AI |
| `meta/llama-3-70b` | LLM enrichment fallback | NVIDIA API |

> **Note**: YOLO weights (`best.pt`) and fine-tuned TrOCR model files are not included in this repository (they exceed GitHub's file size limits). See the [model download instructions](#model-weights) below.

### Model Weights

Large model files are excluded from the repo via `.gitignore`. To use them:

1. **YOLO weights**: Place your trained `best.pt` at `models/best.pt` inside the project root.
2. **Fine-tuned TrOCR**: Either let the app auto-download from HuggingFace on first run, or place local weights at `results/htr/best_model/`.

---

## 🧪 Tech Stack

**Backend**
- [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/)
- [SQLAlchemy](https://www.sqlalchemy.org/) + SQLite
- [Transformers](https://huggingface.co/docs/transformers) (TrOCR, NER)
- [Ultralytics YOLOv8](https://docs.ultralytics.com/)
- [OpenCV](https://opencv.org/), [ReportLab](https://www.reportlab.com/), [PyJWT](https://pyjwt.readthedocs.io/)

**Frontend**
- [React 18](https://react.dev/) + [Vite](https://vitejs.dev/)
- [TailwindCSS](https://tailwindcss.com/)
- [Axios](https://axios-http.com/)

**AI/ML**
- HuggingFace Transformers, PyTorch
- Google Generative AI (Gemini)
- NVIDIA NIM / FastRouter (Llama-3)

---

## 📖 Academic Report

A full academic report for this project (EDI-2 submission) is available in the [`Report/`](Report/) directory as LaTeX source files. Compile with:

```bash
cd Report
pdflatex ScriptCare_EDI2_Report.tex
```

---

## 🤝 Contributing

Contributions, issues and feature requests are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the MIT License. See [LICENSE](LICENSE) for more information.

---

## 👨‍💻 Authors

Built as part of **Engineering Design & Innovation — Semester 4 (EDI-2)**

---

<div align="center">
Made with ❤️ and a lot of ☕
</div>
