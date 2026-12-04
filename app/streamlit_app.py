"""Demo page for PD scorecard v1: score a loan, then look inside the model.

Scoring comes only from app/scoring.py and the export it reads (D-069). The
other numbers on the page come from the results files in docs/.

Run from the repo root:  streamlit run app/streamlit_app.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import altair as alt
import content
import pandas as pd
import streamlit as st
from scoring import ScoringStop, load_model, score_loan

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"


def _mix(a: str, b: str, t: float) -> str:
    """A colour part of the way from a to b (t = 0 to 1)."""
    x = [int(a[i : i + 2], 16) for i in (1, 3, 5)]
    y = [int(b[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * t):02X}" for p, q in zip(x, y))


def _ruler(risky: str, middle: str, safe: str) -> list[str]:
    """Colours for the 10 score bands: gold (riskier), a quiet middle, blue."""
    colours = []
    for band in range(10):
        t = band / 9
        if t < 0.5:
            colours.append(_mix(risky, middle, t * 2))
        else:
            colours.append(_mix(middle, safe, t * 2 - 1))
    return colours


def _text_on(colour: str) -> str:
    """Dark text on a light band, white text on a dark one."""
    r, g, b = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return "#1B2A4A" if 0.299 * r + 0.587 * g + 0.114 * b > 150 else "#FFFFFF"


# Navy on light navy, with champagne gold. The theme in .streamlit/config.toml
# uses the same page, text and line colours.
P = {
    "page": "#C9D4E5", "panel": "#FFFFFF", "hero": "#1B2A4A", "line": "#B3C1D6",
    "slip": "#1B2A4A", "sliptext": "#FFFFFF", "slipmuted": "#B9C2D3",
    "ink": "#1B2A4A", "muted": "#44526B", "accent": "#C8A96A", "gold": "#8A6418",
    "blue": "#2F6BC6", "amber": "#B8862B", "ghost": "#E3E8F0",
    "grid": "#EEF1F6", "axis": "#C3CDDB", "shade": "#F3E8CF", "diag": "#AEBBCD",
    "on": "#FFFFFF",
}  # fmt: skip
RULER = _ruler("#B8862B", "#E6E1D6", "#2F6BC6")
RULER_TEXT = [_text_on(colour) for colour in RULER]
BLUE, AMBER, GHOST = P["blue"], P["amber"], P["ghost"]  # test / 2017 / best bin
INK, MUTED, PANEL = P["ink"], P["muted"], P["panel"]
FONT = "IBM Plex Sans, sans-serif"
LOG_TICKS = [0.0005, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2]

st.set_page_config(
    page_title="Mortgage PD scorecard v1 | Kunal Yadav",
    page_icon=":material/real_estate_agent:",
    layout="wide",
)


@st.cache_data
def model() -> dict[str, Any]:
    return load_model()


@st.cache_data
def market_rates() -> pd.DataFrame:
    return pd.read_csv(Path(__file__).parent / "market_rates.csv")


@st.cache_data
def results(name: str) -> pd.DataFrame:
    return pd.read_csv(DOCS / name)


def pct(value: float, places: int = 2) -> str:
    return f"{value * 100:.{places}f}%"


def chart(layer: alt.Chart, height: int = 260) -> alt.Chart:
    """One look for every chart: quiet axes, light grid, the page's font."""
    return (
        layer.properties(height=height)
        .configure(font=FONT, background="transparent")
        .configure_axis(
            labelColor=MUTED,
            titleColor=MUTED,
            gridColor=P["grid"],
            domainColor=P["axis"],
            tickColor=P["axis"],
            labelFontSize=12,
            titleFontSize=12,
            titleFontWeight="normal",
        )
        .configure_legend(labelColor=INK, titleColor=MUTED, orient="top")
        .configure_view(stroke=None)
    )


# --- Page style ---------------------------------------------------------------

