import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

st.set_page_config(page_title="France Top 50 | Music Intelligence", page_icon="🎧", layout="wide")

BG = "#020806"
PANEL = "#030b08"
GREEN = "#00e58b"
NEON = "#00ff70"
MINT = "#00c995"
RED = "#ff555d"
TEXT = "#eafff4"
MUTED = "#8ca69a"
COLORS = {"album": "#00d98b", "single": "#00a9ed", "compilation": "#e8a18f"}

st.markdown(f"""
<style>
.stApp {{background: radial-gradient(ellipse at 50% 0%, #06351e 0%, {BG} 55%); color:{TEXT};}}
.block-container {{padding-top:1.1rem; padding-bottom:1.5rem; max-width:1600px;}}
[data-testid="stSidebar"] {{background:#020a06; border-right:1px solid #00d978;}}
[data-testid="stMetric"] {{background:#020805; border:1px solid #00f078; border-radius:12px; padding:13px 15px; box-shadow:0 0 10px #00d96a, inset 0 0 8px #004d28;}}
[data-testid="stMetricLabel"] {{color:#d9ffea !important; font-weight:700;}}
[data-testid="stMetricValue"] {{color:#00f59a !important; font-size:2rem;}}
h1,h2,h3 {{color:#f2fff8 !important;}}
div[data-testid="stPlotlyChart"] {{background:#010503; border:1px solid #00e875; border-radius:9px; padding:5px; box-shadow:0 0 9px #00b957;}}
.stSelectbox label, .stMultiSelect label, .stDateInput label {{color:#d9ffea !important;}}
.headerbox {{border:2px solid #00f078; border-radius:12px; padding:15px 22px; box-shadow:0 0 12px #00f078; background:linear-gradient(100deg,#03180c,#001009); margin-bottom:15px;}}
.headerbox h1 {{font-size:2.5rem; margin:0; letter-spacing:1px;}}
.headerbox p {{color:#b7d7c5; letter-spacing:5px; margin:0;}}
.section-sub {{color:#8ca69a; font-size:0.82rem; margin-top:-10px; margin-bottom:5px;}}
hr {{border-color:#00a85d;}}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    path = Path(__file__).with_name("France_Top_50_Cleaned.csv")
    x = pd.read_csv(path)
    x["date"] = pd.to_datetime(x["date"], errors="coerce")
    for c in ["position","popularity","duration_min","total_tracks"]:
        x[c] = pd.to_numeric(x[c], errors="coerce")
    x["album_type"] = x["album_type"].astype(str).str.lower().str.strip()
    if x["is_explicit"].dtype != bool:
        x["is_explicit"] = x["is_explicit"].astype(str).str.lower().map({"true":True,"false":False,"1":True,"0":False})
    x["content_type"] = x["is_explicit"].map({True:"Explicit",False:"Clean"})
    x["rank_tier"] = pd.cut(x["position"], [0,10,25,50], labels=["Top 10","Rank 11-25","Rank 26-50"], include_lowest=True)
    x["duration_band"] = pd.cut(x["duration_min"], [0,2,3,4,5,np.inf], labels=["0–2 min","2–3 min","3–4 min","4–5 min","5+ min"], right=False)
    return x.dropna(subset=["date","position","popularity"])

try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load the dataset: {e}")
    st.stop()

st.markdown('<div class="headerbox"><h1>FRANCE <span style="color:#00e58b">TOP 50</span></h1><p>M U S I C&nbsp;&nbsp; I N T E L L I G E N C E</p></div>', unsafe_allow_html=True)

st.sidebar.markdown("## 🎧 MUSIC INTELLIGENCE")
page = st.sidebar.radio("Dashboard page", ["Home","Page 2 — Deep Dive"], label_visibility="collapsed")
date_min, date_max = df.date.min().date(), df.date.max().date()
dates = st.sidebar.date_input("Chart date range", value=(date_min,date_max), min_value=date_min,max_value=date_max)
if isinstance(dates, tuple) and len(dates)==2:
    d0,d1=dates
else:
    d0,d1=date_min,date_max
rank_opts=["Top 10","Rank 11-25","Rank 26-50"]
rank_sel=st.sidebar.multiselect("Rank Tier",rank_opts,default=rank_opts)
content_sel=st.sidebar.multiselect("Content Type",["Clean","Explicit"],default=["Clean","Explicit"])
album_sel=st.sidebar.multiselect("Album Type",["album","single","compilation"],default=["album","single","compilation"])
search=st.sidebar.text_input("Search songs or artists",placeholder="Type a song or artist...")

f=df[(df.date.dt.date>=d0)&(df.date.dt.date<=d1)&(df.rank_tier.astype(str).isin(rank_sel))&(df.content_type.isin(content_sel))&(df.album_type.isin(album_sel))].copy()
if search.strip():
    q=search.strip().lower()
    f=f[f.song.fillna("").str.lower().str.contains(q,regex=False)|f.artist.fillna("").str.lower().str.contains(q,regex=False)]
if f.empty:
    st.warning("No records match the selected filters. Adjust the filters to continue.")
    st.stop()

def chart_layout(fig, height=330, legend=True):
    fig.update_layout(template="plotly_dark",height=height,margin=dict(l=35,r=18,t=30,b=35),
      paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
      font=dict(color=TEXT),legend=dict(orientation="h",y=1.08,x=1,xanchor="right") if legend else dict(visible=False))
    fig.update_xaxes(gridcolor="#1a3327",zerolinecolor="#1a3327")
    fig.update_yaxes(gridcolor="#1a3327",zerolinecolor="#1a3327")
    return fig

if page=="Home":
    # KPIs use the currently filtered chart entries.
    total=len(f)
    singles=int((f.album_type=="single").sum())
    albums=int((f.album_type=="album").sum())
    ratio=singles/albums if albums else np.nan
    k=f.artist.nunique()
    avgp=f.popularity.mean()
    avgd=f.duration_min.mean()
    exp=f.is_explicit.mean()*100
    cols=st.columns(6)
    metrics=[("♪ TOTAL CHART ENTRIES",f"{total/1000:.2f}K"),("％ SINGLE / ALBUM RATIO",f"{ratio:.2f}" if pd.notna(ratio) else "N/A"),("♙ UNIQUE ARTISTS",f"{k:,}"),("☆ AVG. POPULARITY",f"{avgp:.2f}"),("◷ AVG. SONG DURATION",f"{avgd:.2f} min"),("▣ EXPLICIT CONTENT SHARE",f"{exp:.2f}%")]
    for c,(label,val) in zip(cols,metrics): c.metric(label,val)

    a,b=st.columns([1.55,1])
    with a:
        st.subheader("📈 AVERAGE POPULARITY TREND")
        st.markdown('<div class="section-sub">Monthly average song popularity across the France Top 50 chart period</div>',unsafe_allow_html=True)
        trend=f.groupby(f.date.dt.to_period("M"))["popularity"].mean().reset_index()
        trend["month"]=trend.date.astype(str)
        fig=px.line(trend,x="month",y="popularity",markers=True)
        fig.update_traces(line_color=GREEN,marker_color=GREEN,fill="tozeroy",fillcolor="rgba(0,229,139,.12)",line_width=3)
        st.plotly_chart(chart_layout(fig,330,False),use_container_width=True)
    with b:
        st.subheader("▥ EXPLICIT VS CLEAN")
        st.markdown('<div class="section-sub">Average popularity by content type</div>',unsafe_allow_html=True)
        s=f.groupby("content_type",as_index=False).popularity.mean()
        fig=px.bar(s,x="content_type",y="popularity",color="content_type",text=s.popularity.round(2),
                   color_discrete_map={"Clean":GREEN,"Explicit":"#087b55"})
        fig.update_traces(textposition="outside",marker_line_width=0)
        st.plotly_chart(chart_layout(fig,330,False),use_container_width=True)

    a,b=st.columns([1.35,1])
    with a:
        st.subheader("📊 TOP 5 ARTISTS")
        st.markdown('<div class="section-sub">Most featured artists by chart appearances</div>',unsafe_allow_html=True)
        artists=f.artist.value_counts().head(5).sort_values().rename_axis("artist").reset_index(name="appearances")
        fig=px.bar(artists,x="appearances",y="artist",orientation="h",text="appearances",color_discrete_sequence=["#19c56b"])
        fig.update_traces(textposition="outside")
        st.plotly_chart(chart_layout(fig,280,False),use_container_width=True)
    with b:
        st.subheader("◉ RELEASE FORMAT DISTRIBUTION")
        st.markdown('<div class="section-sub">Singles, albums & compilations</div>',unsafe_allow_html=True)
        formats=f.album_type.value_counts().rename_axis("format").reset_index(name="entries")
        fig=px.pie(formats,names="format",values="entries",hole=.58,color="format",color_discrete_map=COLORS)
        st.plotly_chart(chart_layout(fig,280,True),use_container_width=True)

else:
    a,b,c=st.columns(3)
    with a:
        st.subheader("▥ SONG DURATION DISTRIBUTION")
        st.markdown('<div class="section-sub">Distribution of songs across duration ranges</div>',unsafe_allow_html=True)
        dur=f.duration_band.value_counts().reindex(["0–2 min","2–3 min","3–4 min","4–5 min","5+ min"]).fillna(0).rename_axis("duration").reset_index(name="entries")
        fig=px.bar(dur,x="duration",y="entries",color_discrete_sequence=[GREEN])
        st.plotly_chart(chart_layout(fig,290,False),use_container_width=True)
    with b:
        st.subheader("SONG DURATION VS POPULARITY")
        st.markdown('<div class="section-sub">Relationship between track length and popularity score</div>',unsafe_allow_html=True)
        fig=px.scatter(f,x="duration_min",y="popularity",color="album_type",opacity=.72,color_discrete_map=COLORS,hover_data=["song","artist"])
        st.plotly_chart(chart_layout(fig,290,True),use_container_width=True)
    with c:
        st.subheader("ALBUM SIZE DISTRIBUTION")
        st.markdown('<div class="section-sub">Chart entries across different album sizes</div>',unsafe_allow_html=True)
        sizes=f.total_tracks.value_counts().sort_index().rename_axis("album size").reset_index(name="entries")
        sizes=sizes[(sizes["album size"]>=7)&(sizes["album size"]<=25)]
        fig=px.bar(sizes,x="album size",y="entries",color_discrete_sequence=[GREEN])
        st.plotly_chart(chart_layout(fig,290,False),use_container_width=True)

    a,b,c=st.columns(3)
    with a:
        st.subheader("CONTENT COMPLIANCE ACROSS RANK TIERS")
        st.markdown('<div class="section-sub">Clean vs explicit share</div>',unsafe_allow_html=True)
        comp=pd.crosstab(f.rank_tier,f.content_type,normalize="index").reindex(["Rank 26-50","Rank 11-25","Top 10"])*100
        fig=go.Figure()
        for name,color in [("Clean",GREEN),("Explicit",RED)]:
            if name in comp.columns: fig.add_bar(name=name,x=comp.index,y=comp[name],marker_color=color)
        fig.update_layout(barmode="stack",yaxis_title="Share (%)",yaxis_range=[0,100])
        st.plotly_chart(chart_layout(fig,290,True),use_container_width=True)
    with b:
        st.subheader("ALBUM SIZE VS TRACK POPULARITY")
        st.markdown('<div class="section-sub">Track count and popularity</div>',unsafe_allow_html=True)
        fig=px.scatter(f,x="total_tracks",y="popularity",color="album_type",opacity=.72,color_discrete_map=COLORS,hover_data=["song","artist"])
        st.plotly_chart(chart_layout(fig,290,True),use_container_width=True)
    with c:
        st.subheader("RELEASE FORMAT BY RANK TIER")
        st.markdown('<div class="section-sub">Single vs album share</div>',unsafe_allow_html=True)
        fmt=pd.crosstab(f.rank_tier,f.album_type,normalize="index").reindex(["Rank 26-50","Rank 11-25","Top 10"])*100
        fig=go.Figure()
        for name in ["album","compilation","single"]:
            if name in fmt.columns: fig.add_bar(name=name,x=fmt.index,y=fmt[name],marker_color=COLORS.get(name))
        fig.update_layout(barmode="stack",yaxis_title="Share (%)",yaxis_range=[0,100])
        st.plotly_chart(chart_layout(fig,290,True),use_container_width=True)

with st.expander("Explore filtered chart data"):
    st.dataframe(f[["date","position","song","artist","popularity","album_type","is_explicit","duration_min","total_tracks"]],use_container_width=True,hide_index=True)
