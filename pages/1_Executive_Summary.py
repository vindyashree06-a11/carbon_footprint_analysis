import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from utils.dashboard_support import load_dashboard_data, page_header, style_figure, kpi_row

st.set_page_config(page_title="Executive Summary", page_icon="📊", layout="wide")
df = load_dashboard_data()
page_header("Executive Overview", "A consolidated view of facility energy consumption, carbon performance and ESG indicators.")

co2 = df["CO2(tCO2)"]
usage = df["Usage_kWh"]
daily = df.groupby(df["Date"].dt.date)["CO2(tCO2)"].sum().reset_index() if "Date" in df.columns else pd.DataFrame()
avg_daily = daily["CO2(tCO2)"].mean() if not daily.empty else co2.mean()
intensity = (co2.sum() / usage.sum()) if usage.sum() else 0
pf = df["Lagging_Current_Power_Factor"].mean() if "Lagging_Current_Power_Factor" in df.columns else 0
esg_score = max(0, min(100, 60 * max(0, 100 - co2.mean()*100)/100 + 40 * min(1, max(0, pf))))
threshold = usage.median() * 1.5
alerts = int((usage > threshold).sum())

kpi_row([
    ("Total emissions", f"{co2.sum():,.2f} tCO₂", "Sum of recorded CO₂ emissions"),
    ("Average daily emissions", f"{avg_daily:,.2f} tCO₂", "Average across recorded dates"),
    ("Energy consumption", f"{usage.sum():,.0f} kWh", "Total recorded energy use"),
    ("Carbon intensity", f"{intensity:.4f}", "Total CO₂ divided by total energy"),
    ("ESG indicator", f"{esg_score:.1f}/100", "Illustrative score based on emissions and lagging power factor")
])
st.subheader("Performance at a glance")
left, right = st.columns([1, 2])
with left:
    gauge = go.Figure(go.Indicator(mode="gauge+number", value=esg_score, number={"suffix": "/100"},
        title={"text":"Indicative ESG score"}, gauge={"axis":{"range":[0,100]},
        "bar":{"color":"#F28C28"}, "steps":[{"range":[0,40],"color":"#FCE5E3"},{"range":[40,70],"color":"#FFF1D6"},{"range":[70,100],"color":"#DDF3E8"}]}))
    st.plotly_chart(style_figure(gauge, 330), use_container_width=True)
with right:
    if not daily.empty:
        fig = px.line(daily, x="Date", y="CO2(tCO2)", markers=True, title="Daily carbon emissions")
        st.plotly_chart(style_figure(fig), use_container_width=True)
    else:
        st.info("Add a Date column to view the daily emissions trend.")
a, b = st.columns(2)
with a:
    load = df.groupby("Load_Type", as_index=False)["CO2(tCO2)"].sum().sort_values("CO2(tCO2)", ascending=False)
    st.plotly_chart(style_figure(px.pie(load, names="Load_Type", values="CO2(tCO2)", hole=.55, title="Emissions by load type")), use_container_width=True)
with b:
    load_energy = df.groupby("Load_Type", as_index=False)["Usage_kWh"].mean()
    st.plotly_chart(style_figure(px.bar(load_energy, x="Load_Type", y="Usage_kWh", color="Load_Type", title="Average energy use by load type")), use_container_width=True)
st.subheader("Operational alerts")
high = df.loc[usage > threshold]
if high.empty:
    st.success("No records exceeded the current high-usage screening threshold.")
else:
    st.warning(f"{len(high):,} records are above 1.5× median energy usage.")
    cols = [c for c in ["Date","Usage_kWh","CO2(tCO2)","Load_Type"] if c in high.columns]
    st.dataframe(high[cols].head(25), use_container_width=True, hide_index=True)
if not load.empty:
    st.subheader("Executive insights")
    peak_load = load.iloc[0]["Load_Type"]
    insight_cols = st.columns(3)
    insight_cols[0].info(f"**Highest-emitting load:** {peak_load}")
    insight_cols[1].info(f"**High-usage records:** {alerts:,}")
    insight_cols[2].info(f"**Carbon intensity:** {intensity:.4f} tCO₂/kWh")
with st.expander("View dataset sample"):
    st.dataframe(df.head(10), use_container_width=True, hide_index=True)
