"""Daily survival estimates and conditional IPCW evaluation, on integer time."""

import numpy as np
from lifelines.utils import concordance_index

from .features import D, E


def products(x):
    # Event before censoring when both occur on an integer day.
    n = np.bincount(x[D], minlength=821)
    risk = n[::-1].cumsum()[::-1]
    deaths = np.bincount(x.loc[x[E] == 1, D], minlength=821)
    s = np.cumprod(1 - deaths / np.maximum(1, risk))
    g = np.cumprod(1 - (n - deaths) / np.maximum(1, risk - deaths))
    limit = np.flatnonzero((risk >= 30) & (g >= 0.10) & (s > 0))
    return dict(s=s, g=g, end=int(limit[-1]) if limit.size else -1, n=len(x))


def evaluate(x, keys, curves, base, cox, risk, mb, mult, landmark=0):
    """Compare models on an identical supported risk set at the landmark."""
    t = x[D].to_numpy()
    event = x[E].to_numpy().astype(bool)
    eligible = t > landmark
    ix = np.flatnonzero(
        eligible & np.array([curves[k]["end"] >= landmark + 90 for k in keys])
    )
    t, event, keys, risk = t[ix], event[ix], keys[ix], risk[ix]
    unique, idx = np.unique(keys, return_inverse=True)
    g = np.array([curves[k]["g"] for k in unique])
    s = np.array([curves[k]["s"] for k in unique])
    gevent = g[idx, t - 1] / g[idx, landmark]
    out = {
        "eligible": int(eligible.sum()),
        "n": len(ix),
        "models": {},
        "bins": {},
        "tiers": {},
    }
    matched_risk = np.array([mult[k] for k in keys])
    days = np.arange(1, 91)
    for name in ["Pooled KM", "Cox PH", "Segment Cox", "Segment KM"]:
        losses = []
        stats = {}
        for h in days:
            day = h + landmark
            if name == "Pooled KM":
                pred = np.full(len(ix), 1 - base[day] / base[landmark])
            elif name == "Cox PH":
                pred = 1 - np.exp(-(cox[day] - cox[landmark]) * risk)
            elif name == "Segment Cox":
                pred = 1 - np.exp(-(mb[day] - mb[landmark]) * matched_risk)
            else:
                pred = 1 - s[idx, day] / s[idx, landmark]
            case = event & (t <= day)
            control = t > day
            weight = np.where(
                case,
                1 / np.maximum(gevent, 1e-12),
                control * g[idx, landmark] / g[idx, day],
            )
            losses.append(float(np.mean(weight * (case - pred) ** 2)))
            if h in (30, 60, 90):
                stats[str(h)] = losses[-1]
                if name == "Segment KM":
                    bins = []
                    for b in range(10):
                        keep = np.minimum((pred * 10).astype(int), 9) == b
                        if keep.sum() >= 30 and weight[keep].sum() > 0:
                            bins.append(
                                [
                                    int(keep.sum()),
                                    float(pred[keep].mean()),
                                    float(np.average(case[keep], weights=weight[keep])),
                                ]
                            )
                    out["bins"][str(h)] = bins
                    out["bins"][str(h) + "mean"] = [
                        float(pred.mean()),
                        float(np.average(case, weights=weight)),
                    ]
                    if h == 30:
                        for label, mask in [
                            ("Low", pred < 0.1),
                            ("Medium", (pred >= 0.1) & (pred < 0.3)),
                            ("High", pred >= 0.3),
                        ]:
                            out["tiers"][label] = [
                                int(mask.sum()),
                                float(pred[mask].sum()),
                            ]
        # Events at day 90 remain comparable to those still followed later.
        stats["C"] = float(
            concordance_index(np.minimum(t, day + 1), -pred, event & (t <= day))
        )
        stats["IBS"] = float(np.trapezoid(losses, days) / 89)
        stats["losses"] = losses
        out["models"][name] = stats
    return out


def describe(x):
    from lifelines import KaplanMeierFitter
    from lifelines.utils import median_survival_times

    km = KaplanMeierFitter().fit(x[D], x[E])
    ci = km.confidence_interval_
    arr = products(x)
    end = arr["end"]

    def guarded(v):
        return int(v) if np.isfinite(v) and v <= end else None

    return {
        "n": len(x),
        "events": int(x[E].sum()),
        "median": guarded(km.median_survival_time_),
        "bounds": [guarded(z) for z in median_survival_times(ci).values[0]],
        "end": end,
        "s": arr["s"][: end + 1].tolist(),
        "ci": ci.reindex(range(end + 1), method="ffill").values.T.tolist(),
    }
