"""Shared inference contract. No training or deserialization of executable objects."""

import csv
import io
import json
import math
import re
from bisect import bisect_left
from pathlib import Path

import pandas as pd

from .features import A, P, R, profile

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["customer_id", P, A, R, "tenure_days", "monthly_usd"]
HORIZONS = (30, 60, 90)


def load(path):
    m = json.loads(Path(path).read_text(encoding="utf8"))
    if m["version"] != 1 or m["selected"] != "Segment KM" or not m["catalog"]:
        raise ValueError("Unsupported model version")
    for v in m["segments"].values():
        s = v["s"]
        if (
            len(s) != v["end"] + 1
            or s[0] != 1
            or not all(0 < b <= a for a, b in zip(s, s[1:]))
        ):
            raise ValueError("Invalid survival curve")
    return m


def tier(prob):
    if prob is None:
        return "Unscored"
    return "High" if prob >= 0.30 else "Medium" if prob >= 0.10 else "Low"


def predict(m, p, a, r, t):
    if any(type(i) is not int or i < 0 for i in [p, a, r, t]) or r > 1 or t > 820:
        raise ValueError(
            "Use whole nonnegative inputs, renewal 0 or 1 and tenure 0–820."
        )
    code = profile(p, a, r)
    if code not in m["catalog"]:
        raise ValueError("Unsupported plan, payment and renewal combination")
    key = m["mapping"][code]
    z = m["segments"][key]
    s = z["s"]
    probs = {h: (1 - s[t + h] / s[t] if t + h < len(s) else None) for h in HORIZONS}
    # Binary search on a decreasing KM step function.
    med = None
    if t < len(s):
        i = bisect_left(s, -s[t] / 2, lo=t, key=lambda v: -v)
        med = i - t if i < len(s) else None
    return dict(
        risk=probs,
        median=med,
        tier=tier(probs[30]),
        end=z["end"],
        segment=key,
        n=z["n"],
        pooled=code != key,
    )


def trajectory(m, p, a, r, t, method="Segment KM"):
    result = predict(m, p, a, r, t)
    end = result["end"]
    if t > end:
        return []
    if method == "Cox PH":
        c = m["cox"]["cumulative"]
        rate = m["cox"]["multipliers"][profile(p, a, r)]
        return (
            [math.exp(-(v - c[t]) * rate) for v in c[t : end + 1]] if t < len(c) else []
        )
    s = (
        m["baseline"]
        if method == "Pooled KM"
        else m["segments"][result["segment"]]["s"]
    )
    return [v / s[t] for v in s[t : end + 1]] if t < len(s) else []


def action(tier_name, p, r):
    if tier_name == "Unscored":
        return "Review manually. Follow-up is too short for this horizon."
    if not p:
        return "Verify the zero plan code and billing history before any contact."
    if tier_name == "Low":
        return "Keep routine service messages. Monitor the next renewal."
    if p <= 21:
        return "Test an onboarding reminder before the short plan expires."
    if r:
        return "Check payment friction and test a billing reminder with a holdout."
    return "Test a renewal reminder with an opt-in option and a control group."


def integer(value):
    if not re.fullmatch("[0-9]{1,8}", value):
        raise ValueError("Expected nonnegative whole numbers")
    return int(value)


def batch(m, raw):
    if len(raw) > 2_000_000:
        raise ValueError("File exceeds 2 MB")
    if b"\x00" in raw:
        raise ValueError("Use UTF-8 CSV without null bytes")
    try:
        rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        header = next(rows, [])
        if len(header) != len(FIELDS) or set(header) != set(FIELDS):
            raise ValueError(
                "Use exactly these six columns in any order — " + ", ".join(FIELDS)
            )
        results = []
        seen = set()
        for i, row in enumerate(rows, 2):
            if i > 10001:
                raise ValueError("Limit each file to 10,000 records")
            rec = {"row": i, "customer_id": "", "status": "Invalid"}
            try:
                if len(row) != len(header):
                    raise ValueError("Wrong field count")
                v = dict(zip(header, (s.strip() for s in row)))
                uid = v["customer_id"]
                if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}", uid):
                    raise ValueError("Use a safe alias, e.g. SUB-01")
                rec["customer_id"] = uid
                if uid in seen:
                    raise ValueError("Duplicate alias")
                p, a, r, t = [integer(v[k]) for k in FIELDS[1:5]]
                if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,2})?", v["monthly_usd"]):
                    raise ValueError(
                        "Provide nonnegative monthly USD with up to two decimals"
                    )
                usd = float(v["monthly_usd"])
                z = predict(m, p, a, r, t)
                seen.add(uid)
                risk = z["risk"]
                rec.update({f"risk_{h}d": risk[h] for h in HORIZONS})
                rec.update(
                    status="OK"
                    if risk[90] is not None
                    else "Partial"
                    if risk[30] is not None
                    else "Unsupported",
                    tier=z["tier"],
                    tenure_days=t,
                    monthly_usd=usd,
                    median_days=z["median"],
                    exposure_usd=round(risk[30] * usd, 2)
                    if risk[30] is not None
                    else None,
                    support_day=z["end"],
                    pooled=z["pooled"],
                    action=action(z["tier"], p, r),
                    note=""
                    if risk[90] is not None
                    else "Beyond support for one or more horizons",
                )
            except ValueError as exc:
                rec["note"] = str(exc)
            results.append(rec)
    except (csv.Error, UnicodeError) as exc:
        raise ValueError("Malformed CSV. Save as UTF-8 with comma separators.") from exc
    if not results:
        raise ValueError("No data rows")
    df = pd.DataFrame(results).reindex(
        columns=[
            "row",
            "customer_id",
            "status",
            "tier",
            "risk_30d",
            "risk_60d",
            "risk_90d",
            "median_days",
            "monthly_usd",
            "exposure_usd",
            "tenure_days",
            "support_day",
            "pooled",
            "action",
            "note",
        ]
    )
    df = df.sort_values(
        ["risk_30d", "exposure_usd", "row"],
        ascending=[False, False, True],
        ignore_index=True,
    )
    df.insert(
        0,
        "priority",
        pd.Series(df.index + 1).where(df.risk_30d.notna()).astype("Int64"),
    )
    return df


def csv_bytes(table):
    return table.to_csv(index=False, float_format="%.8g").encode("utf-8-sig")