css_vars = ";".join(f"--{name}:{value}" for name, value in P.items())
st.html(f"<style>:root{{{css_vars}}}</style>")
st.html("""
<style>
.stApp {background:var(--page);}
.hero {display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:2.5rem;
       align-items:end; background:var(--hero); color:#F4F6FA; border-radius:16px;
       border:1px solid var(--line); padding:2.2rem 2.4rem 1.8rem; margin-bottom:.6rem;}
.hero h1 {font-family:'Source Serif 4', Georgia, serif; font-weight:600;
          font-size:2.35rem; line-height:1.15; margin:0 0 .7rem; color:#FFFFFF;
          max-width:26ch; padding:0;}
.hero p {font-size:1.05rem; line-height:1.55; max-width:68ch; margin:0 0 .5rem;
         color:#D7DFEB;}
.hero .rule {width:64px; height:4px; background:var(--accent); border-radius:2px;
             margin:0 0 1.1rem;}
.hero .small {font-size:.85rem; color:#9FB0C8; margin-top:1rem;}
.hero a {color:var(--accent);}
.proof {border-left:3px solid var(--accent); padding:.2rem 0 .2rem 1.1rem;}
.proof div {margin:0 0 .85rem; color:#D7DFEB; font-size:.95rem; line-height:1.45;}
.proof b {display:block; color:#FFFFFF; font-size:1.25rem; font-weight:600;}
.stTabs [role="tablist"] {gap:.45rem; flex-wrap:wrap; border:none; box-shadow:none;}
.stTabs [data-testid="stTab"] {background:var(--panel); border:1px solid var(--line);
       border-radius:999px; padding:.45rem 1.05rem; height:auto;}
.stTabs [data-testid="stTab"] p {color:var(--ink); font-weight:500;}
.stTabs [data-testid="stTab"][aria-selected="true"] {background:var(--accent);
       border-color:var(--accent);}
.stTabs [data-testid="stTab"][aria-selected="true"] p {color:#14213D;}
.stTabs .react-aria-SelectionIndicator {display:none;}
[class*="st-key-card"] {background:var(--panel);}
[data-testid="stHeading"] h3 {border-left:4px solid var(--accent);
       padding-left:.7rem; margin-top:.4rem;}
.slip {background:var(--slip); border:1px solid var(--line); border-radius:14px;
       padding:1.4rem 1.6rem 1.2rem; color:var(--sliptext);}
.slip .score {font-family:'Source Serif 4', Georgia, serif; font-size:3.8rem;
              line-height:1; color:var(--sliptext); font-weight:600;}
.slip .scorelabel {color:var(--slipmuted); font-size:.95rem; margin-bottom:.3rem;}
.ruler {display:flex; height:36px; margin:1.2rem 0 .3rem; border-radius:8px;
        overflow:hidden;}
.ruler div {display:flex; align-items:center; justify-content:center;
            font-size:.8rem; border-right:2px solid var(--slip);}
.ruler div:last-child {border-right:none;}
.ruler div.on {box-shadow:inset 0 0 0 3px var(--on); font-weight:700;}
.marker {position:relative; height:14px; margin-top:-2px;}
.marker span {position:absolute; transform:translateX(-50%); width:0; height:0;
              border-left:8px solid transparent; border-right:8px solid transparent;
              border-bottom:12px solid var(--accent);}
.ends {display:flex; justify-content:space-between; color:var(--slipmuted);
       font-size:.8rem;}
.pds {display:flex; gap:2.4rem; flex-wrap:wrap; margin-top:1.1rem;}
.pds .v {font-size:1.8rem; color:var(--sliptext); font-weight:600;}
.pds .k {font-size:.85rem; color:var(--slipmuted);}
.note {color:var(--muted); font-size:.9rem;}
.phone-only {display:none;}
.slip .hint {color:var(--slipmuted); font-size:.85rem; margin-top:.8rem;}
.stopbox {background:#FBE9E9; color:#7A1F1F; border:1px solid #E9B9B9;
          border-radius:12px; padding:1rem 1.2rem; line-height:1.5;}
.timeline {border-left:3px solid var(--line); margin-left:.4rem; padding-left:1.2rem;}
.timeline .s {margin:0 0 .8rem; display:grid; grid-template-columns:3.2rem 1fr;
              line-height:1.5;}
.timeline .s b {color:var(--gold);}
.limit {background:var(--panel); border:1px solid var(--line); border-radius:12px;
        padding:1rem 1.3rem .7rem; margin-bottom:.8rem; height:100%;}
.limit h4 {font-family:'Source Serif 4', Georgia, serif; margin:0 0 .35rem;
           color:var(--ink); font-size:1.2rem; padding:0;}
.limit .n {color:var(--gold); font-weight:600; margin-right:.4rem;}
.limit p {margin:.2rem 0; line-height:1.55; color:var(--ink);}
.limit .need {color:var(--muted);}
@media (max-width: 900px) {
  .hero {grid-template-columns:1fr; gap:1.2rem;}
}
@media (max-width: 640px) {
  /* On a phone: score card first, then the form, then the charts */
  .phone-only {display:block;}
  .desk-only {display:none;}
  .hero {padding:1.5rem 1.3rem 1.2rem;}
  .hero h1 {font-size:1.75rem;}
  .slip .score {font-size:2.9rem;}
  .pds {gap:.6rem 1.6rem;}
  .pds .v {font-size:1.4rem;}
  .ruler div {font-size:.65rem;}
}
</style>
""")

