DataPilot - Autonomous AI Data Analyst Agent
=============================================

HOW TO RUN
----------
1. Double-click DataPilot-standalone.html (opens in Chrome/Edge).
2. Click any prompt chip (or type a question) and click "Ask Agent".
3. Paste your Groq API key when prompted (stored in that browser tab only; get a free key at console.groq.com).

TOOLS AVAILABLE TO THE AGENT
----------------------------
- describe_data    : Inspects schema, column types, row count, and sample rows.
- aggregate        : Computes sum/avg/count/min/max with multi-column AND filters.
- compare_periods  : Compares metrics across two date/month ranges (% change).

DEMO FLOW FOR CEO / ASSESSMENT
------------------------------
1. Click "⚡ Full auto-analysis (executive summary)" to show the live Plan -> Act -> Observe -> Answer loop.
2. Ask a follow-up question: "Anything unusual in the data? Investigate."
   (The sample dataset has a planted Q4 anomaly: West region Phone units drop 75% starting September.
   The agent uses multi-column filters and period comparison to isolate it.)
3. Upload any custom CSV to prove it works on real business data with zero setup.

NOTE: Do not share the page after typing your key. Do not upload confidential data.
