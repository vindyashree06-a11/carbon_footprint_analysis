from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Load Analysis", page_icon="⚡", layout="wide")
ROOT = Path(__file__).resolve().parents[1]
NAVY = "#10243D"
ORANGE = "#F97316"
PALETTE = [NAVY, ORANGE, "#64748B", "#0D9488", "#94A3B8"]
css = ROOT / "assets" / "style.css"
if css.is_file():
    st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

st.caption("OPERATIONAL INTELLIGENCE / LOAD PERFORMANCE")
st.title("⚡ Load Analysis")
st.markdown("Compare energy consumption, carbon emissions and efficiency across industrial load categories.")

@st.cache_data
def load_data(path):
    return pd.read_csv(path)

try:
    uploaded = st.session_state.get("dataset")
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else load_data(str(ROOT / "data" / "Steel_industry_data.csv"))
except Exception as exc:
    st.error(f"Dataset load error: {exc}")
    st.stop()

required = ["Load_Type", "Usage_kWh", "CO2(tCO2)"]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("Missing columns: " + ", ".join(missing))
    st.stop()

for c in required[1:]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
    df[c] = df[c].replace([float("inf"), -float("inf")], float("nan"))
original_count = len(df)
df = df.dropna(subset=required).copy()
df = df[(df["Usage_kWh"] >= 0) & (df["CO2(tCO2)"] >= 0)].copy()
df["Load_Type"] = df["Load_Type"].astype(str).str.strip()
df = df[df["Load_Type"] != ""]
if len(df) < original_count:
    st.caption(f"Excluded {original_count - len(df):,} invalid or incomplete records.")
if df.empty:
    st.warning("No valid load records available.")
    st.stop()

st.sidebar.header("Load filters")
options = sorted(df["Load_Type"].unique().tolist())
selected = st.sidebar.multiselect("Load categories", options, default=options)
filtered = df[df["Load_Type"].isin(selected)]
if filtered.empty:
    st.info("Select at least one load category to continue.")
    st.stop()

load_summary = filtered.groupby("Load_Type", as_index=False).agg({"Usage_kWh": "sum", "CO2(tCO2)": "sum"})
load_summary["Carbon intensity (tCO2/kWh)"] = load_summary["CO2(tCO2)"] / load_summary["Usage_kWh"].where(load_summary["Usage_kWh"] > 0)
load_summary = load_summary.sort_values("CO2(tCO2)", ascending=False)
energy = load_summary["Usage_kWh"].sum()
emissions = load_summary["CO2(tCO2)"].sum()
top = load_summary.iloc[0]
load_summary["Emission share (%)"] = load_summary["CO2(tCO2)"] / emissions * 100 if emissions > 0 else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Energy consumption", f"{energy:,.0f} kWh")
c2.metric("Total emissions", f"{emissions:,.2f} tCO₂")
c3.metric("Highest-emitting load", str(top["Load_Type"]) if emissions > 0 else "None")
c4.metric("Carbon intensity", f"{emissions / energy:.5f}" if energy > 0 else "N/A", help="Total emissions divided by total energy (tCO₂/kWh).")


def show_chart(fig):
    fig.update_layout(template="plotly_white", height=370, font=dict(color=NAVY), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=20, r=20, t=55, b=25))
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Load performance")
left, right = st.columns(2)
with left:
    fig = px.bar(load_summary, x="Load_Type", y="Usage_kWh", title="Energy usage by load type", color_discrete_sequence=[NAVY], labels={"Load_Type": "Load type", "Usage_kWh": "Energy (kWh)"})
    show_chart(fig)
with right:
    if emissions > 0:
        fig = px.pie(load_summary, names="Load_Type", values="CO2(tCO2)", hole=0.55, title="Emission contribution", color_discrete_sequence=PALETTE)
        show_chart(fig)
    else:
        st.info("No positive emissions to display in the contribution chart.")

st.subheader("Carbon efficiency by load type")
intensity = load_summary.dropna(subset=["Carbon intensity (tCO2/kWh)"])
if not intensity.empty:
    show_chart(px.bar(intensity, x="Load_Type", y="Carbon intensity (tCO2/kWh)", color_discrete_sequence=[ORANGE], labels={"Load_Type": "Load type"}))
else:
    st.info("Carbon intensity is unavailable because energy consumption is zero.")

st.subheader("Load summary")
st.dataframe(load_summary, hide_index=True, use_container_width=True)
st.download_button("Download load summary", load_summary.to_csv(index=False), file_name="load_summary.csv", mime="text/csv")

st.subheader("Operational insights")
if emissions > 0:
    st.info(f"{top['Load_Type']} contributes the highest emissions among selected categories: {top['CO2(tCO2)']:,.2f} tCO₂ ({top['CO2(tCO2)'] / emissions:.1%} of selected emissions). Review its operating schedule and energy efficiency first.")
else:
    st.info("Selected records report zero emissions.")
if not intensity.empty:
    highest = intensity.loc[intensity["Carbon intensity (tCO2/kWh)"].idxmax()]
    st.caption(f"Highest carbon intensity: {highest['Load_Type']}. Investigate operating conditions before drawing causal conclusions.")
st.caption("Steel Industry Carbon Footprint & ESG Analytics Platform")
