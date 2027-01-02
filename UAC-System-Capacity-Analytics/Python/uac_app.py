from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

BASE = Path(__file__).parent
NAVY, BLUE, TEAL, ORANGE = "#003A70", "#1673D1", "#12A99A", "#F28C28"
COLS = {
    "Date": "date",
    "Children apprehended and placed in CBP custody*": "apprehended",
    "Children in CBP custody": "cbp",
    "Children transferred out of CBP custody": "transfers",
    "Children in HHS Care": "hhs",
    "Children discharged from HHS Care": "discharges",
}

st.set_page_config(page_title="System Capacity & Care Load Analytics", layout="wide")
st.markdown("""<style>
.stApp, header[data-testid="stHeader"] {background:#F4F6F9;color:#0B2545}
.block-container {padding:2.5rem 1rem 1rem;max-width:100%}
section[data-testid="stSidebar"] {background:#fff}
section[data-testid="stSidebar"] *, label p {color:#0B2545}
.hero {background:#003A70;color:#fff;padding:12px 24px;display:flex;justify-content:space-between;align-items:center}
.hero h1 {color:#fff;font-size:1.9rem;line-height:1.25;margin:0;padding:0}
.hero p {margin:6px 0 0;border:solid #fff;border-width:0 1px 1px;padding:0 8px;font-weight:600}
.tag {display:inline-block;background:#0A5A9C;color:#fff;border-radius:8px;padding:6px 18px;font-weight:700;margin:8px 0}
[class*="st-key-card"] {background:#fff;border-radius:4px;box-shadow:0 2px 6px #0003;padding:10px}
.kpi {background:#fff;box-shadow:0 2px 6px #0003;border-top:6px solid;text-align:center;padding:12px 4px;margin-bottom:12px}
.kpi small {color:#333;font-weight:600}.kpi div {color:#005A9E;font-size:2rem;font-weight:800}
.ct b {display:block;color:#0B2545}.ct small {color:#666}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_data(path):
    df = pd.read_csv(path)
    missing = set(COLS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    df = df[list(COLS)].rename(columns=COLS)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in df.columns[1:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.dropna(subset=["date"]).sort_values("date")


try:
    data = load_data(BASE / "UAC_Cleaned_Data.csv")
except (FileNotFoundError, ValueError) as error:
    st.error(f"Could not load UAC_Cleaned_Data.csv from the app folder. {error}")
    st.stop()

with st.sidebar:
    page = st.radio("Navigation", ["System Overview", "System Flow & Relationships"])
    lo, hi = data["date"].min().date(), data["date"].max().date()
    start, end = st.slider("Date range", lo, hi, (lo, hi), format="MMM YYYY")

df = data[data["date"].dt.date.between(start, end)]
if df.empty:
    st.warning("No records in this period. Choose a wider date range.")
    st.stop()
monthly = df.set_index("date").resample("MS").mean()

logo, icons = BASE / "assets" / "hhs.png", BASE / "assets" / "right.png"
head = st.columns([1, 7, 2]) if logo.exists() or icons.exists() else [None, st.container(), None]
if head[0] is not None and logo.exists():
    head[0].image(str(logo))
head[1].markdown('<div class="hero"><div><h1>System Capacity &amp; Care Load Analytics<br>for Unaccompanied Children</h1>'
                 '<p>U.S. HHS Unaccompanied Children Program | 2023 – 2025</p></div></div>', unsafe_allow_html=True)
if head[2] is not None and icons.exists():
    head[2].image(str(icons))
number = 1 if page == "System Overview" else 2
st.markdown(f'<span class="tag">Page {number} &nbsp;|&nbsp; {page}</span> &nbsp; 📅 '
            f'{df["date"].min():%b %Y} - {df["date"].max():%b %Y}', unsafe_allow_html=True)


def card(area, key, title, sub, fig, height=250):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=10, b=10),
                      font_color="#333", legend=dict(orientation="h", y=-.2))
    with area.container(key=f"card_{key}"):
        st.markdown(f'<div class="ct"><b>{title}</b><small>{sub}</small></div>', unsafe_allow_html=True)
        st.plotly_chart(fig, theme=None, key=f"plot_{key}")


def lines(series, y_title):
    fig = go.Figure()
    for column, name, colour in series:
        fig.add_scatter(x=monthly.index, y=monthly[column], name=name, mode="lines+markers",
                        line=dict(color=colour, shape="spline", smoothing=.5))
    fig.update_layout(xaxis_title="Month", yaxis_title=y_title, showlegend=len(series) > 1)
    return fig


def kpi(area, label, column, colour, fmt=".2f"):
    value = format(df[column].mean(), fmt)
    area.markdown(f'<div class="kpi" style="border-color:{colour}"><small>{label}</small>'
                  f'<div>{value}</div></div>', unsafe_allow_html=True)


if number == 1:
    left, right = st.columns(2)
    a, b = right.columns(2)
    kpi(a, "🤲 AVG HHS CARE LOAD", "hhs", NAVY, ",.0f")
    kpi(b, "🏛 AVG CBP CUSTODY", "cbp", BLUE)
    a, b, c = right.columns(3)
    kpi(a, "👤 AVG APPREHENSIONS", "apprehended", TEAL)
    kpi(b, "⇄ AVG TRANSFERS", "transfers", NAVY)
    kpi(c, "📘 AVG DISCHARGES", "discharges", TEAL)
    card(left, "hhs", "Monthly HHS Care Load", "Average children receiving HHS care over time",
         lines([("hhs", "HHS care", BLUE)], "Children"))
    card(left, "cbp", "Monthly CBP Custody", "Average children in CBP custody over time",
         lines([("cbp", "CBP custody", NAVY)], "Children"))
    card(right, "app", "Monthly Children Apprehended", "Average monthly apprehensions over time",
         lines([("apprehended", "Apprehended", TEAL)], "Children"), 280)
else:
    card(st, "flow", "Monthly Transfers vs HHS Discharges", "Average monthly transfers compared with HHS discharges",
         lines([("transfers", "Avg Transfers", BLUE), ("discharges", "Avg HHS Discharges", TEAL)], "Children"), 270)
    a, b = st.columns(2)
    card(a, "appt", "Monthly Apprehensions vs Transfers", "Average apprehensions compared with transfers over time",
         lines([("apprehended", "Avg Apprehensions", BLUE), ("transfers", "Avg Transfers", ORANGE)], "Children"))
    fig = go.Figure(go.Scatter(x=monthly["cbp"], y=monthly["hhs"], mode="markers", marker_color=BLUE,
                               text=monthly.index.strftime("%b %Y"),
                               hovertemplate="%{text}<br>CBP %{x:.0f}<br>HHS %{y:,.0f}<extra></extra>"))
    fig.update_layout(xaxis_title="Avg CBP Custody", yaxis_title="Avg HHS Care Load")
    card(b, "rel", "CBP Custody vs HHS Care", "Relationship between average CBP custody and HHS care load", fig)
