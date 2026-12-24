"""ChurnClock | Streamlit entry point. Reads precomputed aggregates only."""

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from clock.predict import (
    HORIZONS,
    ROOT,
    action,
    batch,
    csv_bytes,
    load,
    predict,
    trajectory,
)
from clock.ui import (
    BLUE,
    COLORS,
    ORANGE,
    RED,
    SLATE,
    TEAL,
    TIERS,
    cards,
    chart,
    days,
    heading,
    html,
    line,
    note,
    panel,
    pct,
    sidebar,
)

st.set_page_config(
    page_title="ChurnClock · Retention intelligence",
    page_icon=":material/timelapse:",
    layout="wide",
)


@st.cache_resource
def read_model(path, stamp):
    return load(path)


def overview(m):
    groups = m["groups"]
    g = groups["Overall"]
    test = m["tests"]["0"]
    tiers = test["tiers"]
    n = test["n"]
    heading(
        "Retention intelligence",
        "Executive overview",
        "How long subscribers stay and where early churn concentrates.",
        "Synthetic cohort" if m["demo"] else "KKBox &nbsp; / &nbsp; 100K study",
    )
    cards(
        [
            (
                "Subscribers",
                f"{g['n']:,}",
                f"{g['n'] - g['events']:,} right-censored",
                "people",
                BLUE,
            ),
            (
                "Median survival",
                days(g["median"]),
                "Full cohort · Kaplan–Meier",
                "clock",
                TEAL,
            ),
            (
                "High risk",
                f"{tiers['High'][0]:,}",
                f"Of {n:,} test starts · 30 days",
                "risk",
                RED,
            ),
            (
                "90-day retention",
                pct(g["s"][90]),
                "Full cohort · estimated",
                "trend",
                TEAL,
            ),
        ]
    )
    left, right = st.columns([1.8, 1])
    with left, st.container(border=True, key="panelTrend"):
        panel(
            "Subscriber survival",
            "Estimated share still subscribed, by initial auto-renew status",
        )
        fig = go.Figure()
        for k, c in [("Overall", TEAL), ("Renewal on", BLUE), ("Renewal off", ORANGE)]:
            line(fig, k, groups[k]["s"], c, fill=k == "Overall")
        chart(fig, "overview", 350)
    with right, st.container(border=True, key="panelRing"):
        panel("30-day risk mix", f"{n:,} test subscribers at signup")
        ring = go.Figure(
            go.Pie(
                labels=list(TIERS),
                values=[tiers[t][0] for t in TIERS],
                hole=0.77,
                textinfo="none",
                sort=False,
                direction="clockwise",
                marker=dict(
                    colors=list(TIERS.values()), line=dict(color="white", width=3)
                ),
                hovertemplate="%{label} · %{value:,} (%{percent})<extra></extra>",
            )
        )
        ring.update_layout(
            height=196,
            showlegend=False,
            margin=dict(t=1, l=0, b=1, r=0),
            paper_bgcolor="rgba(0,0,0,0)",
            annotations=[
                dict(
                    text=f"<b>{tiers['High'][0] / n:.1%}</b>",
                    x=0.5,
                    y=0.56,
                    showarrow=False,
                    font_size=25,
                    font_color="#1b3049",
                ),
                dict(
                    text="High risk",
                    x=0.5,
                    y=0.39,
                    showarrow=False,
                    font_size=12,
                    font_color="#5c6d84",
                ),
            ],
        )
        st.plotly_chart(ring, key="donut", theme=None, config={"displayModeBar": False})
        html(
            "".join(
                f'<div class="legendrow"><span><i class="dot" style="background:{c}"></i>{k} risk</span><b>{tiers[k][0]:,} &nbsp; · &nbsp; {tiers[k][0] / n:.1%}</b></div>'
                for k, c in TIERS.items()
            )
        )
    with st.container(border=True, key="panelDecision"):
        panel("Retention priorities", "The first 30 days after signup")
        left, right = st.columns([1.8, 1])
        with left:
            off, on = [1 - groups[k]["s"][30] for k in ["Renewal off", "Renewal on"]]
            note(
                f"<b>Renewal gap</b> &nbsp; Estimated churn was {off:.1%} with auto-renew off and {on:.1%} with it on. Plan mix differs. Test reminders with a control group before attributing any benefit to auto-renew."
            )
            st.caption(
                "High risk starts at 30% predicted churn. Medium starts at 10%. These are illustrative outreach thresholds."
            )
        with right:
            price = st.number_input(
                "Monthly value per subscriber · USD", 0.0, 100000.0, 12.0, 1.0
            )
            total = sum(z[1] for z in tiers.values())
            st.metric("30-day revenue at risk", f"${total * price:,.0f}")
        st.caption(
            f"Scenario only · {total:,.1f} expected churns across the test starts × one hypothetical month of revenue. Excludes timing, margin, recovery and discounts. No currency conversion or realized loss."
        )


