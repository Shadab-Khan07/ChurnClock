"""Baseline-only contract. No transformations are learned from held-out rows."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

D, E = "duration_days", "event"
P, A, R = "payment_plan_days", "actual_amount_paid", "is_auto_renew"
FEATURES = [P, A, R]
SHA = "9a4d09b554deb42dada445a0e7496af2a641952cd5d78e8cc0a305a71626cc22"
COLUMNS = ["customer_id", "duration_days", "event", "censored", "payment_plan_days", "plan_list_price", "actual_amount_paid", "is_auto_renew", "is_cancel", "days_since_reg_init", "registration_missing", "city", "registered_via", "gender", "age_at_start", "age_flag"]


def read_research(path):
    if sha256(Path(path).read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected the original audited 100k CSV, byte for byte.")
    x = pd.read_csv(path, dtype={"customer_id": str})
    checks = [
        list(x) == COLUMNS,
        len(x) == 100000,
        x.customer_id.nunique() == len(x),
        x[E].sum() == 67870,
        x[D].between(1, 820).all(),
        x[D].max() == 820,
        x.censored.eq(1 - x[E]).all(),
        x.days_since_reg_init.isna().eq(x.registration_missing).all(),
        x.loc[x.age_flag == 1, "age_at_start"].isna().all(),
        x[[P, A, "plan_list_price"]].ge(0).all().all(),
        x[[E, R, "is_cancel", "registration_missing", "age_flag"]]
        .isin([0, 1])
        .all()
        .all(),
        x.isna().sum().tolist() == [0] * 9 + [18216, 0, 18216, 18216, 59098, 59792, 0],
    ]
    if not all(checks):
        raise ValueError("Schema or audit check failed")
    return x


def band(p):
    if not p:
        return "Zero code"
    if p < 22:
        return "1–21 days"
    if p <= 31:
        return "22–31 days"
    if p <= 120:
        return "32–120 days"
    if p <= 365:
        return "121–365 days"
    return "366+ days"


def profile(p, a, r):
    return f"{int(p)}/{int(a)}/{int(r)}"


def fit_map(train):
    # Keep frequent combinations separate and pool the remainder within plan bands.
    counts = train.value_counts(FEATURES)
    return {
        profile(p, a, r): profile(p, a, r) if n >= 500 else "Other · " + band(p)
        for (p, a, r), n in counts.items()
    }


def group_key(mapping, p, a, r):
    return mapping.get(profile(p, a, r), "Other · " + band(p))


def assign(x, mapping):
    return np.array(
        [group_key(mapping, *v) for v in x[FEATURES].itertuples(index=False, name=None)]
    )


def cox_features(x):
    return pd.DataFrame(
        {
            "Auto-renew on": x[R],
            "Zero plan code": x[P].eq(0).astype(int),
            "1–21 days": x[P].between(1, 21).astype(int),
            "32–120 days": x[P].between(32, 120).astype(int),
            "121+ days": x[P].gt(120).astype(int),
            "Zero payment": x[A].eq(0).astype(int),
        },
        index=x.index,
    )
