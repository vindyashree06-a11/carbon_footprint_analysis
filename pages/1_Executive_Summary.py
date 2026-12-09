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