m = model()
st.html(f"""
<div class="hero"><div>
  <div class="rule"></div>
  <h1>Will this mortgage default in its first two years?</h1>
  <p>A points scorecard built on 265,433 Freddie Mac home loans from 2005 to
  2012, frozen as version 1 and graded on loans it never saw, including a
  whole later year (2017). Enter a loan and see every point it earns.</p>
  <p>This is a demo of a portfolio model, not a lending decision.
  The PD is the chance of default within 24 months, at the 2005-2012 level.</p>
  <div class="small">Built by Kunal Yadav.
  <a href="{content.REPO_URL}">Code, tests and every design choice on GitHub</a>.
  </div>
</div>
<div class="proof">
  <div><b>Gini 0.68</b>on 43,793 test loans it never saw</div>
  <div><b>2.59% predicted, 2.64% actual</b>average PD on the same test loans</div>
  <div><b>3.6 times too high on 2017</b>a calm year: reported, not hidden</div>
</div></div>
""")

score_tab, inside_tab, grade_tab, data_tab, limits_tab = st.tabs(
    [
        "Score a loan",
        "Inside the scorecard",
        "How well it works",
        "The data",
        "Its limits",
    ]
)

# --- Inputs -----------------------------------------------------------------------

DEFAULTS = content.EXAMPLES["Typical"]
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("spread_mode", "Type it")


def use_example(name: str) -> None:
    for key, value in content.EXAMPLES[name].items():
        st.session_state[key] = value
    st.session_state["spread_mode"] = "Type it"
    for key in ("blank_credit_score", "blank_original_ltv", "blank_dti", "blank_nb"):
        st.session_state[key] = False


def spread_from_rate(term: float) -> tuple[float | None, str]:
    """Rate spread the way sql/18 builds it: the loan's rate minus the market
    rate for its term, in the month 3 months before the first payment."""
    rate = st.number_input(
        "Interest rate (%)", 0.5, 20.0, 6.875, step=0.125, key="note_rate"
    )
    first = st.date_input(
        "First payment date",
        value=pd.Timestamp("2025-03-01"),
        min_value=pd.Timestamp("2000-04-01"),
        max_value=pd.Timestamp("2027-01-31"),
        key="first_payment",
    )
    lock = (pd.Timestamp(first).to_period("M") - 3).strftime("%Y-%m")  # D-058
    column, kind = ("rate_15", "15-year") if term <= 180 else ("rate_30", "30-year")
    rates = market_rates().set_index("month")
    if lock not in rates.index or pd.isna(rates.loc[lock, column]):
        return None, f"No {kind} market rate for {lock}, so there is no spread."
    market = float(rates.loc[lock, column])
    spread = round(rate - market, 3)
    return spread, (
        f"{rate:.3f} minus the {kind} market rate in {lock} ({market:.2f}) "
        f"= **{spread:+.2f}**. The market rate is the one 3 months before the "
        "first payment, roughly when the borrower locked the rate, and the "
        "15-year rate for loans of 15 years or less, the 30-year rate otherwise."
    )


def is_blank(key: str) -> bool:
    """A 'not provided' box is drawn under its input, so read it first."""
    return bool(st.session_state.get(key, False))


def loan_inputs() -> dict[str, Any]:
    """The 8 facts. A ticked 'not provided' box sends a blank (None)."""
    st.markdown("Start from an example, then change anything.")
    cols = st.columns(3)
    for col, name in zip(cols, content.EXAMPLES, strict=True):
        col.button(name, on_click=use_example, args=(name,), width="stretch")

    with st.container(border=True, key="card1"):
        st.markdown("**Borrower**")
        a, b = st.columns(2)
        with a:
            credit = st.number_input(
                "Credit score",
                0,
                999,
                step=1,
                key="credit_score",
                disabled=is_blank("blank_credit_score"),
                help="300 to 850 is scored; anything else hits a stop rule.",
            )
            blank_cs = st.checkbox("Not provided", key="blank_credit_score")
        with b:
            dti = st.number_input(
                "Debt-to-income (%)",
                0,
                65,
                step=1,
                key="original_dti_ratio",
                disabled=is_blank("blank_dti"),
                help="Freddie Mac leaves any DTI above 65% blank.",
            )
            blank_dti = st.checkbox("Not provided", key="blank_dti")
        borrowers = st.radio(
            "Borrowers",
            [1, 2, 3, 4],
            horizontal=True,
            key="number_of_borrowers",
            disabled=is_blank("blank_nb"),
        )
        blank_nb = st.checkbox("Not provided", key="blank_nb")

    with st.container(border=True, key="card2"):
        st.markdown("**Loan**")
        a, b = st.columns(2)
        with a:
            ltv = st.number_input(
                "Loan-to-value (%)",
                1,
                105,
                step=1,
                key="original_ltv",
                disabled=is_blank("blank_original_ltv"),
            )
            blank_ltv = st.checkbox("Not provided", key="blank_original_ltv")
        with b:
            term = st.number_input("Term (months)", 60, 480, step=12, key="loan_term")
        state = st.selectbox(
            "State",
            sorted(content.STATES),
            format_func=lambda code: f"{content.STATES[code]} ({code})",
            key="property_state",
        )
        channel = st.selectbox(
            "Channel",
            list(content.CHANNELS),
            format_func=lambda code: content.CHANNELS[code],
            key="channel",
        )
        if channel != "R":
            st.caption(
                "Broker, correspondent and other third-party loans are scored as "
                "one group. Freddie Mac changed these codes in 2008, so retail "
                "against third party is the only split that means the same in "
                "every year."
            )

    with st.container(border=True, key="card3"):
        st.markdown("**Price**")
        mode = st.segmented_control(
            "Rate spread",
            ["Type it", "Work it out from the rate"],
            key="spread_mode",
            help=content.FEATURE_NOTES["rate_spread"],
        )
        if mode == "Work it out from the rate":
            spread, working = spread_from_rate(term)
            st.markdown(working)
        else:
            spread = st.number_input(
                "Rate spread (percentage points)",
                -3.0,
                5.0,
                step=0.05,
                format="%.2f",
                key="rate_spread",
            )

    return {
        "credit_score": None if blank_cs else credit,
        "original_ltv": None if blank_ltv else ltv,
        "rate_spread": spread,
        "original_dti_ratio": None if blank_dti else dti,
        "number_of_borrowers": None if blank_nb else borrowers,
        "loan_term": term,
        "property_state": state,
        "channel": channel,
    }