def individual(m):
    heading(
        "Decision tools",
        "Customer risk predictor",
        "Use the original plan and payment, plus elapsed active days.",
        "Conditional forecast",
    )
    catalog = [tuple(map(int, c.split("/"))) for c in m["catalog"]]
    with st.container(border=True, key="panelInput"):
        cols = st.columns(4)
        plans = sorted({z[0] for z in catalog})
        p = cols[0].selectbox(
            "Initial plan · days",
            plans,
            index=plans.index(30),
            format_func=lambda x: str(x) if x else "0 · unknown code",
        )
        options = sorted({z[1] for z in catalog if z[0] == p})
        a = cols[1].selectbox(
            "Amount paid · source units",
            options,
            index=options.index(149) if 149 in options else 0,
        )
        ren = sorted({z[2] for z in catalog if z[:2] == (p, a)}, reverse=True)
        r = cols[2].selectbox(
            "Initial auto-renew", ren, format_func=lambda x: "On" if x else "Off"
        )
        t = cols[3].number_input("Current tenure · days", 0, 820, 0, 1)
        st.caption(
            "Choices depend on the previous field. Only combinations with at least 30 training records are available. Tenure is measured after the end of each day."
        )
    z = predict(m, p, a, r, t)
    tier = z["tier"]
    if z["pooled"]:
        st.warning(
            "Sparse combination · estimate pooled with other uncommon profiles in the same plan band. Payment and renewal differences are not resolved within this pool."
        )
    if not p:
        st.warning("A zero code has ambiguous meaning. Verify the plan before acting.")
    if t + 90 > z["end"]:
        st.warning(
            f"Support ends at day {z['end']}. Later probabilities are unavailable. N/A does not mean zero risk."
        )
    cards(
        [
            (f"Next {h} days", pct(z["risk"][h]), "Churn probability", "trend", c)
            for h, c in zip(HORIZONS, [TEAL, BLUE, ORANGE])
        ]
        + [("30-day tier", tier, "Outreach priority", "risk", TIERS.get(tier, SLATE))]
    )
    left, right = st.columns([1.8, 1])
    with left, st.container(border=True, key="panelForecast"):
        panel(
            "Remaining subscription survival",
            f"Conditional on being active through day {t}",
        )
        fig = go.Figure()
        for k, c in [("Segment KM", TEAL), ("Pooled KM", SLATE), ("Cox PH", ORANGE)]:
            y = trajectory(m, p, a, r, t, k)
            if y:
                line(
                    fig,
                    k,
                    y,
                    c,
                    fill=k == "Segment KM",
                    dash="solid" if k == "Segment KM" else "dot",
                )
        if t < z["end"]:
            chart(fig, "individual", 315, "Additional days from today")
        else:
            st.info("No supported future days at this tenure.")
        st.caption(
            "Segment KM supplies the scores. Cox and the pooled curve are shown for comparison. A flat step can mean no observed events."
        )
    with right, st.container(border=True, key="panelAction"):
        panel("Median remaining time", "First supported crossing of 50% survival")
        st.metric("Remaining days", days(z["median"]), label_visibility="collapsed")
        st.caption(
            f"{z['n']:,} training starts in this segment · estimates through day {z['end']}. Unreached means the curve stayed above 50% or follow-up was insufficient."
        )
        panel("Suggested action")
        note(action(tier, p, r))
    with st.expander("What drives this estimate?", expanded=True):
        st.write(
            f"Initial plan code {p}, payment {a} and auto-renew {'on' if r else 'off'} identify the training group. The {t} elapsed days change which portion of the curve is relevant. Subscribers with the same profile and tenure share this estimate."
        )
        pool = trajectory(m, p, a, r, t, "Pooled KM")
        if len(pool) > 30:
            st.write(
                f"Compared with all training subscribers still active at this tenure, the 30-day risk difference is {(z['risk'][30] - (1 - pool[30])) * 100:+.1f} percentage points. This comparison combines multiple factors."
            )
        st.caption(
            "Low <10% · Medium 10% to below 30% · High ≥30%. Treat suggestions as hypotheses. Exact cancellation dates and effects of changing a plan are unknown."
        )


