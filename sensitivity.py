"""Post-selection subgroup checks. Does broad plan mix inflate concordance?"""

import argparse

from lifelines.utils import concordance_index
from sklearn.model_selection import train_test_split

from clock.features import (
    FEATURES,
    A,
    D,
    E,
    P,
    R,
    assign,
    fit_map,
    profile,
    read_research,
)
from clock.predict import ROOT, load


def audit(path):
    x = read_research(path)
    m = load(ROOT / "private/model.json")
    tr, v = train_test_split(x, test_size=0.30, random_state=42, stratify=x[E])
    _, te = train_test_split(v, test_size=0.5, random_state=43, stratify=v[E])
    print("Training correlation with list price", tr[P].corr(tr.plan_list_price))
    print(
        "Test profiles in UI",
        sum(profile(*vals) in m["catalog"] for vals in te[FEATURES].values),
    )
    for name, z in [
        ("All starts", te),
        ("30 days", te[te[P] == 30]),
        ("30 paid", te[(te[P] == 30) & (te[A] > 0)]),
        ("30/149/1", te[(te[P] == 30) & (te[A] == 149) & (te[R] == 1)]),
    ]:
        survival = [m["segments"][k]["s"][90] for k in assign(z, fit_map(tr))]
        print(
            name,
            len(z),
            concordance_index(z[D].clip(upper=91), survival, z[E].eq(1) & z[D].le(90)),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    audit(parser.parse_args().csv)