# --- Results ----------------------------------------------------------------------


def slip(result: dict[str, Any], phone: bool = False) -> str:
    """The score on its own ruler of 10 bands, with the two PDs under it.

    Drawn twice: beside the form on a wide screen, and above it on a phone.
    """
    edges = m["bands"]["edges"]
    low = sum(min(b["points"] for b in f["bins"]) for f in m["features"])
    high = sum(max(b["points"] for b in f["bins"]) for f in m["features"])
    bounds = [low, *edges, high]
    cells = "".join(
        f'<div class="{"on" if band == result["band"] else ""}" '
        f'style="flex:{bounds[band] - bounds[band - 1]:.2f}; '
        f'background:{RULER[band - 1]}; color:{RULER_TEXT[band - 1]}">'
        f"{band}</div>"
        for band in range(1, 11)
    )
    where = (result["score"] - low) / (high - low) * 100
    hint = '<div class="hint">Change the loan below.</div>' if phone else ""
    return f"""
<div class="slip {"phone-only" if phone else "desk-only"}">
  <div class="scorelabel">Score</div>
  <div class="score">{result["score"]:.0f}</div>
  <div class="ruler">{cells}</div>
  <div class="marker"><span style="left:{where:.1f}%"></span></div>
  <div class="ends"><span>{low:.0f}, riskier</span>
  <span>Band {result["band"]} of 10</span><span>safer, {high:.0f}</span></div>
  <div class="pds">
    <div><div class="v">{pct(result["calibrated_pd"])}</div>
    <div class="k">Calibrated PD, 24 months</div></div>
    <div><div class="v">{pct(result["raw_pd"])}</div>
    <div class="k">PD from the score, before calibration</div></div>
  </div>{hint}
</div>
"""


def band_sentence(band: int) -> str:
    rates = m["bands"]["rates"][band - 1]
    return (
        f"In band {band}, {pct(rates['test_default_rate'])} of test loans "
        f"(2005-2012) and {pct(rates['oot_default_rate'])} of 2017 loans "
        "defaulted within 24 months."
    )


def points_chart(result: dict[str, Any]) -> None:
    rows = pd.DataFrame(result["features"]).drop(columns="value")  # mixed types
    rows["name"] = rows["feature"].map(content.LABELS)
    rows["best"] = rows["points"] + rows["points_lost"]
    order = list(rows["name"])
    tooltip = [
        alt.Tooltip("name:N", title="Feature"),
        alt.Tooltip("bin:N", title="Bin"),
        alt.Tooltip("points:Q", title="Points", format=".1f"),
        alt.Tooltip("best:Q", title="Best bin", format=".1f"),
        alt.Tooltip("points_lost:Q", title="Points lost", format=".1f"),
    ]
    y = alt.Y("name:N", sort=order, title=None)
    could = (
        alt.Chart(rows)
        .mark_bar(color=GHOST, cornerRadiusEnd=4, height=18)
        .encode(
            x=alt.X("best:Q", title="Points", scale=alt.Scale(domain=[0, 150])),
            y=y,
            tooltip=tooltip,
        )
    )
    earned = (
        alt.Chart(rows)
        .mark_bar(color=BLUE, cornerRadiusEnd=4, height=18)
        .encode(x="points:Q", y=y, tooltip=tooltip)
    )
    rows["label"] = [
        f"{earned:.0f} of {best:.0f}"
        for earned, best in zip(rows["points"], rows["best"], strict=True)
    ]
    labels = (
        alt.Chart(rows)
        .mark_text(align="left", dx=6, color=INK, fontSize=12)
        .encode(x="best:Q", y=y, text="label:N")
    )
    st.altair_chart(chart(could + earned + labels, 300), width="stretch")
    st.caption(
        "Blue bar: points this loan earned. Faint bar: what the best bin of "
        "that feature would have earned."
    )