def bulk(m):
    heading(
        "Decision tools",
        "Bulk customer analysis",
        "Rank active subscribers by next-month churn probability.",
        "CSV · up to 10,000 rows",
    )
    sample = (ROOT / "examples/synthetic_customers.csv").read_bytes()
    with st.container(border=True, key="panelBatch"):
        panel(
            "Prepare your file",
            "Use safe aliases only. On a hosted demo, use fictional inputs.",
        )
        a, b = st.columns(2)
        a.download_button(
            "Download synthetic example",
            sample,
            "synthetic_customers.csv",
            "text/csv",
            icon=":material/download:",
            on_click="ignore",
        )
        catalog = pd.DataFrame(
            [list(map(int, k.split("/"))) for k in m["catalog"]],
            columns=["payment_plan_days", "actual_amount_paid", "is_auto_renew"],
        )
        b.download_button(
            "Download supported profiles",
            csv_bytes(catalog),
            "profiles.csv",
            "text/csv",
            icon=":material/download:",
            on_click="ignore",
        )
        file = st.file_uploader("Upload a UTF-8 customer CSV", type="csv")
        run = st.checkbox(
            "Use the eight synthetic examples", value=False, disabled=file is not None
        )
        with st.expander("CSV schema and scoring rules"):
            st.code(sample.decode().splitlines()[0], language=None)
            st.write(
                "One row per active customer. Use a unique alias starting with a letter, number or underscore. Enter original plan days, payment in source units, original renewal (0 or 1), completed days (0–820) and assumed monthly USD. Choose a supported combination. Later duplicates are flagged after the first valid row."
            )
            st.write(
                "Priority sorts by 30-day risk, then monthly exposure. A blank horizon means insufficient follow-up. Missing medians indicate no supported crossing. Rows with errors remain in the export."
            )
    if not file and not run:
        return
    try:
        df = batch(m, file.getvalue() if file else sample)
    except ValueError as exc:
        st.error(str(exc))
        return
    count = int(df.risk_30d.notna().sum())
    cards(
        [
            ("Rows", f"{len(df):,}", "All submitted records", "people", BLUE),
            (
                "30-day scores",
                f"{count:,}",
                f"{len(df) - count:,} unscored",
                "trend",
                TEAL,
            ),
            ("High risk", str((df.tier == "High").sum()), "At least 30%", "risk", RED),
            (
                "30-day exposure",
                f"${df.exposure_usd.sum():,.2f}" if count else "N/A",
                "Scored rows · USD",
                "money",
                ORANGE,
            ),
        ]
    )
    st.caption(
        "Exposure = sum of 30-day risk × one month of assumed USD per scored row. Excludes unscored rows, recoveries and margins. This scenario does not measure actual losses."
    )
    if (df.status != "OK").any():
        st.warning(
            "Review rows marked Invalid, Partial or Unsupported in the status and note columns."
        )
    st.dataframe(
        df,
        hide_index=True,
        width="stretch",
        column_config={
            f"risk_{h}d": st.column_config.NumberColumn(f"{h}d risk", format="percent")
            for h in HORIZONS
        },
    )
    st.download_button(
        "Download ranked report",
        csv_bytes(df),
        "churnclock_ranked.csv",
        "text/csv",
        type="primary",
        on_click="ignore",
        icon=":material/download:",
    )
    st.caption(
        "The CSV stores probabilities from 0 to 1. A zero plan code requires billing review."
    )


