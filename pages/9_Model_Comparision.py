from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor

st.set_page_config(page_title='Model Comparison', layout='wide')
ROOT = Path(__file__).resolve().parents[1]
NAVY, ORANGE = '#10243D', '#F97316'
css = ROOT / 'assets' / 'style.css'
if css.is_file():
    st.markdown('<style>' + css.read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.caption('MACHINE LEARNING / PERFORMANCE BENCHMARK')
st.title('Model Comparison Center')
st.markdown('Compare five regression models for industrial CO₂ prediction.')
features = ['Usage_kWh', 'Lagging_Current_Reactive.Power_kVarh',
            'Leading_Current_Reactive_Power_kVarh', 'Lagging_Current_Power_Factor',
            'Leading_Current_Power_Factor', 'NSM']
target = 'CO2(tCO2)'
try:
    uploaded = st.session_state.get('dataset')
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')
except Exception as exc:
    st.error(f'Unable to load dataset: {exc}')
    st.stop()
missing = [c for c in features + [target] if c not in df.columns]
if missing:
    st.error('Missing required columns: ' + ', '.join(missing))
    st.stop()
clean = df[features + [target]].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
if len(clean) < 10 or clean[target].nunique() < 2:
    st.error('At least 10 valid records and a varying CO₂ target are required.')
    st.stop()
st.caption(f'{len(clean):,} valid records | {len(df)-len(clean):,} excluded | 80% training / 20% testing')

@st.cache_data(show_spinner=False, max_entries=3)
def benchmark(data):
    X_train, X_test, y_train, y_test = train_test_split(data[features], data[target], test_size=0.2, random_state=42)
    models = {'Linear Regression': LinearRegression(), 'Ridge': Ridge(), 'Lasso': Lasso(),
              'Random Forest': RandomForestRegressor(random_state=42),
              'Gradient Boosting': GradientBoostingRegressor(random_state=42)}
    rows, predictions, failures = [], {}, []
    for name, model in models.items():
        try:
            model.fit(X_train, y_train)
            pred = model.predict(X_test)
            rows.append([name, r2_score(y_test, pred), mean_absolute_error(y_test, pred), np.sqrt(mean_squared_error(y_test, pred))])
            predictions[name] = pd.DataFrame({'Actual': y_test.to_numpy(), 'Predicted': pred})
        except Exception as exc:
            failures.append(f'{name}: {exc}')
    return pd.DataFrame(rows, columns=['Model', 'R2', 'MAE', 'RMSE']).sort_values('R2', ascending=False), predictions, failures

with st.spinner('Training and evaluating regression models...'):
    results, predictions, failures = benchmark(clean)
for failure in failures:
    st.warning(failure)
if results.empty:
    st.error('No model completed evaluation.')
    st.stop()
best = results.iloc[0]
a,b,c,d = st.columns(4)
a.metric('Best model', best['Model'])
b.metric('R² score', f"{best['R2']:.4f}")
c.metric('MAE (tCO₂)', f"{best['MAE']:.5f}")
d.metric('RMSE (tCO₂)', f"{best['RMSE']:.5f}")
st.subheader('Model leaderboard')
st.dataframe(results.reset_index(drop=True).round(6), use_container_width=True)
st.download_button('Download performance report', results.to_csv(index=False), 'model_comparison.csv', 'text/csv')

def show_chart(fig):
    fig.update_layout(template='plotly_white', font_color=NAVY, margin=dict(l=15,r=15,t=45,b=15))
    st.plotly_chart(fig, use_container_width=True)

left,right = st.columns(2)
with left:
    show_chart(px.bar(results, x='Model', y='R2', title='R² comparison (higher is better)', color_discrete_sequence=[NAVY]))
with right:
    errors = results.melt(id_vars='Model', value_vars=['MAE','RMSE'], var_name='Metric', value_name='Error')
    show_chart(px.bar(errors, x='Model', y='Error', color='Metric', barmode='group', title='Prediction errors (lower is better)', color_discrete_sequence=[NAVY,ORANGE]))
st.subheader('Actual vs. predicted emissions')
selected = st.selectbox('Select model', results['Model'].tolist())
p = predictions[selected]
fig = px.scatter(p, x='Actual', y='Predicted', opacity=0.5, color_discrete_sequence=[NAVY], labels={'Actual':'Actual CO₂ (t)','Predicted':'Predicted CO₂ (t)'})
lo, hi = float(p.min().min()), float(p.max().max())
fig.add_shape(type='line', x0=lo, y0=lo, x1=hi, y1=hi, line=dict(color=ORANGE,dash='dash'))
show_chart(fig)
st.info(f"{best['Model']} achieved the highest R² on this test split. The dashed line represents perfect predictions.")
st.caption('This is a random holdout benchmark, not a chronological forecast or independent production validation. Selecting a winner on this split requires further validation on unseen data. Model defaults are retained from the original implementation.')