def lost_sentence(result: dict[str, Any]) -> str:
    worst = sorted(result["features"], key=lambda r: -r["points_lost"])[:3]
    parts = [
        f"{content.LABELS[r['feature']].lower()} ({r['points_lost']:.0f})"
        for r in worst
        if r["points_lost"] > 0.05
    ]
    if not parts:
        return "This loan earned the best bin on every feature."
    return (
        "Most points lost against the best bin: "
        + ", ".join(parts)
        + ". A lender builds reason codes from gaps like these; this scorecard "
        "does not have them yet (see Its limits, number 5)."
    )


def band_chart(band: int) -> None:
    rows = []
    for rates in m["bands"]["rates"]:
        rows.append(
            {
                "band": rates["band"],
                "set": "Test, 2005-2012",
                "rate": rates["test_default_rate"],
            }
        )
        rows.append(
            {"band": rates["band"], "set": "2017", "rate": rates["oot_default_rate"]}
        )
    data = pd.DataFrame(rows)
    color = alt.Color(
        "set:N",
        scale=alt.Scale(domain=["Test, 2005-2012", "2017"], range=[BLUE, AMBER]),
        title=None,
    )
    x = alt.X("band:O", title="Score band (1 = riskiest)", axis=alt.Axis(labelAngle=0))
    yy = alt.Y(
        "rate:Q",
        title="Defaulted within 24 months (log scale)",
        scale=alt.Scale(type="log", domain=[0.0004, 0.2]),
        axis=alt.Axis(format=".2~%", values=LOG_TICKS),
    )
    tip = [
        alt.Tooltip("set:N", title="Loans"),
        alt.Tooltip("band:O", title="Band"),
        alt.Tooltip("rate:Q", title="Default rate", format=".2%"),
    ]
    here = (
        alt.Chart(pd.DataFrame({"band": [band]}))
        .mark_bar(color=P["shade"], width=34)
        .encode(x="band:O")
    )
    lines = alt.Chart(data).mark_line(strokeWidth=2).encode(x=x, y=yy, color=color)
    dots = (
        alt.Chart(data)
        .mark_point(filled=True, size=70, stroke=PANEL, strokeWidth=2, opacity=1)
        .encode(x=x, y=yy, color=color, tooltip=tip)
    )
    st.altair_chart(chart(here + lines + dots, 280), width="stretch")
    st.caption(
        "The shaded column is this loan's band. Same ranking in both years; "
        "2017 sits lower because it was a calm year for the economy."
    )


WHAT_IF = {
    "credit_score": (300, 850, 1),
    "original_ltv": (1, 105, 1),
    "original_dti_ratio": (0, 65, 1),
    "rate_spread": (-1.5, 2.0, 0.01),
}


def what_if(loan: dict[str, Any], result: dict[str, Any]) -> None:
    name = st.selectbox(
        "Change one fact, keep the rest",
        list(WHAT_IF),
        format_func=lambda key: content.LABELS[key],
        key="what_if",
    )
    low, high, step = WHAT_IF[name]
    values = pd.Series(range(round((high - low) / step) + 1)) * step + low
    rows = []
    for value in values:
        trial = score_loan(loan | {name: round(float(value), 2)}, m)
        rows.append({"value": value, "pd": trial["calibrated_pd"]})
    data = pd.DataFrame(rows)
    current = next(r["value"] for r in result["features"] if r["feature"] == name)
    now = pd.DataFrame({"value": [current], "pd": [result["calibrated_pd"]]})
    x = alt.X("value:Q", title=content.LABELS[name], scale=alt.Scale(nice=False))
    yy = alt.Y("pd:Q", title="Calibrated PD", axis=alt.Axis(format=".1%"))
    line = (
        alt.Chart(data)
        .mark_line(color=BLUE, strokeWidth=2, interpolate="step-after")
        .encode(
            x=x,
            y=yy,
            tooltip=[
                alt.Tooltip("value:Q", title=content.LABELS[name]),
                alt.Tooltip("pd:Q", title="Calibrated PD", format=".2%"),
            ],
        )
    )
    dot = (
        alt.Chart(now)
        .mark_point(filled=True, size=140, color=AMBER, stroke=PANEL, opacity=1)
        .encode(x="value:Q", y="pd:Q")
    )
    st.altair_chart(chart(line + dot, 260), width="stretch")
    st.caption(
        "The PD moves in steps, not a smooth curve: a scorecard only changes "
        "when a value crosses into another bin. The amber dot is this loan."
    )