def diagnostics(m):
    with st.container(border=True, key="panelHR"):
        panel(
            "Cox hazard ratios",
            "Regularized fit · approximate 95% intervals · logarithmic scale",
        )
        names = list(m["hr"])
        hr, lo, hi, p = map(list, zip(*m["hr"].values()))
        fig = go.Figure(
            go.Scatter(
                y=names,
                x=hr,
                mode="markers",
                marker=dict(color=TEAL, size=10),
                error_x=dict(
                    type="data",
                    array=[a - b for a, b in zip(hi, hr)],
                    arrayminus=[a - b for a, b in zip(hr, lo)],
                    symmetric=False,
                ),
                hovertemplate="%{y} · HR %{x:.3f}<extra></extra>",
            )
        )
        fig.add_vline(x=1, line_dash="dot", line_color=SLATE)
        fig.update_xaxes(type="log")
        chart(fig, "hazards", 265, "Hazard ratio", False, False)
        st.dataframe(
            pd.DataFrame(
                {
                    "Feature": names,
                    "HR": [f"{v:.3f}" for v in hr],
                    "95% CI": [f"{a:.3f} – {b:.3f}" for a, b in zip(lo, hi)],
                    "PH p-value": [f"{v:.3g}" for v in p],
                    "PH flag": ["Review" if v < 0.05 / 6 else "—" for v in p],
                }
            ),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "References are 22–31 days, positive payment and renewal off. Hazard ratios above 1 indicate higher fitted instantaneous hazard. A fixed ratio may mislead when effects vary over time."
        )
        note(
            f"{sum(v < 0.05 / 6 for v in p)} of 6 terms flagged by scaled Schoenfeld tests with KM time transform on a 5,000-row training refit (p < 0.05/6). Segment KM allows distinct curve shapes and renewal spikes."
        )


def survival(m):
    heading(
        "Research",
        "Survival intelligence",
        "Compare retention through the observed follow-up period.",
        "Descriptive · full cohort",
    )
    groups = m["groups"]
    with st.container(border=True, key="panelKM"):
        mode = st.radio(
            "Compare by", ["Auto-renew", "Plan duration", "Overall"], horizontal=True
        )
        names = (
            list(groups)[:3]
            if mode == "Auto-renew"
            else list(groups)[3:]
            if mode == "Plan duration"
            else ["Overall"]
        )
        ci = st.checkbox("Show pointwise 95% confidence bands", value=mode == "Overall")
        fig = go.Figure()
        for k, c in zip(names, COLORS):
            z = groups[k]
            if ci:
                for j, y in enumerate(z["ci"]):
                    fig.add_trace(
                        go.Scatter(
                            x=list(range(len(y))),
                            y=y,
                            mode="lines",
                            line=dict(width=0, shape="hv"),
                            showlegend=False,
                            hoverinfo="skip",
                            fill="tonexty" if j else None,
                            fillcolor="rgba("
                            + ",".join(str(int(c[i : i + 2], 16)) for i in [1, 3, 5])
                            + ",0.13)",
                        )
                    )
            line(fig, k, z["s"], c)
        chart(fig, "cohort", 385)
        rows = []
        for k in names:
            z = groups[k]
            rows.append(
                [
                    k,
                    z["n"],
                    days(z["median"]),
                    " – ".join(map(days, z["bounds"])),
                    *[pct(1 - z["s"][h]) if h <= z["end"] else "N/A" for h in HORIZONS],
                ]
            )
        st.dataframe(
            pd.DataFrame(
                rows,
                columns=[
                    "Segment",
                    "Starts",
                    "Median",
                    "95% median CI",
                    "30d churn",
                    "60d churn",
                    "90d churn",
                ],
            ),
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Curves stop when fewer than 30 remain at risk, estimated censoring survival drops below 10%, or survival reaches zero. Segments may have different coverage. Plan timing can mechanically drive risk."
        )
    diagnostics(m)


