import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="France Top 50 | Music Intelligence",
    page_icon="🎧",
    layout="wide",
)

# ---------- Theme ----------
st.markdown(
    """
    <style>
        .stApp { background: #0b0f12; color: #f4f7f8; }
        [data-testid="stMetric"] {
            background: #151c20;
            border: 1px solid #263238;
            padding: 16px;
            border-radius: 12px;
        }
        h1, h2, h3 { color: #f4f7f8; }
        div[data-testid="stSidebar"] { background: #11181c; }
        .subtitle { color: #aab7bd; margin-top: -12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Data ----------
@st.cache_data
def load_data():
    csv_path = Path(__file__).with_name("France_Top_50_Cleaned.csv")
    data = pd.read_csv(csv_path)

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["position"] = pd.to_numeric(data["position"], errors="coerce")
    data["popularity"] = pd.to_numeric(data["popularity"], errors="coerce")
    data["duration_min"] = pd.to_numeric(data["duration_min"], errors="coerce")
    data["total_tracks"] = pd.to_numeric(data["total_tracks"], errors="coerce")

    # Convert boolean values safely, including CSV strings if present.
    if data["is_explicit"].dtype != bool:
        data["is_explicit"] = (
            data["is_explicit"].astype(str).str.strip().str.lower()
            .map({"true": True, "false": False, "1": True, "0": False})
        )

    data["Content Type"] = data["is_explicit"].map(
        {True: "Explicit", False: "Clean"}
    )
    data["album_type"] = data["album_type"].astype(str).str.title()
    data = data.dropna(subset=["date", "position", "popularity"])
    return data


try:
    df = load_data()
except FileNotFoundError:
    st.error(
        "Dataset not found. Keep app.py and France_Top_50_Cleaned.csv "
        "in the same GitHub folder."
    )
    st.stop()

# ---------- Header ----------
st.title("🎧 France Top 50 — Music Intelligence")
st.markdown(
    '<p class="subtitle">Audience sensitivity, content compliance & format preference analysis</p>',
    unsafe_allow_html=True,
)

# ---------- Sidebar filters ----------
st.sidebar.header("Dashboard Filters")
min_date = df["date"].min().date()
max_date = df["date"].max().date()
date_range = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

content_options = ["Clean", "Explicit"]
selected_content = st.sidebar.multiselect(
    "Content type",
    options=content_options,
    default=content_options,
)
album_options = sorted(df["album_type"].dropna().unique().tolist())
selected_album = st.sidebar.multiselect(
    "Album format",
    options=album_options,
    default=album_options,
)
top_n = st.sidebar.slider("Top artist list size", min_value=5, max_value=15, value=10)

filtered = df[
    (df["date"].dt.date >= start_date)
    & (df["date"].dt.date <= end_date)
    & (df["Content Type"].isin(selected_content))
    & (df["album_type"].isin(selected_album))
].copy()

if filtered.empty:
    st.warning("No records match the selected filters. Please widen the filters.")
    st.stop()

# ---------- KPI cards ----------
total_entries = len(filtered)
unique_artists = filtered["artist"].nunique()
avg_popularity = filtered["popularity"].mean()
explicit_share = filtered["is_explicit"].mean() * 100

k1, k2, k3, k4 = st.columns(4)
k1.metric("Chart Entries", f"{total_entries:,}")
k2.metric("Unique Artists", f"{unique_artists:,}")
k3.metric("Average Popularity", f"{avg_popularity:.1f}/100")
k4.metric("Explicit Share", f"{explicit_share:.1f}%")

st.caption(
    f"Showing {start_date:%d %b %Y} to {end_date:%d %b %Y} · "
    f"{len(filtered):,} chart entries after filters"
)

# ---------- Row 1 ----------
left, right = st.columns(2)

with left:
    st.subheader("Popularity Trend Over Time")
    trend = (
        filtered.groupby("date", as_index=False)["popularity"]
        .mean()
        .sort_values("date")
    )
    fig = px.line(
        trend, x="date", y="popularity",
        labels={"date": "Date", "popularity": "Average popularity"},
        markers=False,
    )
    fig.update_traces(line=dict(width=2.5, color="#20c997"))
    fig.update_layout(
        template="plotly_dark", height=360,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Clean vs Explicit Content")
    content_summary = (
        filtered.groupby("Content Type", as_index=False)
        .agg(Entries=("song", "size"), Avg_Popularity=("popularity", "mean"))
    )
    fig = px.bar(
        content_summary, x="Content Type", y="Entries",
        color="Content Type",
        color_discrete_map={"Clean": "#20c997", "Explicit": "#ff6b6b"},
        text="Entries",
        hover_data={"Avg_Popularity": ":.1f"},
        labels={"Entries": "Chart entries"},
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        template="plotly_dark", height=360, showlegend=False,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Row 2 ----------
left, right = st.columns(2)

with left:
    st.subheader("Album Format Distribution")
    format_summary = (
        filtered.groupby("album_type", as_index=False)
        .size()
        .rename(columns={"size": "Entries"})
    )
    fig = px.pie(
        format_summary, names="album_type", values="Entries",
        hole=0.58,
        color_discrete_sequence=["#20c997", "#3b82f6", "#f59e0b"],
    )
    fig.update_layout(
        template="plotly_dark", height=360,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        legend_title_text="Album format",
    )
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Song Duration Distribution")
    duration_data = filtered.dropna(subset=["duration_min"])
    duration_summary = (
        duration_data.groupby("duration_group", as_index=False)
        .size()
        .rename(columns={"size": "Entries"})
        .sort_values("Entries", ascending=False)
    )
    fig = px.bar(
        duration_summary, x="duration_group", y="Entries",
        color="Entries",
        color_continuous_scale=["#155e52", "#20c997"],
        labels={"duration_group": "Duration group", "Entries": "Chart entries"},
    )
    fig.update_layout(
        template="plotly_dark", height=360, coloraxis_showscale=False,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Row 3 ----------
left, right = st.columns(2)

with left:
    st.subheader("Top 10 Content Profile")
    top10 = filtered[filtered["position"] <= 10]
    if top10.empty:
        st.info("No Top 10 records in the selected filters.")
    else:
        top10_summary = (
            top10.groupby("Content Type", as_index=False)
            .size()
            .rename(columns={"size": "Entries"})
        )
        fig = px.bar(
            top10_summary, x="Content Type", y="Entries",
            color="Content Type",
            color_discrete_map={"Clean": "#20c997", "Explicit": "#ff6b6b"},
            text="Entries",
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(
            template="plotly_dark", height=330, showlegend=False,
            margin=dict(l=10, r=10, t=20, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader(f"Top {top_n} Artists by Chart Entries")
    artist_summary = (
        filtered.groupby("artist", as_index=False)
        .agg(Chart_Entries=("song", "size"), Avg_Popularity=("popularity", "mean"))
        .sort_values(["Chart_Entries", "Avg_Popularity"], ascending=[False, False])
        .head(top_n)
        .sort_values("Chart_Entries")
    )
    fig = px.bar(
        artist_summary, x="Chart_Entries", y="artist",
        orientation="h",
        color="Avg_Popularity",
        color_continuous_scale=["#155e52", "#20c997"],
        labels={"artist": "Artist", "Chart_Entries": "Chart entries"},
        hover_data={"Avg_Popularity": ":.1f"},
    )
    fig.update_layout(
        template="plotly_dark", height=330,
        coloraxis_colorbar_title="Avg. popularity",
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------- Data explorer ----------
with st.expander("Explore filtered chart records"):
    display_columns = [
        "date", "position", "song", "artist", "popularity",
        "Content Type", "album_type", "duration_min", "total_tracks"
    ]
    st.dataframe(
        filtered[display_columns].sort_values(["date", "position"], ascending=[False, True]),
        use_container_width=True,
        hide_index=True,
    )
    csv_download = filtered[display_columns].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered data (CSV)",
        data=csv_download,
        file_name="france_top_50_filtered.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption(
    "Data source: France Top 50 cleaned dataset · "
    "This dashboard describes observed chart patterns and does not establish causation."
)