with score_tab:
    left, right = st.columns([5, 7], gap="large")
    with left:
        phone_slot = st.empty()  # filled below: the score card, on phones only
        loan = loan_inputs()
    with right:
        try:
            result = score_loan(loan, m)
        except ScoringStop as stop:
            message = (
                f"Not scored. Stop rule: {stop}. In the model code this stops "
                "the whole batch so someone investigates, rather than scoring "
                "a loan the model was never built for."
            )
            phone_slot.html(f'<div class="stopbox phone-only">{message}</div>')
            st.error(message, icon=":material/block:")
        else:
            phone_slot.html(slip(result, phone=True))
            st.html(slip(result))
            st.markdown(band_sentence(result["band"]))
            for name in result["filled"]:
                fill = m["fills"][name]
                extra = (
                    " Freddie Mac leaves any DTI above 65% blank, so a filled 35 "
                    "can hide a high-debt borrower (see Its limits, number 4)."
                    if name == "original_dti_ratio"
                    else ""
                )
                st.warning(
                    f"{content.LABELS[name]} was not provided, so it was filled "
                    f"with {fill:g}, the middle value of the training loans, the "
                    f"rule for small gaps in the data.{extra}",
                    icon=":material/info:",
                )
            with st.container(border=True, key="card4"):
                st.subheader("Where the points came from")
                points_chart(result)
                st.markdown(lost_sentence(result))
                with st.expander("The numbers behind the chart"):
                    table = pd.DataFrame(result["features"])
                    table["feature"] = table["feature"].map(content.LABELS)
                    table["value"] = table["value"].map(
                        lambda v: f"{v:g}" if isinstance(v, float | int) else str(v)
                    )
                    st.dataframe(
                        table,
                        hide_index=True,
                        width="stretch",
                        column_config={
                            "feature": "Feature",
                            "value": "Value used",
                            "bin": "Bin",
                            "points": st.column_config.NumberColumn(
                                "Points", format="%.2f"
                            ),
                            "points_lost": st.column_config.NumberColumn(
                                "Points lost", format="%.2f"
                            ),
                        },
                    )
                    st.caption(
                        f"Score {result['score']:.4f} = the sum of the points. "
                        f"Raw PD {result['raw_pd']:.6f}, calibrated "
                        f"{result['calibrated_pd']:.6f}."
                    )
            with st.container(border=True, key="card5"):
                st.subheader("How loans in each band did")
                band_chart(result["band"])
            with st.container(border=True, key="card6"):
                st.subheader("What if")
                what_if(loan, result)

# --- Inside the scorecard -----------------------------------------------------------

with inside_tab:
    st.markdown(
        "Eight facts known on the day the loan was made, and nothing from after "
        "it, so the model never sees the future. Each fact is cut into bins on "
        "the 131,366 training loans, and each bin earns points. The score is "
        "the sum."
    )
    name = st.segmented_control(
        "Feature",
        list(content.LABELS),
        format_func=lambda key: content.LABELS[key],
        default="credit_score",
        key="inside_feature",
    )
    name = name or "credit_score"
    feature = next(f for f in m["features"] if f["name"] == name)
    st.markdown(content.FEATURE_NOTES[name])
    bins = pd.DataFrame(feature["bins"])
    bins["order"] = range(len(bins))
    order = list(bins["label"])
    a, b = st.container(border=True, key="card7").columns(2, gap="large")
    with a:
        st.markdown("**Train default rate in each bin**")
        bars = (
            alt.Chart(bins)
            .mark_bar(color=BLUE, cornerRadiusEnd=4)
            .encode(
                x=alt.X("train_default_rate:Q", title=None, axis=alt.Axis(format="%")),
                y=alt.Y("label:N", sort=order, title=None),
                tooltip=[
                    alt.Tooltip("label:N", title="Bin"),
                    alt.Tooltip("train_loans:Q", title="Train loans", format=","),
                    alt.Tooltip(
                        "train_default_rate:Q", title="Default rate", format=".2%"
                    ),
                ],
            )
        )
        st.altair_chart(chart(bars, 40 + 34 * len(bins)), width="stretch")
    with b:
        st.markdown("**Points for each bin**")
        bars = (
            alt.Chart(bins)
            .mark_bar(color=BLUE, cornerRadiusEnd=4)
            .encode(
                x=alt.X("points:Q", title=None),
                y=alt.Y("label:N", sort=order, title=None),
                tooltip=[
                    alt.Tooltip("label:N", title="Bin"),
                    alt.Tooltip("woe:Q", title="WoE", format=".3f"),
                    alt.Tooltip("points:Q", title="Points", format=".2f"),
                ],
            )
        )
        st.altair_chart(chart(bars, 40 + 34 * len(bins)), width="stretch")
    st.caption(
        "Riskier bins earn fewer points. Bins and WoE were fitted on train only; "
        "the same bins are used for every other loan."
    )

    st.subheader("From points to a PD")
    s = m["scaling"]
    st.markdown(
        f"The scale is set so that {s['base_score']} points means good-to-bad "
        f"odds of {s['base_odds']} to 1, and every {s['pdo']} points doubles the "
        "odds. A small adjustment (Platt scaling), fitted on separate validation "
        "loans, then lines the PDs up with the default rates actually seen."
    )
    st.latex(
        r"\text{odds} = 50 \times 2^{(\text{score} - 600)/20}"
        r"\qquad \text{PD} = \frac{1}{1 + \text{odds}}"
    )
    c = m["calibration"]
    st.latex(
        r"\text{calibrated PD} = \frac{1}{1 + e^{-(a + b\,\ln\frac{PD}{1-PD})}}"
        rf"\qquad a = {c['a']:.4f},\; b = {c['b']:.4f}"
    )

    with st.expander(
        f"The whole scorecard: all {sum(len(f['bins']) for f in m['features'])} bins"
    ):
        full = pd.DataFrame(
            [
                {
                    "Feature": content.LABELS[f["name"]],
                    "Bin": b_["label"],
                    "Train loans": b_["train_loans"],
                    "Train default rate": b_["train_default_rate"],
                    "WoE": b_["woe"],
                    "Points": b_["points"],
                }
                for f in m["features"]
                for b_ in f["bins"]
            ]
        )
        st.dataframe(
            full,
            hide_index=True,
            width="stretch",
            column_config={
                "Train default rate": st.column_config.NumberColumn(format="percent"),
                "WoE": st.column_config.NumberColumn(format="%.3f"),
                "Points": st.column_config.NumberColumn(format="%.2f"),
            },
        )
        st.download_button(
            "Download the scorecard (CSV)",
            full.to_csv(index=False),
            file_name="pd_scorecard_v1_points.csv",
            mime="text/csv",
        )

