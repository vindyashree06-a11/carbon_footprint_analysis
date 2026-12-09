from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title='Executive Summary', page_icon='📊', layout='wide')
ROOT = Path(__file__).resolve().parents[1]
NAVY, ORANGE = '#10243D', '#F97316'
PALETTE = [NAVY, ORANGE, '#64748B', '#60A5FA']
css = ROOT / 'assets' / 'style.css'
if css.exists():
    st.markdown(f'<style>{css.read_text(encoding="utf-8")}</style>', unsafe_allow_html=True)

st.caption('STEEL ESG / EXECUTIVE INTELLIGENCE')
st.title('Executive Summary')
st.markdown('Enterprise ESG & Carbon Intelligence Dashboard')

@st.cache_data
def load_data():
    return pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')

uploaded = st.session_state.get('dataset')
try:
    if isinstance(uploaded, pd.DataFrame) and not uploaded.empty:
        df = uploaded.copy()
        st.caption('Data source: uploaded dataset')
    else:
        df = load_data().copy()
        st.caption('Data source: Steel_industry_data.csv')
except Exception as exc:
    st.error(f'Could not load dataset: {exc}')
    st.stop()

required = ['CO2(tCO2)', 'Usage_kWh', 'Lagging_Current_Power_Factor',
            'Lagging_Current_Reactive.Power_kVarh', 'Leading_Current_Reactive_Power_kVarh',
            'Date', 'Load_Type', 'Day_of_week']
missing = [c for c in required if c not in df.columns]
if missing:
    st.error('Missing columns: ' + ', '.join(missing))
    st.stop()
df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce', format='mixed')
df = df.sort_values('Date').drop_duplicates()
for c in required[:5]:
    df[c] = pd.to_numeric(df[c], errors='coerce')
df = df.fillna(df.select_dtypes(include=np.number).median())
if df.empty or df[required[:5]].isna().any().any():
    st.error('Dataset has no usable observations or contains an entirely missing numeric column.')
    st.stop()
df['Carbon_Intensity'] = df['CO2(tCO2)'] / (df['Usage_kWh'] + 1)
df['Total_Reactive_Power'] = df['Lagging_Current_Reactive.Power_kVarh'] + df['Leading_Current_Reactive_Power_kVarh']
daily = df.groupby(df['Date'].dt.date)['CO2(tCO2)'].sum().reset_index()
total_emissions = df['CO2(tCO2)'].sum()
avg_daily_emission = daily['CO2(tCO2)'].mean()
total_energy = df['Usage_kWh'].sum()
avg_carbon_intensity = df['Carbon_Intensity'].mean()
emission_score = max(0, 100 - df['CO2(tCO2)'].mean() * 100)
efficiency_score = min(100, df['Lagging_Current_Power_Factor'].mean())
esg_score = round(emission_score * .6 + efficiency_score * .4, 2)
usage_threshold = df['Usage_kWh'].median() * 1.5
alert_df = df[df['Usage_kWh'] > usage_threshold]
alerts = len(alert_df)

def chart(fig, height=350):
    fig.update_layout(template='plotly_white', height=height, font=dict(color=NAVY),
                      margin=dict(l=20, r=20, t=55, b=25), legend_title_text='')
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader('Key performance indicators')
metrics = [('Total emissions', f'{total_emissions:,.2f} tCO₂'),
           ('Avg daily emissions', f'{avg_daily_emission:,.2f} tCO₂' if pd.notna(avg_daily_emission) else 'Unavailable'),
           ('Energy usage', f'{total_energy:,.0f} kWh'),
           ('Carbon intensity', f'{avg_carbon_intensity:.4f}'),
           ('Indicative ESG score', f'{esg_score:.0f}/100')]
for col, (label, value) in zip(st.columns(5), metrics):
    col.metric(label, value)
st.caption('Carbon intensity uses the existing mean of CO₂ / (energy + 1) formula.')

st.subheader('Environmental performance')
left, right = st.columns([1, 2])
with left:
    gauge = go.Figure(go.Indicator(mode='gauge+number', value=esg_score,
        title={'text': 'Indicative ESG score'}, number={'suffix': '/100'},
        gauge={'axis': {'range': [0, 100]}, 'bar': {'color': ORANGE, 'thickness': .3},
               'steps': [{'range': [0, 40], 'color': '#FCE5E3'},
                         {'range': [40, 70], 'color': '#FFF1D6'},
                         {'range': [70, 100], 'color': '#DDF3E8'}]}))
    chart(gauge)
    st.caption('Illustrative internal indicator, not an audited ESG rating.')
with right:
    if daily.empty:
        st.info('No valid dates available for daily analysis.')
    else:
        chart(px.line(daily, x='Date', y='CO2(tCO2)', title='Daily carbon emissions', color_discrete_sequence=[ORANGE]))

st.subheader('Load performance')
load_summary = df.groupby('Load_Type')['CO2(tCO2)'].sum().reset_index()
usage_summary = df.groupby('Load_Type')['Usage_kWh'].mean().reset_index()
left, right = st.columns(2)
with left:
    if not load_summary.empty and (load_summary['CO2(tCO2)'] >= 0).all() and load_summary['CO2(tCO2)'].sum() > 0:
        chart(px.pie(load_summary, values='CO2(tCO2)', names='Load_Type', hole=.58, title='Emission contribution by load type', color_discrete_sequence=PALETTE))
    else:
        st.info('No suitable positive emissions totals for a contribution chart.')
with right:
    chart(px.bar(usage_summary, x='Load_Type', y='Usage_kWh', title='Average energy usage', color_discrete_sequence=[NAVY]))

st.subheader('Monthly carbon analysis')
monthly = df.groupby(df['Date'].dt.to_period('M'))['CO2(tCO2)'].sum().reset_index()
monthly['Date'] = monthly['Date'].astype(str)
if monthly.empty:
    st.info('No valid dates available for monthly analysis.')
else:
    chart(px.bar(monthly, x='Date', y='CO2(tCO2)', title='Monthly emissions', color_discrete_sequence=[ORANGE]))

st.subheader('Operational alerts')
st.caption(f'High-usage screening threshold: {usage_threshold:,.2f} kWh (1.5 × median).')
if alerts:
    st.warning(f'{alerts:,} high-energy records detected.')
    st.dataframe(alert_df[['Date', 'Usage_kWh', 'CO2(tCO2)', 'Load_Type']].head(20), use_container_width=True, hide_index=True)
else:
    st.success('No records exceed the current screening threshold.')

st.subheader('Executive insights')
peak = df.groupby('Day_of_week')['Usage_kWh'].mean().dropna()
top_load = load_summary.sort_values('CO2(tCO2)', ascending=False)
a, b, c = st.columns(3)
a.info('**Highest-emitting load**\n\n' + (str(top_load.iloc[0]['Load_Type']) if not top_load.empty else 'Unavailable'))
b.info('**Peak average energy day**\n\n' + (str(peak.idxmax()) if not peak.empty else 'Unavailable'))
c.info(f'**High-energy records**\n\n{alerts:,}')
st.caption('Insights are calculated from dataset statistics, not generated by an AI model.')
with st.expander('Dataset snapshot'):
    st.dataframe(df.head(), use_container_width=True, hide_index=True)
st.divider()
st.caption('Steel Industry Carbon Footprint & ESG Analytics Platform v2.0')