def performance(m):
    heading(
        "Research",
        "Model performance",
        "Compare ranking, probability error and calibration on held-out subscribers.",
        "Independent customer splits",
    )
    v = m["validation"]
    note(
        f"<b>Selected on validation</b> &nbsp; Segment KM had the lowest integrated Brier score ({v['models']['Segment KM']['IBS']:.4f}) over days 1–90. Test results below use the frozen training fit."
    )
    stage = st.radio(
        "Evaluation sample",
        [
            "Test · signup",
            "Test · day 30",
            "Test · day 90",
            "Test · day 180",
            "Validation · signup",
        ],
        horizontal=True,
    )
    day = stage.split()[-1] if "day" in stage else "0"
    data = v if stage.startswith("V") else m["tests"][day]
    scores = data["models"]["Segment KM"]
    cards(
        [
            (
                "90-day C-index",
                f"{scores['C']:.4f}",
                "Higher ranks better",
                "trend",
                TEAL,
            ),
            (
                "Integrated Brier",
                f"{scores['IBS']:.4f}",
                "Lower is better",
                "trend",
                BLUE,
            ),
            ("30-day Brier", f"{scores['30']:.4f}", "Lower is better", "clock", TEAL),
            (
                "Evaluated",
                f"{data['n']:,}",
                f"Of {data['eligible']:,} eligible",
                "people",
                BLUE,
            ),
        ]
    )
    with st.container(border=True, key="panelMetrics"):
        panel(
            "Model comparison",
            "Same supported subscribers for every model within each sample",
        )
        frame = (
            pd.DataFrame(data["models"]).T[["C", "IBS", "30", "60", "90"]].astype(float)
        )
        frame.columns = ["C-index", "IBS", "Brier 30d", "Brier 60d", "Brier 90d"]
        st.dataframe(frame.style.format("{:.4f}"), width="stretch")
        st.caption(
            "Harrell concordance uses 90-day risk and events through day 90. Brier scores use segment-specific inverse censoring weights. IBS is the normalized daily trapezoidal integral. Full evaluation includes pooled rare profiles, including combinations hidden in the input form."
        )
    if not m["demo"]:
        with st.expander("How much ranking comes from plan mix?"):
            st.write(
                "At signup the test C-index falls from 0.894 across all starts to 0.819 across 9,054 30-day plans and 0.724 across 7,360 paid 30-day plans. Among the 1,967 accounts with a 30-day plan, payment of 149 and auto-renew on, every prediction ties (0.500)."
            )
            st.caption(
                "Exploratory test subsets from sensitivity.py. The form covers 14,919 of 15,000 test profiles. Full-cohort evaluation also includes rarer combinations in pooled bands."
            )
    h = st.radio("Calibration horizon in days", ["30", "60", "90"], horizontal=True)
    left, right = st.columns(2)
    with left, st.container(border=True, key="panelCalibration"):
        panel("Calibration", "Observed churn vs predicted probability")
        bins = data["bins"][h]
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=[0, 1],
                y=[0, 1],
                mode="lines",
                line=dict(dash="dot", color=SLATE),
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=[b[1] for b in bins],
                y=[b[2] for b in bins],
                customdata=[b[0] for b in bins],
                mode="markers",
                marker=dict(color=TEAL, size=11),
                hovertemplate="Observed %{y:.1%} · n=%{customdata}<extra></extra>",
            )
        )
        fig.update_xaxes(tickformat=".0%", range=[-0.03, 1.03])
        chart(fig, "calibration", 285, "Predicted churn", True, False)
        pred, obs = data["bins"][h + "mean"]
        st.caption(
            f"Mean prediction {pred:.2%} · weighted observed {obs:.2%}. Points show 10-point probability bins with ≥30 people."
        )
    with right, st.container(border=True, key="panelLoss"):
        panel("Daily Brier score", "Probability error after the selected landmark")
        fig = go.Figure()
        for (k, z), c in zip(data["models"].items(), [SLATE, ORANGE, BLUE, TEAL]):
            line(fig, k, z["losses"], c, x=list(range(1, 91)), step=False, fmt=".4f")
        chart(fig, "losses", 285, "Additional days", False)
        st.caption(
            "Compare within a selected sample. Lower error at later tenures may reflect fewer events."
        )
    diagnostics(m)
    st.caption(
        "Random splits within one historical sample cannot establish future performance. Censoring independence, label reconstruction and calendar drift remain unverified. Late medians and sparse groups are uncertain."
    )