# --- How well it works --------------------------------------------------------------

with grade_tab:
    st.markdown(
        "Two questions: does it put risky loans below safe ones (ranking), and "
        "are its PDs the right size (calibration)? Test and 2017 were read once, "
        "only to grade the frozen model."
    )
    grades = results("s12_discrimination.csv").set_index("set")
    names = {
        "train": "Train",
        "validation": "Validation",
        "test": "Test",
        "oot": "2017",
    }
    for col, (key, label) in zip(st.columns(4), names.items(), strict=True):
        row = grades.loc[key]
        col.metric(
            f"Gini, {label}",
            f"{row['gini']:.2f}",
            border=True,
            help=f"AUC {row['auc']:.3f}, KS {row['ks'] * 100:.1f}%, "
            f"{int(row['loans']):,} loans.",
        )
    st.caption(
        "Gini 0.68 on test is close to train's 0.69, so the model is not "
        "overfitted. 2017 ranks less well (0.60): a different, calmer year."
    )

    st.subheader("Predicted against actual, by score band")
    bands = results("s13_calibration_bands.csv")
    bands = bands[
        (bands["pd_kind"] == "calibrated") & bands["set"].isin(["test", "oot"])
    ]
    bands = bands.assign(
        loans=bands["set"].map({"test": "Test, 2005-2012", "oot": "2017"})
    )
    color = alt.Color(
        "loans:N",
        scale=alt.Scale(domain=["Test, 2005-2012", "2017"], range=[BLUE, AMBER]),
        title=None,
    )
    log = alt.Scale(type="log", domain=[0.0004, 0.2])
    diagonal = (
        alt.Chart(pd.DataFrame({"v": [0.0004, 0.2]}))
        .mark_line(color=P["diag"], strokeDash=[4, 4], strokeWidth=1.5)
        .encode(x=alt.X("v:Q", scale=log), y=alt.Y("v:Q", scale=log))
        .transform_filter("datum.v > 0")
    )
    points = (
        alt.Chart(bands)
        .mark_point(filled=True, size=80, stroke=PANEL, strokeWidth=2, opacity=1)
        .encode(
            x=alt.X(
                "avg_pd:Q",
                scale=log,
                title="Average calibrated PD (log scale)",
                axis=alt.Axis(format=".2~%", values=LOG_TICKS),
            ),
            y=alt.Y(
                "actual_rate:Q",
                scale=log,
                title="Actual default rate (log scale)",
                axis=alt.Axis(format=".2~%", values=LOG_TICKS),
            ),
            color=color,
            tooltip=[
                alt.Tooltip("loans:N", title="Loans"),
                alt.Tooltip("band:O", title="Band"),
                alt.Tooltip("avg_pd:Q", title="Predicted", format=".2%"),
                alt.Tooltip("actual_rate:Q", title="Actual", format=".2%"),
            ],
        )
    )
    a, b = st.container(border=True, key="card8").columns([3, 2], gap="large")
    with a:
        st.altair_chart(chart(diagonal + points, 340), width="stretch")
    with b:
        overall = results("s13_calibration.csv").set_index("set")
        test, later = overall.loc["test"], overall.loc["oot"]
        st.markdown(
            f"On the dashed line, predicted equals actual.\n\n"
            f"**Test (2005-2012):** {pct(test['calibrated_avg_pd'])} predicted "
            f"against {pct(test['actual_rate'])} actual, and no band further off "
            "than chance would put it.\n\n"
            f"**2017:** {pct(later['calibrated_avg_pd'])} predicted against "
            f"{pct(later['actual_rate'])} actual, "
            f"{later['calibrated_avg_pd'] / later['actual_rate']:.1f} times too "
            "high. The order still holds; the level moved with the economy. The "
            "level was kept at 2005-2012 on purpose and the gap reported. 2017 "
            "was kept aside as an untouched check, so the model was not re-tuned "
            "to it."
        )

