from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.ensemble import IsolationForest

st.set_page_config(page_title="Anomaly Detection", page_icon="🚨", layout="wide")
ROOT = Path(__file__).resolve().parents[1]
css = ROOT / "assets" / "style.css"
if css.is_file():
    st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
NAVY, ORANGE, RED = "#10243D", "#F97316", "#DC2626"
COLORS = {"Normal": NAVY, "Anomaly": RED}
FEATURES = ["Usage_kWh", "CO2(tCO2)", "Lagging_Current_Reactive.Power_kVarh"]

st.caption("OPERATIONAL INTELLIGENCE / RISK MONITORING")
st.title("Anomaly Detection")
st.caption("Identify unusual energy consumption and carbon emission patterns using Isolation Forest.")

@st.cache_data
def load_data():
    return pd.read_csv(ROOT / "data" / "Steel_industry_data.csv")

try:
    uploaded = st.session_state.get("dataset")
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else load_data()
except Exception as exc:
    st.error(f"Dataset load error: {exc}")
    st.stop()

missing = [c for c in FEATURES if c not in df.columns]
if missing:
    st.error("Missing required columns: " + ", ".join(missing))
    st.stop()
original_count = len(df)
for c in FEATURES:
    df[c] = pd.to_numeric(df[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
df = df.dropna(subset=FEATURES).copy()
if len(df) < 2:
    st.error("At least two valid records are required.")
    st.stop()
if len(df) != original_count:
    st.warning(f"Excluded {original_count - len(df):,} records with missing or invalid model inputs.")

@st.cache_data(show_spinner="Detecting unusual operating patterns...")
def detect_anomalies(inputs):
    model = IsolationForest(contamination=0.05, random_state=42)
    labels = model.fit_predict(inputs)
    return labels, model.decision_function(inputs)

labels, scores = detect_anomalies(df[FEATURES])
df["anomaly"] = labels
df["Anomaly score"] = scores
df["Status"] = np.where(labels == -1, "Anomaly", "Normal")
anomalies = df[df["anomaly"] == -1].sort_values("Anomaly score")
count = len(anomalies)
rate = count / len(df) * 100
cols = st.columns(4)
for col, label, value in zip(cols, ["Total records", "Detected anomalies", "Normal records", "Anomaly rate"], [f"{len(df):,}", f"{count:,}", f"{len(df)-count:,}", f"{rate:.2f}%"]):
    col.metric(label, value)
st.caption("Isolation Forest • 5% contamination setting • Three operational features")

def chart(fig, height=390):
    fig.update_layout(template="plotly_white", height=height, font=dict(color=NAVY), paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=20,r=20,t=45,b=20), legend_title_text="Status")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Operational anomaly monitoring")
left, right = st.columns([2, 1])
with left:
    fig = px.scatter(df, x="Usage_kWh", y="CO2(tCO2)", color="Status", color_discrete_map=COLORS, hover_data=[FEATURES[2], "Anomaly score"], labels={"Usage_kWh":"Energy usage (kWh)", "CO2(tCO2)":"CO₂ (tCO₂)"}, title="Energy usage vs. emissions", render_mode="webgl")
    chart(fig)
with right:
    summary = df["Status"].value_counts().rename_axis("Status").reset_index(name="Records")
    chart(px.pie(summary, names="Status", values="Records", hole=0.6, color="Status", color_discrete_map=COLORS, title="Record distribution"))

if "Date" in df.columns:
    dates = pd.to_datetime(df["Date"], errors="coerce", dayfirst=True)
    timeline = df.assign(Date=dates).dropna(subset=["Date"])
    if not timeline.empty:
        st.subheader("Anomaly timeline")
        daily = timeline.assign(Day=timeline["Date"].dt.normalize(), Flag=(timeline["anomaly"] == -1).astype(int)).groupby("Day", as_index=False)["Flag"].sum()
        chart(px.line(daily, x="Day", y="Flag", labels={"Flag":"Anomalies", "Day":"Date"}, color_discrete_sequence=[ORANGE], title="Daily detected anomalies"))

st.subheader("Detected anomaly records")
if anomalies.empty:
    st.success("No records were flagged by the model.")
else:
    st.warning(f"{count:,} records flagged for operational review.")
    st.caption("Lower anomaly scores indicate more unusual records according to this model, not confirmed fault severity.")
    limit = st.selectbox("Rows to display", [100, 250, 500, 1000], index=0)
    st.dataframe(anomalies.head(limit), use_container_width=True, hide_index=True)
    st.download_button("Download all anomaly records (CSV)", anomalies.to_csv(index=False).encode("utf-8"), file_name="anomaly_report.csv", mime="text/csv")

st.subheader("Operational insights")
if count:
    a, b = st.columns(2)
    a.metric("Average flagged energy usage", f"{anomalies['Usage_kWh'].mean():,.2f} kWh")
    b.metric("Average flagged emissions", f"{anomalies['CO2(tCO2)'].mean():,.4f} tCO₂")
    st.info("Review flagged operating periods against production schedules, meter readings and maintenance logs. Investigate unusual reactive power and energy consumption before taking corrective action.")
st.caption("Statistical screening only. An anomaly is not proof of equipment failure or regulatory non-compliance.")
