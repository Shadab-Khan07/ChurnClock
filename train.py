"""Offline training. Run from the repository root."""

import argparse
import json
import os
import warnings


from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import numpy as np
import pandas as pd
from lifelines import CoxPHFitter
from lifelines.exceptions import ConvergenceWarning
from lifelines.statistics import proportional_hazard_test
from sklearn.model_selection import train_test_split

from clock.evaluation import describe, evaluate, products
from clock.features import (
    FEATURES,
    A,
    D,
    E,
    P,
    R,
    assign,
    band,
    cox_features,
    fit_map,
    profile,
    read_research,
)


warnings.filterwarnings("error", category=ConvergenceWarning)


def simulated():
    """Fictional catalogue and synthetic outcomes, no fitted research parameters."""
    rng = np.random.default_rng(193)
    catalog = [
        [30, 149, 1],
        [30, 149, 0],
        [30, 99, 1],
        [30, 0, 1],
        [7, 0, 0],
        [31, 149, 1],
        [90, 400, 0],
        [180, 800, 0],
        [0, 149, 1],
        [410, 1788, 0],
        [30, 180, 0],
    ]
    n = 33000
    x = pd.DataFrame(
        np.array(catalog)[rng.integers(0, len(catalog), n)], columns=FEATURES
    )
    first = np.maximum(x[P], 14).to_numpy()
    spike = np.where(x[A] == 0, 0.62, np.where(x[R] == 1, 0.06, 0.34))
    failure = first + np.where(
        rng.random(n) < spike, 0, np.ceil(rng.exponential(160 + 230 * x[R], n))
    ).astype(int)
    censor = rng.integers(100, 821, n)
    x[D] = np.minimum(failure, censor)
    x[E] = (failure <= censor).astype(int)
    return x


def fit_cox(x):
    z = cox_features(x).join(x[[D, E]])
    model = CoxPHFitter(penalizer=0.01).fit(
        z, D, E, batch_mode=True, fit_options={"step_size": 0.1}
    )
    # Independent diagnostic refit on a fixed training subset for bounded CPU use.
    sub = z.sample(5000, random_state=43)
    diag = CoxPHFitter(penalizer=0.01).fit(
        sub, D, E, batch_mode=True, fit_options={"step_size": 0.1}
    )
    p = proportional_hazard_test(diag, sub, time_transform="km").summary.p
    ratios = {}
    for key, row in model.summary.iterrows():
        ratios[key] = [
            float(row[k])
            for k in ["exp(coef)", "exp(coef) lower 95%", "exp(coef) upper 95%"]
        ] + [float(p[key])]
    cumulative = (
        model.baseline_cumulative_hazard_.iloc[:, 0]
        .reindex(range(821), method="ffill")
        .fillna(0)
        .to_numpy()
    )
    return model, ratios, cumulative


def run(x, demo):
    tr, v = train_test_split(x, test_size=0.30, random_state=42, stratify=x[E])
    va, te = train_test_split(v, test_size=0.5, random_state=43, stratify=v[E])
    mapping = fit_map(tr)
    curves = {k: products(z) for k, z in tr.groupby(assign(tr, mapping))}
    base = products(tr)
    model, ratios, cumulative = fit_cox(tr)
    membership = pd.get_dummies(
        pd.Series(assign(tr, mapping), index=tr.index), dtype=float
    )
    ref = membership.sum().idxmax()
    design = membership.drop(columns=ref).join(tr[[D, E]])
    matched = CoxPHFitter(penalizer=0.01).fit(
        design, D, E, batch_mode=True, fit_options={"step_size": 0.1}
    )
    mb = (
        matched.baseline_cumulative_hazard_.iloc[:, 0]
        .reindex(range(821), method="ffill")
        .fillna(0)
        .to_numpy()
    )
    mult = matched.predict_partial_hazard(
        pd.DataFrame(
            np.eye(len(membership.columns)),
            index=membership.columns,
            columns=membership.columns,
        ).drop(columns=ref)
    ).to_dict()

    def assess(df, day):
        return evaluate(
            df,
            assign(df, mapping),
            curves,
            base["s"],
            cumulative,
            model.predict_partial_hazard(cox_features(df)).to_numpy(),
            mb,
            mult,
            day,
        )

    validation = assess(va, 0)
    choice = min(validation["models"], key=lambda k: validation["models"][k]["IBS"])
    print("Validation selection:", choice, flush=True)
    if choice != "Segment KM":
        raise RuntimeError("Review model choice before publishing a segment scorer")
    tests = {str(day): assess(te, day) for day in (0, 30, 90, 180)}
    groups = {"Overall": describe(x)}
    for r, z in x.groupby(R):
        groups["Renewal on" if r else "Renewal off"] = describe(z)
    for k, z in x.groupby(x[P].map(band)):
        groups[k] = describe(z)
    # Export aggregates only. Store the available input catalogue, never IDs.
    catalog = {
        profile(*key): int(n) for key, n in tr.value_counts(FEATURES).items() if n >= 30
    }
    output = dict(
        version=1,
        demo=demo,
        selected=choice,
        groups=groups,
        hr=ratios,
        splits=[[len(t), int(t[E].sum())] for t in [tr, va, te]],
        validation=validation,
        tests=tests,
        catalog=catalog,
        mapping={k: mapping[k] for k in catalog},
        baseline=base["s"][: base["end"] + 1].tolist(),
        segments={
            k: dict(n=v["n"], end=v["end"], s=v["s"][: v["end"] + 1].tolist())
            for k, v in curves.items()
        },
    )
    # Export aggregate Cox predictions for secondary inspection.
    cat = pd.DataFrame(
        [list(map(int, k.split("/"))) for k in catalog], columns=FEATURES
    )
    output["cox"] = {
        "cumulative": cumulative[: base["end"] + 1].tolist(),
        "multipliers": dict(
            zip(catalog, model.predict_partial_hazard(cox_features(cat)).tolist())
        ),
    }
    root = Path(__file__).resolve().parent / ("demo" if demo else "private")
    root.mkdir(exist_ok=True)
    tmp = root / "model.tmp"
    tmp.write_text(
        json.dumps(output, allow_nan=False, ensure_ascii=False), encoding="utf8"
    )
    tmp.replace(root / "model.json")
    for name, r in [("validation", validation), *tests.items()]:
        print(name, r["n"], r["eligible"], r["tiers"])
        for key, vals in r["models"].items():
            print(key, {k: round(t, 5) for k, t in vals.items() if k != "losses"})
        print([r["bins"][str(h) + "mean"] for h in (30, 60, 90)])
    print(ratios, {k: [v["median"], v["bounds"], v["end"]] for k, v in groups.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv")
    source.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    run(simulated() if args.demo else read_research(args.csv), args.demo)