# --- The data -----------------------------------------------------------------------

with data_tab:
    st.markdown(
        "Freddie Mac's Single-Family Loan-Level sample (Release 47): 299,999 "
        "loans and 19,859,812 monthly payment records from six vintages, loaded "
        "into a PostgreSQL star schema with data-quality rules and a checksum on "
        "every raw file. FRED supplied the market rates."
    )
    a, b = st.container(border=True, key="card9").columns(2, gap="large")
    with a:
        st.markdown("**Defaulted within 24 months, by year the loan was made**")
        vintages = pd.DataFrame(
            {
                "year": list(content.VINTAGE_DEFAULT_RATES),
                "rate": list(content.VINTAGE_DEFAULT_RATES.values()),
            }
        )
        bars = (
            alt.Chart(vintages)
            .mark_bar(color=BLUE, cornerRadiusEnd=4, width=38)
            .encode(
                x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("rate:Q", title=None, axis=alt.Axis(format=".0%")),
                tooltip=[
                    alt.Tooltip("year:O", title="Vintage"),
                    alt.Tooltip("rate:Q", title="Default rate", format=".1%"),
                ],
            )
        )
        text = bars.mark_text(dy=-8, color=INK, fontSize=12).encode(
            text=alt.Text("rate:Q", format=".1%")
        )
        st.altair_chart(chart(bars + text, 280), width="stretch")
        st.caption(
            "2007 loans met the crash head on. The six years were picked to "
            "cover boom, crisis, tightening and calm. All sample loans, before "
            "any were left out."
        )
    with b:
        st.markdown("**30-year market rate, monthly average (FRED)**")
        rates = market_rates().assign(month=lambda d: pd.to_datetime(d["month"]))
        line = (
            alt.Chart(rates)
            .mark_line(color=BLUE, strokeWidth=2)
            .encode(
                x=alt.X("month:T", title=None),
                y=alt.Y("rate_30:Q", title=None, scale=alt.Scale(zero=False)),
                tooltip=[
                    alt.Tooltip("month:T", title="Month", format="%b %Y"),
                    alt.Tooltip("rate_30:Q", title="30-year rate", format=".2f"),
                ],
            )
        )
        st.altair_chart(chart(line, 280), width="stretch")
        st.caption(
            "Each loan's rate spread is its own rate minus this line (or the "
            "15-year line for short loans) in the month its rate was locked."
        )
    st.subheader("How the loans were split")
    split = pd.DataFrame(
        content.SPLIT,
        columns=["Set", "Loans from", "Loans", "Default rate", "Used for"],
    )
    st.dataframe(
        split,
        hide_index=True,
        width="stretch",
        column_config={
            "Loans": st.column_config.NumberColumn(format="localized"),
            "Default rate": st.column_config.NumberColumn(format="percent"),
        },
    )
    st.caption(
        "265,433 loans are in the model. Left out: loans not seen from their first "
        "payment, so their early months are unknown, and HARP refinances, a "
        "government programme for borrowers owing more than their home was "
        "worth, which Freddie Mac publishes without a DTI."
    )

# --- Its limits ---------------------------------------------------------------------

with limits_tab:
    st.markdown(
        "Written as an outside model risk reviewer would see it. The "
        "weaknesses are recorded, not fixed; the model is unchanged. This is "
        "the builder's own review, not an independent validation."
    )
    for row in range(0, len(content.LIMITS), 2):  # rows of two keep 1-6 in order
        columns = st.columns(2, gap="medium")
        for column, number in zip(columns, (row + 1, row + 2), strict=True):
            title, problem, need = content.LIMITS[number - 1]
            column.html(f"""
<div class="limit"><h4><span class="n">{number}</span>{title}</h4>
<p>{problem}</p><p class="need">Needed: {need}</p></div>
""")

st.divider()
st.markdown(
    f'<p class="note">This page scores with an exact copy of the frozen model, '
    f"and an automatic test checks on every code change that the two give "
    f"identical scores. Data: Freddie Mac Single-Family Loan-Level Dataset "
    f"(sample files, Release 47) and FRED. A demo of a portfolio model: no "
    f"monitoring, no reason codes, not for lending decisions. Built by Kunal Yadav. "
    f'<a href="{content.REPO_URL}">GitHub</a>, '
    f'<a href="{content.LINKEDIN_URL}">LinkedIn</a>.</p>',
    unsafe_allow_html=True,
)
