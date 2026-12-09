"""Steel ESG Platform - light enterprise homepage refresh.
Keeps the existing st.session_state["dataset"] contract for multipage pages.
"""
from pathlib import Path
from datetime import datetime
import html
import logging

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Steel ESG | Carbon & Energy Intelligence",
    page_icon="🏭",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE = Path(__file__).resolve().parent
CSS = BASE / "assets" / "style.css"
LOGS = BASE / "logs"
LOGS.mkdir(exist_ok=True)
logging.basicConfig(
    filename=LOGS / "application.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

if CSS.exists():
    st.markdown(f"<style>{CSS.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

st.markdown("""<style>

/* Homepage components */
.hero-title {font-size: clamp(2rem, 4vw, 3rem); margin: 0; line-height: 1.15;}
.eyebrow, .section-label {color: #B45309; font-size: .75rem; font-weight: 750; letter-spacing: .12em;}
.section-label {margin-top: 1.6rem;}
.hero-subtitle {color: #64748B; font-size: 1.05rem; max-width: 760px;}
.workspace, .info-card, .kpi-card, .module-card, .empty-state {background: #fff; border: 1px solid #E2E8F0; border-radius: 12px; padding: 20px; box-shadow: 0 3px 12px rgba(16,36,61,.05); color: #10243D;}
.workspace {display: flex; flex-direction: column; gap: 5px; border-left: 4px solid #F97316;}
.workspace small, .workspace span, .info-card small, .kpi-note, .module-card p {color: #64748B;}
.rule {height: 1px; background: #E2E8F0; margin: 16px 0 24px;}
.kpi-card {min-height: 145px; border-top: 3px solid #F97316;}
.kpi-head, .module-top {display:flex; align-items:center; justify-content:space-between; gap:8px;}
.kpi-head {font-size: .72rem; font-weight: 700; color: #64748B;}
.kpi-head i {width:10px; height:10px; border-radius:50%; flex-shrink:0;}
.kpi-value {font-size: clamp(1.15rem, 2vw, 1.8rem); font-weight:750; margin:12px 0 6px; overflow-wrap:anywhere;}
.kpi-note {font-size:.78rem;}
.info-symbol, .empty-icon {color:#C2410C; font-size:1.7rem;}
.info-card ul {padding-left: 20px; font-size:.9rem;}
.empty-state {text-align:center; padding:36px 20px; border-style:dashed;}
.empty-state p {color:#64748B; margin-bottom:0;}
.chart-title {font-weight:700; color:#10243D; margin:8px 0;}
.module-card {min-height:160px; margin-bottom:12px;}
.module-top {margin-bottom:12px;}
.module-top span {font-size:1.4rem;}
.module-top small {color:#B45309; font-weight:700;}
.module-card p {font-size:.88rem; margin-top:8px;}
.brand {display:flex; align-items:center; gap:10px;}
.brand-icon {background:#F97316; color:#10243D; font-weight:800; padding:9px 14px; border-radius:9px;}
.brand-title {color:#fff; font-weight:800; letter-spacing:.06em;}
.brand-title span {color:#FDBA74;}
.brand-subtitle, .sidebar-copy {color:#CBD5E1; font-size:.75rem;}
.sidebar-copy {margin-top:14px;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {color:#CBD5E1;}
.footer {display:flex; flex-wrap:wrap; justify-content:space-between; gap:12px; border-top:1px solid #E2E8F0; padding-top:20px; margin-top:24px; color:#64748B; font-size:.75rem;}

</style>""", unsafe_allow_html=True)

# Preserve the dataset key already used by the project's pages.
if "dataset" not in st.session_state:
    st.session_state["dataset"] = None
if "dataset_name" not in st.session_state:
    st.session_state["dataset_name"] = None


def number(value, digits=2):
    return "—" if pd.isna(value) else f"{value:,.{digits}f}"


def numeric_column(frame, name):
    if name not in frame.columns:
        return None
    values = pd.to_numeric(frame[name], errors="coerce").dropna()
    return values if not values.empty else None


def kpi(label, value, note, accent):
    st.markdown(
        f"""
        <div class="kpi-card">
          <div class="kpi-head"><span>{html.escape(label)}</span>
          <i style="background:{accent}"></i></div>
          <div class="kpi-value">{html.escape(value)}</div>
          <div class="kpi-note">{html.escape(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# Sidebar brand and current-session status.
with st.sidebar:
    st.markdown(
        """
        <div class="brand">
          <div class="brand-icon">S</div>
          <div><div class="brand-title">STEEL<span>ESG</span></div>
          <div class="brand-subtitle">INDUSTRIAL INTELLIGENCE</div></div>
        </div>
        <p class="sidebar-copy">Carbon, energy and sustainability analytics for steel operations.</p>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")
    active_df = st.session_state.get("dataset")
    if isinstance(active_df, pd.DataFrame):
        st.success(f"Dataset loaded · {len(active_df):,} records")
    else:
        st.info("No dataset loaded in this session")
    st.caption("Use the navigation above to open the analytics modules.")

# Hero header.
left, right = st.columns([0.74, 0.26], vertical_alignment="center")
with left:
    st.markdown('<div class="eyebrow">SUSTAINABILITY INTELLIGENCE PLATFORM</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="hero-title">Executive Overview</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="hero-subtitle">A unified view of industrial energy consumption, '
        'carbon emissions and machine-learning readiness.</p>',
        unsafe_allow_html=True,
    )
with right:
    st.markdown(
        f'<div class="workspace"><small>WORKSPACE</small><b>Steel Operations</b>'
        f'<span>{datetime.now().strftime("%d %b %Y")}</span></div>',
        unsafe_allow_html=True,
    )

st.markdown('<div class="rule"></div>', unsafe_allow_html=True)

# CSV upload - retains the original upload/session workflow.
upload_col, requirements_col = st.columns([0.68, 0.32], gap="large")
with upload_col:
    st.markdown('<div class="section-label">DATA WORKSPACE</div>', unsafe_allow_html=True)
    st.subheader("Import your steel industry dataset")
    st.write(
        "Upload the historical CSV file to activate the dashboard. "
        "The uploaded DataFrame remains available to the existing pages through "
        '`st.session_state["dataset"]`.'
    )
    uploaded = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Expected file: Steel_industry_data.csv",
        key="steel_dataset_uploader",
    )
    if uploaded is not None:
        try:
            incoming = pd.read_csv(uploaded)
            if incoming.empty:
                st.warning("The uploaded CSV contains no data rows.")
            else:
                st.session_state["dataset"] = incoming
                st.session_state["dataset_name"] = uploaded.name
                logger.info("Uploaded %s (%s rows, %s columns)", uploaded.name, *incoming.shape)
                st.success(f"{uploaded.name} loaded successfully · {len(incoming):,} records")
        except Exception as exc:
            logger.exception("Dataset upload failed")
            st.error(f"Could not read this CSV file: {exc}")

with requirements_col:
    st.markdown(
        """
        <div class="info-card">
          <div class="info-symbol">↥</div>
          <b>Dataset requirements</b>
          <ul>
            <li>CSV format</li>
            <li>Historical electricity readings</li>
            <li>CO₂ emission target column</li>
            <li>Date and load information recommended</li>
          </ul>
          <small>Data is held in the active Streamlit session.</small>
        </div>
        """,
        unsafe_allow_html=True,
    )

df = st.session_state.get("dataset")
if not isinstance(df, pd.DataFrame) or df.empty:
    df = None

# Dynamic KPI values - never insert demo numbers.
st.markdown('<div class="section-label">AT A GLANCE</div>', unsafe_allow_html=True)
st.subheader("Operational snapshot")
if df is not None:
    energy = numeric_column(df, "Usage_kWh")
    co2 = numeric_column(df, "CO2(tCO2)")
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        kpi("TOTAL ENERGY", f"{number(energy.sum(), 0)} kWh" if energy is not None else "Unavailable",
            "Sum of Usage_kWh values", "#2563EB")
    with k2:
        kpi("RECORDED CO₂", f"{number(co2.sum(), 2)} tCO₂" if co2 is not None else "Unavailable",
            "Sum of CO2(tCO2) values", "#F28C28")
    with k3:
        kpi("AVERAGE ENERGY", f"{number(energy.mean(), 2)} kWh" if energy is not None else "Unavailable",
            "Average per dataset record", "#0F766E")
    with k4:
        kpi("DATA RECORDS", f"{len(df):,}", f"{len(df.columns)} columns detected", "#64748B")
else:
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1: kpi("TOTAL ENERGY", "—", "Upload a dataset to calculate", "#2563EB")
    with k2: kpi("RECORDED CO₂", "—", "Upload a dataset to calculate", "#F28C28")
    with k3: kpi("AVERAGE ENERGY", "—", "Upload a dataset to calculate", "#0F766E")
    with k4: kpi("DATA RECORDS", "—", "No active dataset", "#64748B")

# Analytics preview.
st.markdown('<div class="section-label">ANALYTICS PREVIEW</div>', unsafe_allow_html=True)
st.subheader("Energy and emissions")
if df is None:
    st.markdown(
        '<div class="empty-state"><div class="empty-icon">▦</div>'
        '<b>Your analytics will appear here</b><p>Upload the steel industry CSV dataset '
        'above to populate the energy, emissions and load-distribution views.</p></div>',
        unsafe_allow_html=True,
    )
else:
    trend_col, load_col = st.columns([0.64, 0.36], gap="large")
    with trend_col:
        st.markdown('<div class="chart-title">Energy and CO₂ trend</div>', unsafe_allow_html=True)
        if "Date" in df.columns and ("Usage_kWh" in df.columns or "CO2(tCO2)" in df.columns):
            plot_df = df.copy()
            plot_df["_date"] = pd.to_datetime(plot_df["Date"], errors="coerce")
            plot_df = plot_df.dropna(subset=["_date"])
            plot_df["_day"] = plot_df["_date"].dt.date
            sums = {}
            for col in ("Usage_kWh", "CO2(tCO2)"):
                if col in plot_df.columns:
                    plot_df[col] = pd.to_numeric(plot_df[col], errors="coerce")
                    sums[col] = "sum"
            if not plot_df.empty and sums:
                daily = plot_df.groupby("_day", as_index=False).agg(sums)
                melted = daily.melt(id_vars="_day", var_name="Measure", value_name="Value")
                melted["Measure"] = melted["Measure"].replace(
                    {"Usage_kWh": "Energy (kWh)", "CO2(tCO2)": "CO₂ (tCO₂)"}
                )
                fig = px.line(
                    melted, x="_day", y="Value", color="Measure",
                    color_discrete_map={"Energy (kWh)": "#2563EB", "CO₂ (tCO₂)": "#F28C28"},
                )
                fig.update_layout(
                    template="plotly_white", height=330,
                    margin=dict(l=10, r=10, t=15, b=10), legend_title_text="",
                    hovermode="x unified", paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                fig.update_xaxes(title="", showgrid=False)
                fig.update_yaxes(title="Recorded value", gridcolor="#E8EDF4")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No valid dated observations were found.")
        else:
            st.info("A Date column and energy or CO₂ values are required for this trend.")

    with load_col:
        st.markdown('<div class="chart-title">Load type distribution</div>', unsafe_allow_html=True)
        if "Load_Type" in df.columns:
            counts = df["Load_Type"].fillna("Unknown").astype(str).value_counts().rename_axis(
                "Load type"
            ).reset_index(name="Records")
            pie = px.pie(
                counts, names="Load type", values="Records", hole=0.66,
                color_discrete_sequence=["#2563EB", "#F28C28", "#60A5FA", "#FDBA74", "#94A3B8"],
            )
            pie.update_layout(
                template="plotly_white", height=330, margin=dict(l=5, r=5, t=15, b=5),
                legend_title_text="", paper_bgcolor="rgba(0,0,0,0)",
            )
            pie.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(pie, use_container_width=True)
        else:
            st.info("Load_Type column is not present in this dataset.")

# Dataset preview and quality.
st.markdown('<div class="section-label">DATA QUALITY & PLATFORM</div>', unsafe_allow_html=True)
st.subheader("Dataset details")
if df is not None:
    details, quality = st.columns([0.68, 0.32], gap="large")
    with details:
        st.markdown('<div class="chart-title">Recent records</div>', unsafe_allow_html=True)
        st.dataframe(df.head(10), use_container_width=True, hide_index=True)
        st.caption(f"Showing 10 of {len(df):,} records.")
    with quality:
        st.markdown('<div class="chart-title">Data quality snapshot</div>', unsafe_allow_html=True)
        missing = int(df.isna().sum().sum())
        cells = int(df.shape[0] * df.shape[1])
        pct = (missing / cells * 100) if cells else 0
        st.metric("Missing values", f"{missing:,}")
        st.metric("Missing cell rate", f"{pct:.2f}%")
        st.metric("Dataset dimensions", f"{df.shape[0]:,} × {df.shape[1]}")
        if missing == 0:
            st.success("No missing cells detected.")
        else:
            st.warning("Review missing values in the data preparation workflow.")
else:
    st.info("Upload a dataset to view records and its data-quality summary.")

# Existing multipage modules remain in the pages/ folder and are not replaced here.
st.markdown('<div class="section-label">WORKSPACE NAVIGATION</div>', unsafe_allow_html=True)
st.subheader("Explore the platform")
modules = [
    ("01", "Executive Summary", "KPIs, operational overview and executive indicators.", "📊"),
    ("02", "Carbon Analytics", "Emission trends, carbon intensity and contribution analysis.", "🌍"),
    ("03", "Prediction Center", "Train regression models and estimate CO₂ emissions.", "🧠"),
    ("04", "ESG Dashboard", "Environmental indicators and sustainability tracking.", "♻️"),
    ("05", "Load Analysis", "Explore weekday, weekend and load-type patterns.", "⚡"),
    ("06", "Anomaly Detection", "Review unusual consumption and emission patterns.", "🔎"),
    ("07", "Sustainability Insights", "Review data-driven findings and recommendations.", "💡"),
    ("08", "Future Scenario Lab", "Explore available scenario tools.", "🧪"),
    ("09", "Model Comparison", "Compare model evaluation metrics and performance.", "📈"),
]
cards = st.columns(3, gap="medium")
for i, (num, title, desc, icon) in enumerate(modules):
    with cards[i % 3]:
        st.markdown(
            f'<div class="module-card"><div class="module-top"><span>{icon}</span>'
            f'<small>{num}</small></div><b>{html.escape(title)}</b>'
            f'<p>{html.escape(desc)}</p></div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="footer"><span>STEEL ESG · Carbon & Energy Intelligence</span>'
    '<span>Python · Streamlit · Scikit-learn · Plotly</span></div>',
    unsafe_allow_html=True,
)
