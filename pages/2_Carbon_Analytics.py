import streamlit as st
import pandas as pd
import plotly.express as px
from utils.dashboard_support import load_dashboard_data, page_header, style_figure, kpi_row

st.set_page_config(page_title="Carbon Analytics", page_icon="🌍", layout="wide")
df = load_dashboard_data()
page_header("Carbon Analytics", "Explore emissions trends, intensity and load-type contributions.")

if "Date" in df.columns and df["Date"].notna().any():
    min_d, max_d = df["Date"].min().date(), df["Date"].max().date()
    c1,c2 = st.columns(2)
    start = c1.date_input("From", min_d, min_value=min_d, max_value=max_d)
    end = c2.date_input("To", max_d, min_value=min_d, max_value=max_d)
    if start > end:
        st.error("The start date must be on or before the end date.")
        st.stop()
    data = df[df["Date"].dt.date.between(start, end)].copy()
else:
    st.info("Date filtering is unavailable because the dataset has no valid Date values.")
    data = df.copy()
if data.empty:
    st.warning("No records are available for the selected date range.")
    st.stop()
co2 = data["CO2(tCO2)"]
usage = data["Usage_kWh"]
daily = data.groupby(data["Date"].dt.date)["CO2(tCO2)"].sum().reset_index() if "Date" in data.columns and data["Date"].notna().any() else pd.DataFrame()
avg_daily = daily["CO2(tCO2)"].mean() if not daily.empty else co2.mean()
intensity = co2.sum()/usage.sum() if usage.sum() else 0
kpi_row([("Emissions",f"{co2.sum():,.2f} tCO₂",None),("Average daily",f"{avg_daily:,.2f} tCO₂",None),("Energy",f"{usage.sum():,.0f} kWh",None),("Carbon intensity",f"{intensity:.5f}",None)])
st.subheader("Emissions trend")
if not daily.empty:
    daily["7-day average"] = daily["CO2(tCO2)"].rolling(7,min_periods=1).mean()
    fig=px.line(daily,x="Date",y=["CO2(tCO2)","7-day average"],markers=True)
    st.plotly_chart(style_figure(fig),use_container_width=True)
else:
    st.info("A valid Date column is required for trend analysis.")
c1,c2=st.columns(2)
with c1:
    load=data.groupby("Load_Type",as_index=False)["CO2(tCO2)"].sum()
    st.plotly_chart(style_figure(px.pie(load,names="Load_Type",values="CO2(tCO2)",hole=.5,title="Emission contribution")),use_container_width=True)
with c2:
    st.plotly_chart(style_figure(px.box(data,x="Load_Type",y="Carbon_Intensity",color="Load_Type",title="Carbon intensity distribution")),use_container_width=True)
st.subheader("Monthly emissions")
if not daily.empty:
    monthly=data.dropna(subset=["Date"]).groupby(data["Date"].dt.to_period("M"))["CO2(tCO2)"].sum().reset_index()
    monthly["Month"]=monthly["Date"].astype(str)
    st.plotly_chart(style_figure(px.bar(monthly,x="Month",y="CO2(tCO2)",title="Monthly CO₂ emissions")),use_container_width=True)
c1,c2=st.columns(2)
with c1:
    st.plotly_chart(style_figure(px.histogram(data,x="CO2(tCO2)",nbins=40,title="Emission distribution")),use_container_width=True)
with c2:
    reactive="Lagging_Current_Reactive.Power_kVarh"
    if reactive in data.columns:
        st.plotly_chart(style_figure(px.scatter(data,x=reactive,y="CO2(tCO2)",color="Load_Type",title="Reactive power and emissions")),use_container_width=True)
st.caption("Annualized emissions are a simple run-rate estimate based on the selected period; they are not a forecast.")
if not daily.empty:
    st.metric("Annualized run-rate",f"{avg_daily*365:,.2f} tCO₂")