def about(m):
    heading(
        "Project",
        "About ChurnClock",
        "Survival analysis for subscription retention.",
        "Research prototype",
    )
    with st.container(border=True, key="panelAbout"):
        panel("What is the prediction?")
        st.write(
            "For someone still subscribed today, estimate the probability of first observed churn in the next 30, 60 or 90 days. Segment curves pair the original transaction with elapsed tenure."
        )
        st.latex(r"P(t<T\le t+h\mid T>t,X)=1-\frac{S(t+h\mid X)}{S(t\mid X)}")
        st.write(
            "The demo uses simulated starts, churn and censoring."
            if m["demo"]
            else "This study uses 100,000 first observed KKBox subscription episodes from a historical research mirror. Churn is recorded at expiry when renewal was absent for 30 days. The confirmation window is not added to the event time. Censored records contribute until follow-up ends."
        )
        st.write(
            "A 70/15/15 event-stratified split separates fitting, selection and evaluation. Only plan length, recorded payment and auto-renew at the end of the start day enter the scorer. IDs, outcomes, cancellation, demographic data and missingness are excluded."
        )
        st.write(
            "The 10% and 30% cutoffs illustrate low-cost reminders and higher-cost review. With a hypothetical $10 benefit per would-be churner after allowing for intervention success, $1 and $3 actions break even at those risks. Test actual uplift, costs and consent first."
        )
        st.caption(
            "Python · NumPy · pandas · scikit-learn · lifelines · Plotly · Streamlit · SQLite for the original SQL analysis"
        )
    with st.container(border=True, key="panelAuthor"):
        panel("Shadab Khan", "Developer")
        st.markdown(
            "[GitHub](https://github.com/Shadab-Khan07) &nbsp; · &nbsp; [Portfolio](https://shadab-khan07.github.io/)"
        )
        st.caption(
            "Educational estimates only. The historical data does not establish a causal effect, an exact churn date or transfer to other businesses."
        )


demo = os.getenv("CHURNCLOCK_DEMO") == "1" or not (ROOT / "private/model.json").exists()
path = ROOT / ("demo" if demo else "private") / "model.json"
try:
    m = read_model(path, path.stat().st_mtime_ns)
    if m["demo"] != demo:
        raise ValueError("Mislabeled artifact")
except (OSError, ValueError, KeyError, IndexError, TypeError):
    st.error(
        "Model missing or invalid. Restore the bundled artifact or run the offline training command in the README."
    )
    st.stop()
[overview, individual, bulk, survival, performance, about][sidebar(m)](m)
