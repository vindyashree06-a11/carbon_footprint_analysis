import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils.dashboard_support import load_dashboard_data, page_header, style_figure, kpi_row

st.set_page_config(page_title="ESG Dashboard",page_icon="🌱",layout="wide")
df=load_dashboard_data()
page_header("ESG Performance Dashboard","Monitor environmental indicators and review practical improvement priorities.")
total=df["CO2(tCO2)"].sum()
energy=df["Usage_kWh"].sum()
mean_co2=df["CO2(tCO2)"].mean()
pf=df["Lagging_Current_Power_Factor"].mean() if "Lagging_Current_Power_Factor" in df.columns else 0
emission_component=max(0,min(100,100-mean_co2*100))
power_component=max(0,min(100,pf))
score=round(.6*emission_component+.4*power_component,1)
status="On track" if score>=85 else "Needs attention" if score>=65 else "Priority action"
intensity=total/energy if energy else 0
kpi_row([("Indicative ESG score",f"{score:.1f}/100","Illustrative project metric, not a certified ESG rating"),("Total CO₂",f"{total:,.2f} tCO₂",None),("Energy consumption",f"{energy:,.0f} kWh",None),("Performance status",status,None)])
c1,c2=st.columns([1,1.5])
with c1:
    fig=go.Figure(go.Indicator(mode="gauge+number",value=score,number={"suffix":"/100"},title={"text":"Indicative ESG score"},gauge={"axis":{"range":[0,100]},"bar":{"color":"#F28C28"},"steps":[{"range":[0,65],"color":"#FCE5E3"},{"range":[65,85],"color":"#FFF1D6"},{"range":[85,100],"color":"#DDF3E8"}]}))
    st.plotly_chart(style_figure(fig,330),use_container_width=True)
with c2:
    components=pd.DataFrame({"Component":["Emissions component","Power-factor component"],"Score":[emission_component,power_component]})
    st.plotly_chart(style_figure(px.bar(components,x="Component",y="Score",range_y=[0,100],color="Component",title="Score components")),use_container_width=True)
st.subheader("Environmental indicators")
kpi_row([("Carbon intensity",f"{intensity:.5f} tCO₂/kWh",None),("Average power factor",f"{pf:.4f}",None),("Average emissions per record",f"{mean_co2:.5f} tCO₂",None)])
st.subheader("Recommended improvement areas")
recommendations=[
("Energy efficiency","Review high-consumption operating periods and compare energy use across load types."),
("Power quality","Monitor lagging and leading power factors; investigate reactive power patterns."),
("Carbon reduction","Prioritize the load category with the highest total CO₂ contribution."),
("Renewable transition","Model renewable adoption scenarios before setting a facility reduction target.")
]
for title,detail in recommendations:
    st.markdown(f"**{title}** — {detail}")
st.caption("The ESG score is a simplified analytical indicator derived from the uploaded dataset. It is not an audited ESG disclosure, regulatory assessment or external certification.")
