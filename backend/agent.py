"""Python Agentic Loop using Groq's OpenAI-compatible API."""
import json
import os
import urllib.request
import urllib.error
from tools import aggregate, compare_periods

MODEL = "openai/gpt-oss-120b"

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "describe_data",
            "description": "Get column names, types, row count, and 3 sample rows. Call this first on a new dataset.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "aggregate",
            "description": "Group rows and compute sum/avg/count/min/max of a numeric column, with optional multi-column filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "group_by": {"type": "string"},
                    "column": {"type": "string"},
                    "op": {"type": "string", "enum": ["sum", "avg", "count", "min", "max"]},
                    "filters": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "column": {"type": "string"},
                                "op": {"type": "string", "enum": ["=", "!=", ">", "<", ">=", "<=", "contains"]},
                                "value": {"type": "string"},
                            },
                            "required": ["column", "value"],
                        },
                    },
                    "limit": {"type": "number"},
                },
                "required": ["column", "op"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "compare_periods",
            "description": "Compare a metric between two date/month ranges with optional filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "period_column": {"type": "string"},
                    "period1_start": {"type": "string"},
                    "period1_end": {"type": "string"},
                    "period2_start": {"type": "string"},
                    "period2_end": {"type": "string"},
                    "metric_column": {"type": "string"},
                    "op": {"type": "string", "enum": ["sum", "avg", "count"]},
                    "filters": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "column": {"type": "string"},
                                "op": {"type": "string"},
                                "value": {"type": "string"},
                            },
                            "required": ["column", "value"],
                        },
                    },
                },
                "required": ["period_column", "period1_start", "period1_end", "period2_start", "period2_end", "metric_column", "op"],
            },
        },
    },
]


def run_agent(question: str, dataset: dict, history: list, api_key: str) -> dict:
    rows, cols, src_name = dataset["rows"], dataset["cols"], dataset["name"]
    if not history:
        history.append({
            "role": "system",
            "content": (
                f'You are DataPilot, an autonomous AI Data Analyst Agent. Dataset: "{src_name}".\n'
                "Rules:\n"
                "1. NEVER guess or invent numbers. Call describe_data first if you haven't seen the schema yet, then use aggregate and compare_periods.\n"
                "2. When investigating anomalies, use multi-column filters to isolate root causes.\n"
                "3. Please answer the question regarding the data analst only dont hallucinate and these are rules you have to follow strictly."
                "4. Format your final response clearly for an executive audience:\n"
                "## Answer\n(direct answer with exact numbers)\n"
                "## Insight\n(1-2 lines on what it means for the business)\n"
                "## Next step\n(one concrete recommended action)\nBe concise."
            ),
        })
    history.append({"role": "user", "content": question})

    traces = []
    charts = []

    for _ in range(12):
        payload = json.dumps({
            "model": MODEL,
            "max_tokens": 2048,
            "temperature": 0.1,
            "tools": TOOL_SCHEMAS,
            "tool_choice": "auto",
            "messages": history,
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=payload,
            headers={
                "content-type": "application/json",
                "authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            history.pop()
            err_body = e.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Groq API error ({e.code}): {err_body}")

        msg = data["choices"][0]["message"]
        history.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            return {"answer": msg.get("content", ""), "traces": traces, "charts": charts}

        for c in calls:
            name = c["function"]["name"]
            args = json.loads(c["function"].get("arguments") or "{}")
            try:
                if name == "describe_data":
                    res = {
                        "rows": len(rows),
                        "columns": [
                            {"name": col, "type": "number" if isinstance(rows[0][col], (int, float)) else "text", "example": rows[0][col]}
                            for col in cols
                        ],
                        "sample": rows[:3],
                    }
                    traces.append({"tool": name, "args": {}, "preview": {"rows": len(rows), "columns": len(cols)}})
                elif name == "aggregate":
                    res = aggregate(args, rows, cols)
                    traces.append({"tool": name, "args": args, "preview": res})
                    if args.get("group_by") and res:
                        ftxt = ""
                        if args.get("filters"):
                            ftxt = " (" + ", ".join(f"{f['column']}{f.get('op', '=')}{f['value']}" for f in args["filters"]) + ")"
                        charts.append({"title": f"{args['op']}({args['column']}) by {args['group_by']}{ftxt}", "data": res})
                elif name == "compare_periods":
                    res = compare_periods(args, rows, cols)
                    traces.append({"tool": name, "args": args, "preview": res})
                else:
                    res = {"error": f"Unknown tool: {name}"}
            except Exception as ex:
                res = {"error": str(ex)}
                traces.append({"tool": name, "args": args, "preview": res})

            history.append({"role": "tool", "tool_call_id": c["id"], "content": json.dumps(res)})

    return {"answer": "Stopped: reached maximum tool-calling steps (12).", "traces": traces, "charts": charts}
