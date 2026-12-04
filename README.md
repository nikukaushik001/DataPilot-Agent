<div align="center">
  <img src="assets/logo.svg" alt="DataPilot Logo" width="84" height="84" />
  <h1>DataPilot — Autonomous AI Data Analyst Agent</h1>
  <p>
    <strong>Ask business questions in plain English. Get verified, tool-grounded executive insights in seconds.</strong>
  </p>
  <p>
    <img src="https://img.shields.io/badge/Agentic%20AI-Tool%20Calling-4f46e5?style=flat-square" alt="Agentic AI" />
    <img src="https://img.shields.io/badge/Backend-Python%203-0d9488?style=flat-square" alt="Python" />
    <img src="https://img.shields.io/badge/LLM-Groq%20API-f59e0b?style=flat-square" alt="Groq" />
    <img src="https://img.shields.io/badge/Zero%20Hallucination-Deterministic%20Tools-10b981?style=flat-square" alt="Deterministic" />
  </p>
</div>

---

## The Problem
Non-technical teams (sales, operations, leadership) spend 15–30 minutes per question writing Excel formulas or waiting on SQL/BI teams—while standard chatbots hallucinate numbers.

## The Solution
**DataPilot** is an autonomous **Plan → Act → Observe → Answer** AI agent. Instead of guessing numbers, it inspects your dataset schema, selects deterministic analytical tools, investigates multi-dimensional anomalies, and renders visual charts alongside an executive summary (**Answer / Insight / Next step**).

---

## Architecture

```text
DataPilot/
├── backend/
│   ├── server.py        # HTTP server & REST API (/api/dataset, /api/load, /api/ask, /api/reset)
│   ├── agent.py         # Autonomous Groq tool-calling loop with conversation memory
│   ├── tools.py         # Deterministic CSV parser, multi-column filters, aggregate, compare_periods
│   └── .env.example     # Environment variable template (GROQ_API_KEY, PORT)
├── frontend/
│   ├── index.html       # 2-column executive dashboard UI
│   ├── styles.css       # Light/dark theme, live pipeline, charts, print-to-PDF styles
│   └── app.js           # Client-side state, charts, audit badge, export toggler
├── DataPilot-standalone.html  # Self-contained single-file demo
└── assets/
    └── logo.svg         # Project logo
```

### Agent Tools
| Tool | Purpose |
| :--- | :--- |
| `describe_data` | Inspects column names, data types, row count, and sample rows. |
| `aggregate` | Computes `sum`, `avg`, `count`, `min`, `max` with multi-column `AND` filters (`=`, `!=`, `>`, `<`, `>=`, `<=`, `contains`). |
| `compare_periods` | Compares metrics across two date/month ranges and calculates `%` change. |

---

## Quick Start

### Option 1: Python Backend + Frontend (Recommended)
1. Copy `backend/.env.example` to `backend/.env` and add your `GROQ_API_KEY`.
2. Start the server:
   ```bash
   python backend/server.py
   ```
3. Open `http://localhost:8000` in your browser.

### Option 2: Standalone HTML Demo
Double-click `DataPilot-standalone.html` in Chrome or Edge—no server or installation required.

---

## Demo Walkthrough
1. **Auto-Analysis**: Click **⚡ Full auto-analysis (executive summary)** to watch the live 5-step pipeline (`Query → LLM Planner → Tool Executor → Verified Data → Executive Report`).
2. **Root-Cause Investigation**: Ask *"Anything unusual in the data? Investigate."* — the agent isolates the planted Q4 anomaly using multi-column filters and period comparison.
3. **Custom CSV & Export**: Upload any `.csv` file and export the final report as **PDF**, **Markdown (`.md`)**, or **Copy to Clipboard**.
