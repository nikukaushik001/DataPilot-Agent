"""Deterministic data tools & CSV parser for DataPilot (Python backend)."""
import csv
import io


def make_sample() -> str:
    s = 7
    def r():
        nonlocal s
        s = (s * 9301 + 49297) % 233280
        return s / 233280

    regions = ["North", "South", "East", "West"]
    products = ["Laptop", "Phone", "Tablet", "Headset"]
    channels = ["Online", "Retail", "Partner"]
    price = {"Laptop": 900, "Phone": 600, "Tablet": 400, "Headset": 80}
    mult = {"North": 1.0, "South": 0.8, "East": 1.3, "West": 0.9}
    out = ["date,region,product,channel,units,revenue"]

    for _ in range(240):
        m = 1 + int(r() * 12)
        d = 1 + int(r() * 27)
        reg = regions[int(r() * 4)]
        p = products[int(r() * 4)]
        ch = channels[int(r() * 3)]
        u = 1 + int(r() * 20 * mult[reg] * (1.4 if m >= 10 else 1.0))
        if reg == "West" and p == "Phone" and m >= 9:
            u = max(1, u // 4)
        out.append(f"2026-{m:02d}-{d:02d},{reg},{p},{ch},{u},{u * price[p]}")
    return "\n".join(out)


def parse_csv(text: str) -> dict:
    reader = csv.reader(io.StringIO(text.strip()))
    lines = [row for row in reader if any(cell.strip() for cell in row)]
    if len(lines) < 2:
        raise ValueError("CSV must have a header row and at least one data row.")
    cols = [c.strip() for c in lines[0]]
    rows = []
    for line in lines[1:]:
        row = {}
        for i, k in enumerate(cols):
            val = line[i].strip() if i < len(line) else ""
            try:
                row[k] = int(val) if val.isdigit() else float(val) if val != "" else ""
            except ValueError:
                row[k] = val
        rows.append(row)
    if "date" in cols:
        for r in rows:
            r["month"] = str(r["date"])[:7]
        if "month" not in cols:
            cols.append("month")
    return {"cols": cols, "rows": rows}


def apply_filters(data: list, filters: list) -> list:
    if not filters:
        return data
    out = []
    for r in data:
        ok = True
        for f in filters:
            rv = r.get(f["column"], "")
            fv = f["value"]
            op = f.get("op", "=")
            if op == "=":
                ok = str(rv).lower() == str(fv).lower()
            elif op == "!=":
                ok = str(rv).lower() != str(fv).lower()
            elif op == "contains":
                ok = str(fv).lower() in str(rv).lower()
            else:
                try:
                    nr, nf = float(rv), float(fv)
                    if op == ">": ok = nr > nf
                    elif op == "<": ok = nr < nf
                    elif op == ">=": ok = nr >= nf
                    elif op == "<=": ok = nr <= nf
                except (ValueError, TypeError):
                    sr, sf = str(rv), str(fv)
                    if op == ">": ok = sr > sf
                    elif op == "<": ok = sr < sf
                    elif op == ">=": ok = sr >= sf
                    elif op == "<=": ok = sr <= sf
            if not ok:
                break
        if ok:
            out.append(r)
    return out


def aggregate(args: dict, rows: list, cols: list) -> list:
    gb = args.get("group_by")
    col = args["column"]
    op = args["op"]
    if gb and gb not in cols:
        raise ValueError(f"Unknown column: {gb}")
    if col not in cols:
        raise ValueError(f"Unknown column: {col}")

    filtered = apply_filters(rows, args.get("filters") or [])
    if not filtered:
        return []

    groups = {}
    for r in filtered:
        k = r[gb] if gb else "ALL"
        groups.setdefault(k, []).append(r)

    out = []
    for k, v in groups.items():
        nums = []
        for x in v:
            try:
                nums.append(float(x[col]))
            except (ValueError, TypeError):
                pass
        if op == "count":
            val = len(v)
        elif not nums:
            val = 0
        elif op == "avg":
            val = sum(nums) / len(nums)
        elif op == "min":
            val = min(nums)
        elif op == "max":
            val = max(nums)
        else:
            val = sum(nums)
        out.append({"group": k, "value": round(val, 2)})

    if gb == "month" or args.get("sort") == "key":
        out.sort(key=lambda x: str(x["group"]))
    else:
        out.sort(key=lambda x: x["value"], reverse=True)
    return out[: args.get("limit", 15)]


def compare_periods(args: dict, rows: list, cols: list) -> dict:
    pc = args["period_column"]
    mc = args["metric_column"]
    if pc not in cols:
        raise ValueError(f"Unknown column: {pc}")
    if mc not in cols:
        raise ValueError(f"Unknown column: {mc}")

    base = apply_filters(rows, args.get("filters") or [])
    p1 = [r for r in base if args["period1_start"] <= str(r[pc]) <= args["period1_end"]]
    p2 = [r for r in base if args["period2_start"] <= str(r[pc]) <= args["period2_end"]]

    def calc(arr):
        if not arr:
            return 0.0
        if args["op"] == "count":
            return float(len(arr))
        nums = []
        for x in arr:
            try:
                nums.append(float(x[mc]))
            except (ValueError, TypeError):
                pass
        if not nums:
            return 0.0
        return sum(nums) / len(nums) if args["op"] == "avg" else sum(nums)

    v1 = round(calc(p1), 2)
    v2 = round(calc(p2), 2)
    pct = None if v1 == 0 else round(((v2 - v1) / v1) * 100, 1)
    return {
        "period1_rows": len(p1),
        "period1_value": v1,
        "period2_rows": len(p2),
        "period2_value": v2,
        "pct_change": pct,
    }
