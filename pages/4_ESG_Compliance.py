from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="ESG Dashboard", page_icon="🌱", layout="wide")
ROOT = Path(__file__).resolve().parents[1]
NAVY = "#10243D"
ORANGE = "#F97316"
css = ROOT / "assets" / "style.css"
if css.is_file():
    st.markdown("<style>" + css.read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)
st.markdown("""<style>
[data-testid="stMetric"] {background:#FFFFFF; border:1px solid #E2E8F0; border-top:3px solid #F97316; border-radius:10px; padding:16px;}
</style>""", unsafe_allow_html=True)
st.caption("SUSTAINABILITY / ENVIRONMENTAL INTELLIGENCE")
st.title("ESG Compliance Dashboard")
st.caption("Steel industry environmental performance and sustainability assessment")

@st.cache_data
def load_data(path):
    return pd.read_csv(path)

try:
    uploaded = st.session_state.get("dataset")
    if isinstance(uploaded, pd.DataFrame):
        df = uploaded.copy()
        source = "Uploaded dataset"
    else:
        df = load_data(str(ROOT / "data" / "Steel_industry_data.csv")).copy()
        source = "Steel industry CSV"
except Exception as exc:
    st.error(f"Dataset load error: {exc}")
    st.stop()

required = ["CO2(tCO2)", "Usage_kWh"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()
for c in required + ["Lagging_Current_Power_Factor"]:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
original_count = len(df)
df = df.dropna(subset=required)
if df.empty:
    st.error("No valid emissions and energy records are available.")
    st.stop()
st.caption(f"Source: {source} | Valid records: {len(df):,} of {original_count:,}")
co2 = df["CO2(tCO2)"]
usage = df["Usage_kWh"]
total_emissions = co2.sum()
energy = usage.sum()
esg_score = max(0, min(100, 100 - co2.mean() * 100))
status = "Green" if esg_score >= 85 else "Yellow" if esg_score >= 65 else "Red"
intensity = total_emissions / energy if energy > 0 else None
pf = df["Lagging_Current_Power_Factor"].mean() if "Lagging_Current_Power_Factor" in df else None
st.subheader("Environmental performance")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Indicative ESG score", f"{esg_score:.1f}/100")
c2.metric("Total emissions", f"{total_emissions:,.2f} tCO₂")
c3.metric("Energy consumption", f"{energy:,.0f} kWh")
c4.metric("Internal status", status)
left, right = st.columns([3, 2])
with left:
    fig = go.Figure(go.Indicator(mode="gauge+number", value=esg_score,
        number={"suffix": "/100", "font": {"color": NAVY}},
        title={"text": "Internal environmental indicator"},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": ORANGE},
               "steps": [{"range": [0, 65], "color": "#FEE2E2"},
                         {"range": [65, 85], "color": "#FEF3C7"},
                         {"range": [85, 100], "color": "#DCFCE7"}]}))
    fig.update_layout(height=340, margin=dict(l=35, r=35, t=65, b=25), paper_bgcolor="white", font=dict(color=NAVY))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.markdown("#### Operational efficiency")
    st.metric("Aggregate carbon intensity", f"{intensity:.4f} tCO₂/kWh" if intensity is not None else "Unavailable")
    st.metric("Average lagging power factor", f"{pf:.2f}%" if pf is not None and pd.notna(pf) else "Unavailable")
    st.caption("Status thresholds: Green ≥ 85; Yellow ≥ 65 and below 85; Red below 65.")
    st.caption("Power factor assumes the percentage scale of the steel dataset.")

st.subheader("ESG assessment coverage")
st.dataframe(pd.DataFrame([
    {"Dimension": "Environmental", "Assessment": "Internal indicator", "Evidence": "Energy and recorded CO₂ emissions"},
    {"Dimension": "Social", "Assessment": "Not assessed", "Evidence": "Workforce and safety data unavailable"},
    {"Dimension": "Governance", "Assessment": "Not assessed", "Evidence": "Governance and audit data unavailable"},
]), hide_index=True, use_container_width=True)
st.info("This score is a project-specific environmental proxy, not an audited ESG rating or proof of regulatory compliance.")

st.subheader("Sustainability recommendations")
threshold = usage.median() * 1.5
high_count = int((usage > threshold).sum())
if high_count:
    st.warning(f"Review {high_count:,} records above 1.5 times median energy usage. Investigate peak loads and scheduling opportunities.")
else:
    st.success("No records exceeded the internal high-usage screening threshold.")
if pf is not None and pd.notna(pf):
    st.info(f"Average lagging power factor is {pf:.2f}%. Review reactive power and power-factor correction opportunities with facility engineers.")
else:
    st.info("Collect power-factor data to assess electrical efficiency.")
st.info("Evaluate renewable energy procurement and track verified emissions factors before estimating potential carbon savings.")
with st.expander("Dataset snapshot"):
    st.dataframe(df.head(10), hide_index=True, use_container_width=True)
st.divider()
st.caption("Steel Industry Carbon Footprint & ESG Analytics Platform")
