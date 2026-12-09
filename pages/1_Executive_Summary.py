import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from utils.dashboard_support import load_dashboard_data, page_header, style_figure, kpi_row

st.set_page_config(page_title='Executive Summary', page_icon='📊', layout='wide')
css = Path(__file__).resolve().parents[1] / 'assets' / 'style.css'
if css.exists():
    st.markdown(f'<style>{css.read_text(encoding="utf-8")}</style>', unsafe_allow_html=True)

NAVY = '#10243D'
ORANGE = '#F97316'
PALETTE = [NAVY, ORANGE, '#64748B', '#FDBA74']
page_header('Executive Overview', 'Industrial energy, carbon performance and environmental indicators.')
df = load_dashboard_data()
if not isinstance(df, pd.DataFrame) or df.empty:
    st.info('Load a dataset to view the executive summary.')
    st.stop()
required = ['CO2(tCO2)', 'Usage_kWh']
missing = [c for c in required if c not in df.columns]
if missing:
    st.error('Missing required columns: ' + ', '.join(missing))
    st.stop()
df = df.copy()
for col in required + ['Lagging_Current_Power_Factor']:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')
co2 = df['CO2(tCO2)']
usage = df['Usage_kWh']
if co2.dropna().empty or usage.dropna().empty:
    st.error('The dataset needs valid numeric energy and emissions readings.')
    st.stop()
daily = pd.DataFrame()
if 'Date' in df.columns:
    if not pd.api.types.is_datetime64_any_dtype(df['Date']):
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce', dayfirst=True)
    daily = df.groupby(df['Date'].dt.date)['CO2(tCO2)'].sum(min_count=1).reset_index()
avg_daily = daily['CO2(tCO2)'].mean() if not daily.empty else None
intensity = co2.sum() / usage.sum() if usage.sum() else None
pf = df['Lagging_Current_Power_Factor'].mean() if 'Lagging_Current_Power_Factor' in df.columns else 0
esg_score = max(0, min(100, 60 * max(0, 100 - co2.mean()*100)/100 + 40 * min(1, max(0, pf))))
threshold = usage.median() * 1.5
high = df.loc[usage > threshold]
alerts = len(high)
intensity_text = f'{intensity:.4f}' if intensity is not None else 'Unavailable'

st.caption(f'EXECUTIVE DASHBOARD  /  {len(df):,} DATA RECORDS')
st.subheader('Key performance indicators')
kpi_row([
    ('Total emissions', f'{co2.sum():,.2f} tCO₂', 'Recorded emissions'),
    ('Average daily emissions', f'{avg_daily:,.2f} tCO₂' if avg_daily is not None and pd.notna(avg_daily) else 'Unavailable', 'Average across recorded dates'),
    ('Energy consumption', f'{usage.sum():,.0f} kWh', 'Total recorded energy'),
    ('Carbon intensity', intensity_text, 'tCO₂ per kWh'),
    ('ESG indicator', f'{esg_score:.1f}/100', 'Illustrative score')
])
st.divider()

def chart(fig, height=330):
    fig = style_figure(fig, height)
    fig.update_layout(font_color=NAVY, paper_bgcolor='#FFFFFF', plot_bgcolor='#FFFFFF', margin=dict(l=20,r=20,t=55,b=20))
    st.plotly_chart(fig, use_container_width=True)

st.subheader('Environmental performance')
left, right = st.columns([1, 2], gap='large')
with left:
    gauge = go.Figure(go.Indicator(mode='gauge+number', value=esg_score, number={'suffix':'/100'}, title={'text':'Indicative ESG score'}, gauge={'axis':{'range':[0,100]}, 'bar':{'color':ORANGE}, 'steps':[{'range':[0,40],'color':'#FCE5E3'},{'range':[40,70],'color':'#FFF1D6'},{'range':[70,100],'color':'#DDF3E8'}]}))
    chart(gauge)
    st.caption('Illustrative internal indicator; not an audited ESG rating.')
with right:
    if not daily.empty:
        fig = px.line(daily, x='Date', y='CO2(tCO2)', title='Daily carbon emissions', labels={'CO2(tCO2)':'Emissions (tCO₂)'}, color_discrete_sequence=[ORANGE])
        fig.update_traces(line_width=2.5)
        chart(fig)
    else:
        st.info('Valid dates are required for the daily emissions trend.')

st.subheader('Load performance')
load = pd.DataFrame()
if 'Load_Type' in df.columns:
    load = df.groupby('Load_Type', as_index=False)['CO2(tCO2)'].sum().sort_values('CO2(tCO2)', ascending=False)
    load_energy = df.groupby('Load_Type', as_index=False)['Usage_kWh'].mean()
    a, b = st.columns(2, gap='large')
    with a:
        if not load.empty and load['CO2(tCO2)'].ge(0).all() and load['CO2(tCO2)'].sum() > 0:
            chart(px.pie(load, names='Load_Type', values='CO2(tCO2)', hole=.65, title='Emissions by load type', color_discrete_sequence=PALETTE))
        else:
            chart(px.bar(load, x='Load_Type', y='CO2(tCO2)', title='Emissions by load type', color_discrete_sequence=[NAVY]))
    with b:
        chart(px.bar(load_energy, x='Load_Type', y='Usage_kWh', color='Load_Type', title='Average energy use by load type', color_discrete_sequence=PALETTE, labels={'Usage_kWh':'Energy (kWh)'}))
else:
    st.info('Load_Type is required for load performance charts.')

st.divider()
st.subheader('Executive insights')
a, b, c = st.columns(3)
a.metric('Highest-emitting load', str(load.iloc[0]['Load_Type']) if not load.empty else 'Unavailable')
b.metric('High-usage records', f'{alerts:,}')
c.metric('Carbon intensity', intensity_text, help='tCO₂ per kWh')
st.subheader('Operational alerts')
st.caption(f'High-usage screening threshold: {threshold:,.2f} kWh (1.5× median usage).')
if high.empty:
    st.success('No records exceeded the current high-usage screening threshold.')
else:
    st.warning(f'{alerts:,} records exceeded the screening threshold. These are screening flags, not confirmed anomalies.')
    cols = [c for c in ['Date','Usage_kWh','CO2(tCO2)','Load_Type'] if c in high.columns]
    st.dataframe(high[cols].head(25), use_container_width=True, hide_index=True)
    st.caption(f'Showing {min(25, alerts)} of {alerts:,} flagged records.')
with st.expander('View dataset sample'):
    st.dataframe(df.head(10), use_container_width=True, hide_index=True)
st.caption('STEEL ESG  /  Environmental performance analytics')
