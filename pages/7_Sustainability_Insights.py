from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title='Sustainability Insights', layout='wide')
ROOT = Path(__file__).resolve().parent.parent
NAVY, ORANGE = '#10243D', '#F97316'
CO2, ENERGY, LOAD = 'CO2(tCO2)', 'Usage_kWh', 'Load_Type'
css = ROOT / 'assets' / 'style.css'
if css.is_file():
    st.markdown('<style>' + css.read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.caption('ENVIRONMENTAL INTELLIGENCE / SUSTAINABILITY')
st.title('Sustainability Insights')
st.write('Understand emission drivers and explore carbon reduction targets.')

@st.cache_data
def load_default():
    return pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')

try:
    uploaded = st.session_state.get('dataset')
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else load_default()
except Exception as exc:
    st.error(f'Unable to load dataset: {exc}')
    st.stop()
required = [CO2, ENERGY, LOAD]
missing = [c for c in required if c not in df.columns]
if missing:
    st.error('Missing required columns: ' + ', '.join(missing))
    st.stop()
original_count = len(df)
for col in [CO2, ENERGY]:
    df[col] = pd.to_numeric(df[col], errors='coerce')
    df[col] = df[col].replace([float('inf'), float('-inf')], float('nan'))
df = df.dropna(subset=required)
df = df[(df[CO2] >= 0) & (df[ENERGY] >= 0)].copy()
if df.empty:
    st.warning('No valid records available for analysis.')
    st.stop()
st.caption(f"Source: {st.session_state.get('dataset_name', 'Uploaded dataset') if isinstance(uploaded, pd.DataFrame) else 'Steel_industry_data.csv'} | {len(df):,} valid records | {original_count-len(df):,} excluded")
total = float(df[CO2].sum())
energy = float(df[ENERGY].sum())
summary = df.groupby(LOAD, as_index=False).agg({CO2:'sum', ENERGY:'sum'}).sort_values(CO2, ascending=False)
summary['Emission share (%)'] = summary[CO2] / total * 100 if total > 0 else 0.0
summary['Carbon intensity (kg/kWh)'] = summary[CO2] * 1000 / summary[ENERGY].where(summary[ENERGY] > 0)
cols = st.columns(4)
cols[0].metric('Total CO₂', f'{total:,.2f} t')
cols[1].metric('Average CO₂ / record', f'{df[CO2].mean():,.4f} t')
cols[2].metric('Energy consumption', f'{energy:,.0f} kWh')
cols[3].metric('Carbon intensity', f'{total*1000/energy:.3f} kg/kWh' if energy > 0 else 'N/A')
st.divider()
st.subheader('Emission drivers')
a, b = st.columns(2)
fig = px.bar(summary, x=LOAD, y=CO2, title='Emission contribution by load type', color_discrete_sequence=[NAVY])
fig.update_layout(template='plotly_white', xaxis_title='Load type', yaxis_title='CO₂ (tonnes)')
a.plotly_chart(fig, use_container_width=True)
if total > 0:
    fig = px.pie(summary, names=LOAD, values=CO2, hole=.55, title='Share of total emissions', color_discrete_sequence=[NAVY, ORANGE, '#94A3B8'])
    fig.update_layout(template='plotly_white')
    b.plotly_chart(fig, use_container_width=True)
else:
    b.info('Emission shares are unavailable because total emissions are zero.')
st.subheader('Carbon reduction simulator')
st.caption('Hypothetical proportional reduction over the same dataset period; not a forecast or guaranteed saving.')
target = st.slider('Reduction target (%)', 0, 50, 20, 5)
savings = total * target / 100
left, right = st.columns(2)
left.metric('Potential CO₂ savings', f'{savings:,.2f} t')
right.metric('Target emissions', f'{total-savings:,.2f} t')
scenario = pd.DataFrame({'Scenario':['Current', 'Target'], 'CO₂ (tonnes)':[total,total-savings]})
fig = px.bar(scenario, x='Scenario', y='CO₂ (tonnes)', color='Scenario', color_discrete_map={'Current':NAVY,'Target':ORANGE})
fig.update_layout(template='plotly_white', showlegend=False)
st.plotly_chart(fig, use_container_width=True)
st.subheader('Data-driven sustainability recommendations')
if total > 0:
    top = summary.iloc[0]
    st.info(f"Prioritize investigation of {top[LOAD]}: it contributes {top['Emission share (%)']:.1f}% of recorded emissions. Review production volume before attributing this to inefficiency.")
else:
    st.info('No positive emissions recorded. Verify data completeness before setting reduction priorities.')
st.write('**Peak load management:** Review scheduling and avoid unnecessary simultaneous high-energy operations where practical.')
pf_col = 'Lagging_Current_Power_Factor'
if pf_col in df:
    pf = pd.to_numeric(df[pf_col], errors='coerce').dropna()
    pf = pf[pf.between(0,100)]
    if not pf.empty:
        st.write(f'**Power factor:** Mean recorded lagging power factor is {pf.mean():.2f} on the dataset scale. Investigate reactive power and correction opportunities with an electrical engineer.')
else:
    st.write('**Power factor:** Collect power factor measurements to evaluate reactive power correction opportunities.')
st.write('**Renewable integration:** Assess electricity sourcing, costs and verified emission factors before estimating renewable energy benefits.')
st.caption('Recommendations are rule-based and do not establish regulatory compliance or causal emission savings.')
st.subheader('Sustainability report')
st.dataframe(summary.round(4), use_container_width=True)
st.download_button('Download sustainability report (CSV)', summary.to_csv(index=False).encode('utf-8'), file_name='sustainability_report.csv', mime='text/csv')
