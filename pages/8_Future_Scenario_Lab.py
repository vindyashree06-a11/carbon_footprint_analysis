from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title='Future Scenario Lab', layout='wide')
ROOT = Path(__file__).resolve().parents[1]
css = ROOT / 'assets' / 'style.css'
if css.exists():
    st.markdown('<style>' + css.read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.title('Future Scenario Lab')
st.caption('STRATEGIC PLANNING / WHAT-IF ANALYSIS')
st.info('Explore illustrative scenarios, not validated forecasts or regulatory ESG ratings.')
try:
    uploaded = st.session_state.get('dataset')
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')
except Exception as exc:
    st.error(f'Unable to load dataset: {exc}')
    st.stop()
cols = ['Usage_kWh', 'CO2(tCO2)']
if not set(cols).issubset(df.columns):
    st.error('Required columns: ' + ', '.join(cols))
    st.stop()
clean = df[cols].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
clean = clean[(clean >= 0).all(axis=1)]
if clean.empty or clean['Usage_kWh'].mean() <= 0:
    st.error('A valid dataset with positive average energy usage is required.')
    st.stop()
st.caption(f'Baseline: {len(clean):,} valid records; {len(df)-len(clean):,} excluded. Values are averages per observation.')
base_usage, base_co2 = clean.mean()
st.sidebar.header('Scenario controls')
energy_change = st.sidebar.slider('Energy Usage Change (%)', -50, 100, 0)
production_growth = st.sidebar.slider('Production Growth (%)', 0, 100, 0)
renewable = st.sidebar.slider('Renewable Adoption (%)', 0, 100, 0)
with st.sidebar.expander('Engineering assumptions (not modelled)'):
    power_factor_change = st.slider('Power Factor Change (%)', -20, 20, 0)
    reactive_change = st.slider('Reactive Power Change (%)', -50, 50, 0)
    st.caption('Recorded in the report only. No validated relationship with emissions is available.')
future_usage = base_usage * (1 + energy_change/100) * (1 + production_growth/100)
future_co2 = base_co2 * (future_usage/base_usage) * (1 - renewable/100 * 0.5)
score = lambda co2: max(0, min(100, 100 - co2 * 100))
projected_esg = score(future_co2)
savings = base_co2 - future_co2
c1,c2,c3,c4 = st.columns(4)
c1.metric('Projected energy (kWh)', f'{future_usage:,.2f}', f'{future_usage-base_usage:+.2f}', delta_color='inverse')
c2.metric('Projected CO₂ (t)', f'{future_co2:.4f}', f'{future_co2-base_co2:+.4f}', delta_color='inverse')
c3.metric('Environmental score / 100', f'{projected_esg:.1f}', f'{projected_esg-score(base_co2):+.1f}')
c4.metric('CO₂ avoided (t)', f'{savings:+.4f}')
st.subheader('Baseline versus scenario')
a,b = st.columns(2)
for panel, title, baseline, future, unit in [(a,'Energy consumption',base_usage,future_usage,'kWh'),(b,'Carbon emissions',base_co2,future_co2,'tCO₂')]:
    chart_data = pd.DataFrame({'Scenario':['Baseline','Projected'], 'Value':[baseline,future]})
    fig = px.bar(chart_data,x='Scenario',y='Value',color='Scenario',color_discrete_map={'Baseline':'#10243D','Projected':'#F97316'},title=title,labels={'Value':unit})
    fig.update_layout(showlegend=False, paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)')
    panel.plotly_chart(fig,use_container_width=True)
st.subheader('Scenario insights')
if savings > 0:
    st.success('Under these assumptions, emissions decrease relative to baseline.')
elif savings < 0:
    st.warning('Under these assumptions, emissions increase. Explore lower energy usage or greater renewable adoption.')
else:
    st.info('Projected emissions equal baseline emissions.')
st.write('Validate energy efficiency and renewable assumptions with plant measurements before making operational decisions.')
with st.expander('Calculation methodology'):
    st.write('Projected energy = baseline energy × energy change multiplier × production growth multiplier.')
    st.write('Projected CO₂ = baseline CO₂ × projected/baseline energy × (1 − 0.5 × renewable adoption fraction). The 0.5 coefficient is inherited from the original illustrative model, not an independently validated factor.')
    st.write('Environmental score = 100 − 100 × projected average CO₂ in tonnes, bounded to 0–100. This is an internal heuristic, not a comprehensive ESG score.')
report = pd.DataFrame([{'valid_records':len(clean),'baseline_usage_kWh':base_usage,'projected_usage_kWh':future_usage,'baseline_CO2_t':base_co2,'projected_CO2_t':future_co2,'avoided_CO2_t':savings,'environmental_score':projected_esg,'energy_change_pct':energy_change,'production_growth_pct':production_growth,'renewable_adoption_pct':renewable,'power_factor_change_pct_not_modelled':power_factor_change,'reactive_change_pct_not_modelled':reactive_change}])
st.download_button('Download scenario report',report.to_csv(index=False).encode('utf-8'),file_name='scenario_report.csv',mime='text/csv')
