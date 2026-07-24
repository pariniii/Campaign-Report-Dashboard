"""
app.py  –  Campaign Report Dashboard (Real-Time)
Connects to MySQL via phpMyAdmin and auto-refreshes every 30 seconds.
"""

import time
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from database import load_data, get_kpis, test_connection, DB_HOST, DB_NAME, TABLE_NAME

# ─────────────────────────────────────────────────────────────────────────────
#  Page config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Campaign Report Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
#  Custom CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Global ── */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    /* ── Background ── */
    .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); }

    /* ── Sidebar ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    section[data-testid="stSidebar"] * { color: #e0e0e0 !important; }

    /* ── KPI cards ── */
    .kpi-card {
        background: linear-gradient(135deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03));
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 20px 24px;
        text-align: center;
        backdrop-filter: blur(10px);
        transition: transform .2s, box-shadow .2s;
        position: relative; overflow: hidden;
    }
    .kpi-card:hover { transform: translateY(-4px); box-shadow: 0 12px 40px rgba(0,0,0,0.4); }
    .kpi-card::before {
        content: ''; position: absolute; top: 0; left: 0; right: 0;
        height: 3px; background: var(--accent);
    }
    .kpi-title  { font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px;
                  color: rgba(255,255,255,.55); margin-bottom: 8px; }
    .kpi-value  { font-size: 30px; font-weight: 700; color: #fff; line-height: 1; }
    .kpi-sub    { font-size: 12px; color: rgba(255,255,255,.45); margin-top: 4px; }

    /* ── Section headers ── */
    .section-header {
        font-size: 16px; font-weight: 600; color: #fff;
        border-left: 4px solid #7c3aed; padding-left: 12px; margin: 28px 0 16px;
    }

    /* ── Live badge ── */
    .live-badge {
        display: inline-block; background: #10b981;
        color: #fff; font-size: 11px; font-weight: 600;
        padding: 3px 10px; border-radius: 20px; letter-spacing: .5px;
        animation: pulse 2s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; } 50% { opacity: .6; }
    }

    /* ── Connection status ── */
    .conn-ok  { color: #10b981; font-weight: 600; }
    .conn-err { color: #ef4444; font-weight: 600; }

    /* ── Plotly charts transparent bg ── */
    .js-plotly-plot .plotly { background: transparent !important; }

    /* ── Dataframe ── */
    .stDataFrame { border-radius: 12px; overflow: hidden; }

    /* ── Selectbox / multiselect labels ── */
    label { color: rgba(255,255,255,.7) !important; font-size: 12px !important; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Chart theme helper
# ─────────────────────────────────────────────────────────────────────────────
CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor ="rgba(0,0,0,0)",
    font=dict(color="#e0e0e0", family="Inter"),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#e0e0e0")),
    margin=dict(t=40, b=20, l=10, r=10),
    xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.06)"),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zerolinecolor="rgba(255,255,255,0.06)"),
)
PALETTE = px.colors.qualitative.Vivid

def style_fig(fig):
    fig.update_layout(**CHART_LAYOUT)
    return fig

# ─────────────────────────────────────────────────────────────────────────────
#  KPI card helper  (was being called but never defined → NameError)
# ─────────────────────────────────────────────────────────────────────────────
def kpi_card(col, title, value, sub, accent):
    with col:
        st.markdown(f"""
        <div class="kpi-card" style="--accent: {accent};">
            <div class="kpi-title">{title}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 Campaign Dashboard")
    st.markdown("---")

    # Connection status
    connected = test_connection()
    if connected:
        st.markdown('<p class="conn-ok">● MySQL Connected</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="conn-err">● MySQL Disconnected</p>', unsafe_allow_html=True)
        st.error("Cannot reach MySQL. Make sure phpMyAdmin / XAMPP is running.")

    st.markdown("---")

    # Auto-refresh controls
    st.markdown("### ⏱ Auto Refresh")
    auto_refresh = st.toggle("Enable auto-refresh", value=True)
    refresh_interval = st.slider("Refresh every (seconds)", 10, 120, 30, 5)

    if auto_refresh:
        st.markdown(f'<span class="live-badge">● LIVE – every {refresh_interval}s</span>',
                    unsafe_allow_html=True)

    if st.button("🔄 Refresh Now", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 🔌 Connection Info")
    st.code(f"Host: {DB_HOST}\nDB:   {DB_NAME}\nTable: {TABLE_NAME}", language="text")

# ─────────────────────────────────────────────────────────────────────────────
#  Load data
# ─────────────────────────────────────────────────────────────────────────────
with st.spinner("Fetching data from MySQL…"):
    df_raw = load_data()

if df_raw.empty:
    st.error("⚠️ No data returned from the database. Check your connection settings.")
    st.stop()

# The source table has a "ScheduleDate" column but no "Month" column.
# Derive "Month" (used by the filters and the month-over-month trend chart)
# from ScheduleDate if it isn't already provided by load_data().
if "Month" not in df_raw.columns:
    if "ScheduleDate" in df_raw.columns:
        df_raw["ScheduleDate"] = pd.to_datetime(df_raw["ScheduleDate"], errors="coerce")
        df_raw["Month"] = df_raw["ScheduleDate"].dt.strftime("%B")
    else:
        df_raw["Month"] = "Unknown"

# ─────────────────────────────────────────────────────────────────────────────
#  Header
# ─────────────────────────────────────────────────────────────────────────────
col_title, col_meta = st.columns([3, 1])
with col_title:
    st.markdown("# 📈 Campaign Report Dashboard")
with col_meta:
    st.markdown(f"**Total rows:** {len(df_raw):,}")
    now = time.strftime("%d %b %Y  %H:%M:%S")
    st.markdown(f"<small style='color:rgba(255,255,255,.4)'>Last refreshed: {now}</small>",
                unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Sidebar Filters (built after data is loaded)
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("---")
    st.markdown("### 🎛 Filters")

    products  = ["All"] + sorted(df_raw["Product"].dropna().unique().tolist())
    channels  = ["All"] + sorted(df_raw["Channel"].dropna().unique().tolist())
    months    = ["All"] + sorted(df_raw["Month"].dropna().unique().tolist())
    categories = ["All"] + sorted(df_raw["TemplateCategory"].dropna().unique().tolist())

    sel_product  = st.multiselect("Product",           products[1:],  default=[])
    sel_channel  = st.multiselect("Channel",           channels[1:],  default=[])
    sel_month    = st.multiselect("Month",             months[1:],    default=[])
    sel_category = st.multiselect("Template Category", categories[1:],default=[])

    # ── Schedule Date range slider ──
    valid_dates = df_raw["ScheduleDate"].dropna()
    if not valid_dates.empty:
        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()
        if min_date == max_date:
            st.markdown(f"**Schedule Date:** {min_date.strftime('%d %b %Y')}")
            sel_date_range = (min_date, max_date)
        else:
            sel_date_range = st.slider(
                "Schedule Date",
                min_value=min_date,
                max_value=max_date,
                value=(min_date, max_date),
                format="DD MMM YYYY",
            )
    else:
        sel_date_range = None

# Apply filters
df = df_raw.copy()
if sel_product:  df = df[df["Product"].isin(sel_product)]
if sel_channel:  df = df[df["Channel"].isin(sel_channel)]
if sel_month:    df = df[df["Month"].isin(sel_month)]
if sel_category:
    df = df[df["TemplateCategory"].isin(sel_category)]
if sel_date_range:
    start_date, end_date = sel_date_range
    df = df[
        (df["ScheduleDate"].dt.date >= start_date) &
        (df["ScheduleDate"].dt.date <= end_date)
    ]

if df.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

kpis = get_kpis(df)

# Safety net: if get_kpis() doesn't return the totals expected by the
# funnel chart below, compute them directly from the filtered dataframe.
required_keys = ["Total Sent", "Total Delivered", "Total Landed", "Total Booked"]
if not all(k in kpis for k in required_keys):
    kpis = {
        "Total Sent": int(df["Sent"].sum()),
        "Total Delivered": int(df["DeliveredCount"].sum()),
        "Total Landed": int(df["LandedCount"].sum()),
        "Total Booked": int(df["BookedCount"].sum()),
    }

# ─────────────────────────────────────────────────────────────────────────────
#  Row 1 – Performance Rate KPIs
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)

k5, k6, k7, k8 = st.columns(4)

total_booked_value = df["BookedValue"].sum()

avg_delivery_rate = (
    round(df["DeliveredCount"].sum() / df["Sent"].sum() * 100, 2)
    if df["Sent"].sum() > 0 else 0
)

avg_landing_rate = (
    round(df["LandedCount"].sum() / df["DeliveredCount"].sum() * 100, 2)
    if df["DeliveredCount"].sum() > 0 else 0
)

avg_booking_rate = (
    round(df["BookedCount"].sum() / df["LandedCount"].sum() * 100, 2)
    if df["LandedCount"].sum() > 0 else 0
)

kpi_card(
    k5,
    "Booked Value",
    f"{total_booked_value:,.0f}",
    "Total Revenue Value",
    "#ec4899"
)

kpi_card(
    k6,
    "Delivery %",
    f"{avg_delivery_rate}%",
    "Delivered / Sent",
    "#06b6d4"
)

kpi_card(
    k7,
    "Landing %",
    f"{avg_landing_rate}%",
    "Landed / Delivered",
    "#10b981"
)

kpi_card(
    k8,
    "Booking %",
    f"{avg_booking_rate}%",
    "Booked / Landed",
    "#f59e0b"
)

# ─────────────────────────────────────────────────────────────────────────────
#  Row 2 – Funnel + Channel Performance
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">Funnel Overview  &  Channel Performance</p>',
            unsafe_allow_html=True)

col_funnel, col_channel = st.columns([1, 1])

# ── Funnel chart ──────────────────────────────────────────────────────────────
with col_funnel:
    funnel_data = {
        "Stage": ["Sent", "Delivered", "Landed", "Booked"],
        "Count": [kpis["Total Sent"], kpis["Total Delivered"],
                  kpis["Total Landed"], kpis["Total Booked"]],
    }
    fig_funnel = go.Figure(go.Funnel(
        y=funnel_data["Stage"],
        x=funnel_data["Count"],
        textinfo="value+percent initial",
        marker=dict(color=["#7c3aed", "#06b6d4", "#10b981", "#f59e0b"]),
        connector=dict(line=dict(color="rgba(255,255,255,0.15)", width=1)),
    ))
    fig_funnel.update_layout(title="Campaign Funnel", **CHART_LAYOUT)
    st.plotly_chart(fig_funnel, use_container_width=True)

# ── Channel Performance bar chart ─────────────────────────────────────────────
with col_channel:
    ch_df = (
        df.groupby("Channel")[["Sent", "DeliveredCount", "LandedCount", "BookedCount"]]
        .sum()
        .reset_index()
    )
    fig_ch = px.bar(
        ch_df.melt(id_vars="Channel", var_name="Metric", value_name="Count"),
        x="Channel", y="Count", color="Metric", barmode="group",
        color_discrete_sequence=["#7c3aed", "#06b6d4", "#10b981", "#f59e0b"],
        title="Channel Performance",
    )
    fig_ch = style_fig(fig_ch)
    st.plotly_chart(fig_ch, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Row 3 – Product Performance + Template Category
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">Product Breakdown  &  Template Categories</p>',
            unsafe_allow_html=True)

col_prod, col_cat = st.columns([1, 1])

# ── Product horizontal bar ────────────────────────────────────────────────────
with col_prod:
    prod_df = (
        df.groupby("Product")[["Sent", "DeliveredCount", "LandedCount", "BookedCount"]]
        .sum()
        .reset_index()
        .sort_values("BookedCount", ascending=True)
    )
    fig_prod = px.bar(
        prod_df,
        x="BookedCount", y="Product", orientation="h",
        color="Sent", color_continuous_scale="Viridis",
        title="Bookings by Product",
        labels={"BookedCount": "Booked", "Sent": "Sent"},
    )
    fig_prod = style_fig(fig_prod)
    st.plotly_chart(fig_prod, use_container_width=True)

# ── Template Category pie ─────────────────────────────────────────────────────
with col_cat:
    cat_df = df.groupby("TemplateCategory")["Sent"].sum().reset_index()
    fig_cat = px.pie(
        cat_df, names="TemplateCategory", values="Sent",
        color_discrete_sequence=PALETTE,
        title="Sent by Template Category",
        hole=0.45,
    )
    fig_cat.update_traces(textposition="outside", textinfo="percent+label")
    fig_cat = style_fig(fig_cat)
    st.plotly_chart(fig_cat, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Row 4 – Month-over-month trend
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">Month-over-Month Trend</p>', unsafe_allow_html=True)

month_order = {"April": 1, "May": 2, "June": 3, "July": 4,
               "August": 5, "September": 6, "October": 7,
               "November": 8, "December": 9}

mom_df = (
    df.groupby("Month")[["Sent", "DeliveredCount", "LandedCount", "BookedCount"]]
    .sum()
    .reset_index()
)
mom_df["_order"] = mom_df["Month"].map(month_order).fillna(99)
mom_df = mom_df.sort_values("_order").drop(columns="_order")

FILL_COLORS = {
    "#7c3aed": "rgba(124,58,237,0.07)",
    "#06b6d4": "rgba(6,182,212,0.07)",
    "#10b981": "rgba(16,185,129,0.07)",
    "#f59e0b": "rgba(245,158,11,0.07)",
}
fig_trend = go.Figure()
metrics_colors = [
    ("#7c3aed", "Sent"),
    ("#06b6d4", "DeliveredCount"),
    ("#10b981", "LandedCount"),
    ("#f59e0b", "BookedCount")
]
for color, metric in metrics_colors:
    fig_trend.add_trace(go.Scatter(
        x=mom_df["Month"], y=mom_df[metric], mode="lines+markers",
        name=metric, line=dict(color=color, width=2.5),
        marker=dict(size=8, color=color),
        fill="tozeroy",
        fillcolor=FILL_COLORS[color],
    ))
fig_trend.update_layout(title="Sent / Delivered / Landed / Booked by Month", **CHART_LAYOUT)
st.plotly_chart(fig_trend, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Row 5 – Top campaigns table
# ─────────────────────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">Top Campaigns by Bookings</p>', unsafe_allow_html=True)

top_n = st.slider("Show top N campaigns", 5, 50, 20)

top_cols = [
    "Product",
    "Channel",
    "Month",
    "CampaignId",
    "TemplateId",
    "TemplateCategory",
    "Sent",
    "DeliveredCount",
    "LandedCount",
    "BookedCount",
    "BookedValue"
]
top_df = (
    df[top_cols]
    .sort_values("BookedCount", ascending=False)
    .head(top_n)
    .reset_index(drop=True)
)
top_df.index = top_df.index + 1  # 1-based

st.dataframe(
    top_df.style.background_gradient(subset=["BookedCount", "LandedCount"], cmap="YlGn")
               .format({"Sent": "{:,}", "DeliveredCount": "{:,}",
                        "LandedCount": "{:,}", "BookedCount": "{:,}",
                        "BookedValue": "{:,.2f}"}),
    use_container_width=True,
    height=420,
)

# ─────────────────────────────────────────────────────────────────────────────
#  Raw data explorer (expandable)
# ─────────────────────────────────────────────────────────────────────────────
with st.expander("🗃  Raw Data Explorer", expanded=False):
    st.dataframe(df, use_container_width=True, height=400)
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download filtered data as CSV",
                       data=csv, file_name="campaign_data.csv",
                       mime="text/csv", use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
#  Auto-refresh loop (must be last)
# ─────────────────────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(refresh_interval)
    st.cache_data.clear()
    st.rerun()