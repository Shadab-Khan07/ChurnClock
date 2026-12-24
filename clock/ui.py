"""Shared presentation components."""

import plotly.graph_objects as go
import streamlit as st

from .predict import ROOT

TEAL = "#078479"
BLUE = "#5067cb"
ORANGE = "#c68226"
RED = "#d85d57"
SLATE = "#8292ab"
COLORS = [TEAL, BLUE, ORANGE, RED, "#834baa", "#487da4", SLATE]
TIERS = {"Low": TEAL, "Medium": "#edae46", "High": RED}
ICON = {
    "people": "M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M13 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M16 3q6 4 0 8 M18 14q4 1 4 7",
    "clock": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M12 6v6l4 2",
    "risk": "M12 3 2 20h20Z M12 9v4m0 3v.3",
    "money": "M12 2v20 M17 6H9a3 3 0 0 0 0 6h6a3 3 0 0 1 0 6H7",
    "trend": "M3 18 9 12l4 3 8-10 M15 5h6v6",
}


def svg(kind, color):
    return f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{ICON[kind]}"/></svg>'


def html(content):
    st.markdown(content, unsafe_allow_html=True)


def sidebar(m):
    st.html("<style>" + (ROOT / "clock/style.css").read_text() + "</style>")
    menu = [
        "Executive overview",
        "Customer risk predictor",
        "Bulk customer analysis",
        "Survival intelligence",
        "Model performance",
        "About ChurnClock",
    ]
    icons = [
        "grid_view",
        "person_search",
        "table_view",
        "monitoring",
        "query_stats",
        "info",
    ]
    if "page" not in st.session_state:
        st.session_state.page = 0

    def go_to(i):
        st.session_state.page = i

    with st.sidebar:
        html(
            """<div class="brand"><svg width="38" height="38" viewBox="0 0 42 42" fill="none" stroke="#67dfca" stroke-width="3.2" stroke-linecap="round"><path d="M34 10a17 17 0 1 0 1 20"/><path d="M21 10v11l8 4" stroke="#effbff"/><path d="M36 16h3m-4 5h6"/></svg><div>Churn<span>Clock</span></div></div>"""
        )
        for i, name in enumerate(menu):
            if i in (0, 3):
                html(
                    '<div class="navlabel">'
                    + ("Workspace" if i == 0 else "Research")
                    + "</div>"
                )
            st.button(
                name,
                key=f"nav{i}",
                on_click=go_to,
                args=(i,),
                icon=f":material/{icons[i]}:",
                type="primary" if st.session_state.page == i else "secondary",
                width="stretch",
            )
        tag = "Synthetic demo" if m["demo"] else "KKBox · Private study"
        html(
            f'<div class="source"><b><i class="dot"></i>{tag}</b><br>Segment Kaplan–Meier<br>Built by Shadab Khan</div>'
        )
    if m["demo"]:
        st.warning(
            "Synthetic demo · Every chart, metric and prediction here uses simulated data."
        )
    return st.session_state.page


def heading(area, title, desc, tag):
    html(
        f'<div class="head"><div><div class="eyebrow">{area}</div><h1>{title}</h1><div class="muted">{desc}</div></div><span class="pill">{tag}</span></div>'
    )


def cards(items):
    content = ""
    for label, value, foot, kind, c in items:
        content += f'<div class="kpi"><div class="label">{label}<div class="glyph" style="background:{c}13">{svg(kind, c)}</div></div><div class="num">{value}</div><small>{foot}</small></div>'
    html('<div class="kpis">' + content + "</div>")


def panel(title, sub=""):
    html(f'<div class="panel">{title}</div><div class="sub">{sub}</div>')


def note(content):
    html(f'<div class="note">{content}</div>')


def line(fig, name, y, c, x=None, fill=False, step=True, dash="solid", fmt=".1%"):
    fig.add_trace(
        go.Scatter(
            x=list(range(len(y))) if x is None else x,
            y=y,
            name=name,
            mode="lines",
            line=dict(color=c, width=2.5, shape="hv" if step else "linear", dash=dash),
            fill="tozeroy" if fill else None,
            fillcolor="rgba(7,132,121,0.075)",
            hovertemplate=name + "  %{y:" + fmt + "}<extra></extra>",
        )
    )


def chart(fig, key, height=330, xlabel="Days since start", percent=True, legend=True):
    fig.update_layout(
        template="plotly_white",
        font=dict(family="Inter, Arial, sans-serif", size=12, color="#50637a"),
        height=height,
        margin=dict(l=4, r=13, t=6, b=6),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        hoverlabel=dict(bgcolor="white"),
        showlegend=legend,
        legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom", font_size=12),
    )
    fig.update_xaxes(
        title_text=xlabel,
        showgrid=False,
        zeroline=False,
        automargin=True,
        title_font_size=12,
    )
    fig.update_yaxes(gridcolor="#e9edf3", zeroline=False, automargin=True)
    if percent:
        fig.update_yaxes(tickformat=".0%", range=[0, 1.02], dtick=0.2)
    st.plotly_chart(
        fig, key=key, theme=None, config={"displayModeBar": False, "scrollZoom": False}
    )


def pct(v):
    return "N/A" if v is None else f"{v:.1%}"


def days(v):
    return "Unreached" if v is None else f"{v} d"
