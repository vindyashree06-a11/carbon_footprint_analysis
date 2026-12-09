from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title='Carbon Analytics', page_icon='🌍', layout='wide')
ROOT = Path(__file__).resolve().parents[1]
NAVY, ORANGE = '#10243D', '#F97316'
PALETTE = [NAVY, ORANGE, '#64748B', '#0D9488']
css = ROOT / 'assets' / 'style.css'
if css.exists():
    st.markdown('<style>' + css.read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.caption('STEEL INDUSTRY / ENVIRONMENTAL INTELLIGENCE')
st.title('Carbon Analytics')
st.caption('Monitor emissions, energy efficiency and operational carbon performance.')

@st.cache_data
def load_data():
    return pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')

try:
    uploaded = st.session_state.get('dataset')
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else load_data()
except Exception as e:
    st.error(f'Dataset load error: {e}')
    st.stop()

required = ['Date', 'CO2(tCO2)', 'Usage_kWh', 'Load_Type', 'Lagging_Current_Reactive.Power_kVarh']
missing = [c for c in required if c not in df.columns]
if missing:
    st.error('Missing required columns: ' + ', '.join(missing))
    st.stop()
if not pd.api.types.is_datetime64_any_dtype(df['Date']):
    df['Date'] = pd.to_datetime(df['Date'], dayfirst=True, errors='coerce', format='mixed')
df = df.dropna(subset=['Date']).drop_duplicates().copy()
for c in ['CO2(tCO2)', 'Usage_kWh', 'Lagging_Current_Reactive.Power_kVarh']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
numeric = df.select_dtypes(include=np.number).columns
df[numeric] = df[numeric].fillna(df[numeric].median())
df = df.dropna(subset=['CO2(tCO2)', 'Usage_kWh']).copy()
if df.empty:
    st.warning('No usable records in the dataset.')
    st.stop()
df['Load_Type'] = df['Load_Type'].fillna('Unknown').astype(str)
df['Carbon_Intensity'] = df['CO2(tCO2)'] / (df['Usage_kWh'] + 1)
df['Carbon_Intensity'] = df['Carbon_Intensity'].replace([np.inf, -np.inf], np.nan)

st.sidebar.header('Analytics filters')
first, last = df['Date'].min().date(), df['Date'].max().date()
start = st.sidebar.date_input('Start date', first, min_value=first, max_value=last)
end = st.sidebar.date_input('End date', last, min_value=first, max_value=last)
loads = sorted(df['Load_Type'].unique().tolist())
selected = st.sidebar.multiselect('Load types', loads, default=loads)
if start > end:
    st.warning('Start date must be before or equal to end date.')
    st.stop()
filtered = df.loc[(df['Date'].dt.date >= start) & (df['Date'].dt.date <= end) & df['Load_Type'].isin(selected)].copy()
if filtered.empty:
    st.warning('No records match your filters. Adjust the date range or load types.')
    st.stop()
st.caption(f'{len(filtered):,} records | {start:%d %b %Y} – {end:%d %b %Y}')

daily = filtered.groupby(filtered['Date'].dt.normalize())['CO2(tCO2)'].sum().reset_index().sort_values('Date')
daily['7DMA'] = daily['CO2(tCO2)'].rolling(7, min_periods=1).mean()
total = filtered['CO2(tCO2)'].sum()
avg = daily['CO2(tCO2)'].mean()
annualized = avg * 365
intensity = filtered['Carbon_Intensity'].mean()
load = filtered.groupby('Load_Type', as_index=False)['CO2(tCO2)'].sum().sort_values('CO2(tCO2)', ascending=False)

for col, (label, value) in zip(st.columns(4), [('Total emissions', f'{total:,.2f} tCO₂'), ('Average daily emissions', f'{avg:,.2f} tCO₂'), ('Annualized estimate', f'{annualized:,.2f} tCO₂'), ('Carbon intensity', f'{intensity:.4f}' if pd.notna(intensity) else 'Unavailable')]):
    col.metric(label, value)
st.caption('Annualized estimate = average recorded daily emissions × 365. Carbon intensity retains the original mean of CO₂ / (kWh + 1).')

def chart(fig, height=350):
    fig.update_layout(template='plotly_white', height=height, font=dict(color=NAVY), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(l=20,r=20,t=35,b=20), legend=dict(orientation='h', y=-0.22))
    st.plotly_chart(fig, use_container_width=True)

st.subheader('Emission performance')
fig = go.Figure()
fig.add_trace(go.Scatter(x=daily['Date'], y=daily['CO2(tCO2)'], name='Daily emissions', line=dict(color=ORANGE, width=2)))
fig.add_trace(go.Scatter(x=daily['Date'], y=daily['7DMA'], name='7-recorded-day moving average', line=dict(color=NAVY, width=3)))
fig.update_layout(xaxis_title='Date', yaxis_title='Emissions (tCO₂)')
chart(fig, 400)
left, right = st.columns(2)
with left:
    st.subheader('Load type contribution')
    if (load['CO2(tCO2)'] >= 0).all() and total > 0:
        chart(px.pie(load, names='Load_Type', values='CO2(tCO2)', hole=.55, color_discrete_sequence=PALETTE))
    else:
        chart(px.bar(load, x='Load_Type', y='CO2(tCO2)', color_discrete_sequence=[NAVY]))
with right:
    st.subheader('Carbon intensity by load')
    chart(px.box(filtered, x='Load_Type', y='Carbon_Intensity', color='Load_Type', color_discrete_sequence=PALETTE))
