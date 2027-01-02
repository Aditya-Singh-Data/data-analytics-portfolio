import base64
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE = Path(__file__).parent
GREEN, DARK, PEACH, RED, BLUE = "#00F58C", "#087F55", "#F4A58A", "#FF5252", "#00B4FF"
TIERS = ["Rank 26-50", "Rank 11-25", "Top 10"]

st.set_page_config(page_title="France Top 50 Music Intelligence", layout="wide")
st.markdown("""<style>
.stApp, header[data-testid="stHeader"] {background:#000;color:#fff}
.block-container {padding:2.5rem 1rem 1rem;max-width:100%}
section[data-testid="stSidebar"] {background:#000;border-right:2px solid #00F58C;box-shadow:0 0 14px #00F58C}
section[data-testid="stSidebar"] *, label p {color:#fff}
div[data-baseweb="select"] > div, input {background:#06150e!important;color:#fff!important}
.stButton button {width:100%;border:2px solid #00F58C;background:#000}
.stButton button[kind="primary"] {background:#2BFF7A}
.stButton button[kind="primary"] p {color:#000}
[class*="st-key-card"], .kpi, .banner {border:2px solid #00F58C!important;border-radius:14px;
 box-shadow:0 0 12px #00F58C99, inset 0 0 10px #00F58C55;background:#000}
[class*="st-key-card"] {padding:10px}
.kpi {text-align:center;padding:10px 4px;min-height:100px}
.kpi small {font-weight:700;color:#fff}.kpi div {font-size:2rem;font-weight:800;color:#00F58C}
.banner {padding:14px 24px;min-height:130px;background-size:cover;background-position:center}
.banner h1 {margin:0;padding:0;color:#fff}.banner h1 span {color:#00F58C}.banner p {letter-spacing:6px;margin:0}
.ct {border-bottom:1px solid #00F58C;padding-bottom:4px}.ct b {display:block}.ct small {color:#999}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load_data(path):
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["content"] = df["is_explicit"].map({True: "Explicit", False: "Clean"})
    df["tier"] = pd.cut(df["position"], [0, 10, 25, 50], labels=TIERS[::-1]).astype(str)
    df["length"] = pd.cut(df["duration_min"], [0, 2, 3, 4, 5, float("inf")], right=False,
                          labels=["0–2 min", "2–3 min", "3–4 min", "4–5 min", "5+ min"])
    return df


def asset(name):
    p = BASE / "assets" / name
    return p if p.exists() else None


path = BASE / "France_Top_50_Cleaned.csv"
if not path.exists():
    st.error("France_Top_50_Cleaned.csv was not found. Put it in the same folder as app.py.")
    st.stop()
data = load_data(path)

st.session_state.setdefault("page", "Home")
with st.sidebar:
    for name in ("logo.png", "artist.png"):
        if asset(name):
            st.image(str(asset(name)))
    tier = st.selectbox("Rank Tier", ["All"] + TIERS[::-1])
    content = st.selectbox("Content Type", ["All", "Clean", "Explicit"])
    album = st.selectbox("Album Type", ["All"] + sorted(data["album_type"].unique()))
    for label, page in (("Home", "Home"), ("Next Page", "Page 2")):
        st.button(label, on_click=lambda p=page: st.session_state.update(page=p),
                  type="primary" if st.session_state.page == page else "secondary")

left, right = st.columns([3, 1])
bg = ""
if asset("banner.png"):
    code = base64.b64encode(asset("banner.png").read_bytes()).decode()
    bg = f"style=\"background-image:url('data:image/png;base64,{code}')\""
left.markdown(f'<div class="banner" {bg}><h1>FRANCE <span>TOP 50</span></h1>'
              '<p>MUSIC INTELLIGENCE</p></div>', unsafe_allow_html=True)
with right:
    query = st.text_input("Search", placeholder="Search for songs, artists...", label_visibility="collapsed")
    lo, hi = data["date"].min().date(), data["date"].max().date()
    start, end = st.slider("Date range", lo, hi, (lo, hi), format="DD/MM/YY")

df = data[data["date"].dt.date.between(start, end)]
for column, value in (("tier", tier), ("content", content), ("album_type", album)):
    if value != "All":
        df = df[df[column] == value]
if query:
    found = (df["song"].str.contains(query, case=False, regex=False, na=False)
             | df["artist"].str.contains(query, case=False, regex=False, na=False))
    df = df[found]
if df.empty:
    st.warning("No chart entries match these filters. Widen the date range or clear the search.")
    st.stop()


def card(column, key, title, sub, fig, height=300):
    fig.update_layout(template="plotly_dark", paper_bgcolor="#000", plot_bgcolor="#000", height=height,
                      margin=dict(l=10, r=10, t=30, b=10), font_color=GREEN, legend_title_text="",
                      legend=dict(orientation="h", y=1.12))
    fig.update_yaxes(gridcolor="#333", griddash="dash")
    with column.container(border=True, key=f"card_{key}"):
        st.markdown(f'<div class="ct"><b>{title}</b><small>{sub}</small></div>', unsafe_allow_html=True)
        st.plotly_chart(fig, theme=None, key=f"plot_{key}")


if st.session_state.page == "Home":
    albums = (df["album_type"] == "album").sum()
    kpis = [
        ("♫ TOTAL CHART ENTRIES", f"{len(df)/1000:.2f}K" if len(df) >= 1000 else str(len(df))),
        ("% SINGLE / ALBUM RATIO", f"{(df['album_type'] == 'single').sum()/albums:.2f}" if albums else "N/A"),
        ("👥 UNIQUE ARTISTS", f"{df['artist'].nunique():,}"),
        ("☆ AVG. POPULARITY", f"{df['popularity'].mean():.2f}"),
        ("◷ AVG. SONG DURATION", f"{df['duration_min'].mean():.2f} min"),
        ("🅴 Explicit Content Share", f"{df['is_explicit'].mean():.2%}"),
    ]
    for col, (label, value) in zip(st.columns(6), kpis):
        col.markdown(f'<div class="kpi"><small>{label}</small><div>{value}</div></div>', unsafe_allow_html=True)

    a, b = st.columns([2, 1])
    trend = df.groupby(df["date"].dt.to_period("M"))["popularity"].mean()
    fig = go.Figure(go.Scatter(x=trend.index.to_timestamp(), y=trend.values, mode="lines+markers",
                               fill="tozeroy", fillcolor="rgba(0,245,140,.18)", line_color=GREEN))
    fig.update_layout(xaxis_title="Month", yaxis_title="Average popularity")
    fig.update_yaxes(range=[2 * int(trend.min() // 2), trend.max() + 1])
    card(a, "trend", "AVERAGE POPULARITY TREND", "Monthly average song popularity", fig)

    pop = df.groupby("content")["popularity"].mean().reset_index()
    fig = px.bar(pop, x="content", y="popularity", color="content", text_auto=".2f",
                 color_discrete_map={"Clean": GREEN, "Explicit": DARK},
                 labels={"content": "Content type", "popularity": "Average popularity"})
    fig.update_layout(showlegend=False, barcornerradius=18)
    fig.update_yaxes(range=[0, 105])
    card(b, "explicit", "EXPLICIT VS CLEAN", "Average popularity by content type", fig)

    a, b = st.columns([2, 1])
    top = df["artist"].value_counts().head(5).rename_axis("artist").reset_index(name="entries")
    fig = px.bar(top, x="entries", y="artist", orientation="h", color_discrete_sequence=["#22C55E"],
                 labels={"entries": "Chart appearances", "artist": "Artist"})
    fig.update_yaxes(autorange="reversed")
    card(a, "artists", "Top 5 Artists", "Most featured artists by chart appearances", fig, 260)

    fmt = df["album_type"].value_counts().rename_axis("type").reset_index(name="entries")
    fig = px.pie(fmt, names="type", values="entries", hole=.7, color="type",
                 color_discrete_map={"album": GREEN, "single": "#234236", "compilation": PEACH})
    fig.update_traces(textinfo="value+percent", textposition="outside")
    card(b, "format", "Release Format Distribution", "Singles, albums and compilations", fig, 260)
else:
    a, b, c = st.columns(3)
    counts = df["length"].value_counts().rename_axis("length").reset_index(name="entries")
    counts = counts[counts["entries"] > 0]
    fig = px.bar(counts, x="length", y="entries", color_discrete_sequence=[GREEN],
                 category_orders={"length": counts["length"].astype(str).tolist()},
                 labels={"length": "Duration", "entries": "Chart entries"})
    fig.update_layout(barcornerradius=10)
    card(a, "duration", "Song Duration Distribution", "Songs across duration ranges", fig)

    colours = {"album": GREEN, "compilation": DARK, "single": PEACH}
    points = df[["duration_min", "popularity", "album_type"]].dropna().drop_duplicates()
    fig = px.scatter(points, x="duration_min", y="popularity", color="album_type", color_discrete_map=colours,
                     labels={"duration_min": "Song duration (minutes)", "popularity": "Popularity score"})
    card(b, "scatter", "Song Duration vs Popularity", "Track length and popularity score", fig)

    sizes = df[df["album_type"] == "album"]["total_tracks"].value_counts().sort_index()
    fig = go.Figure(go.Bar(x=sizes.index.astype(str), y=sizes.values, marker_color=GREEN))
    fig.update_layout(xaxis=dict(title="Tracks on album", type="category", range=[-.5, 18.5]),
                      yaxis_title="Chart entries", dragmode="pan")
    card(c, "size", "Album Size Distribution", "Album entries by track count (drag to see more)", fig)

    def tier_chart(column, key, title, sub, field, colour_map):
        share = (pd.crosstab(df["tier"], df[field], normalize="index") * 100).reset_index()
        long = share.melt("tier", var_name=field, value_name="share")
        fig = px.bar(long, x="tier", y="share", color=field, color_discrete_map=colour_map,
                     category_orders={"tier": TIERS, field: list(colour_map)},
                     labels={"tier": "Rank tier", "share": "Share (%)"})
        card(column, key, title, sub, fig)

    a, b, c = st.columns(3)
    tier_chart(a, "compliance", "Content Compliance Across Rank Tiers", "Clean vs explicit share",
               "content", {"Clean": "#00E676", "Explicit": RED})
    songs = df.groupby(["song", "artist", "album_type"], as_index=False)[["total_tracks", "popularity"]].mean()
    fig = px.scatter(songs, x="total_tracks", y="popularity", color="album_type", hover_name="song",
                     color_discrete_map={"album": GREEN, "compilation": PEACH, "single": BLUE},
                     labels={"total_tracks": "Average of total_tracks", "popularity": "Average of popularity"})
    card(b, "albumpop", "Album Size vs Track Popularity", "Track count and popularity", fig)
    tier_chart(c, "tierformat", "Release Format by Rank Tier", "Single vs album share",
               "album_type", {"album": "#00E676", "compilation": PEACH, "single": BLUE})
