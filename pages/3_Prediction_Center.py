from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import joblib
import plotly.express as px
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

st.set_page_config(page_title='Prediction Center', page_icon='🤖', layout='wide')
ROOT = Path(__file__).resolve().parents[1]
NAVY, ORANGE = '#10243D', '#F97316'
css = ROOT / 'assets' / 'style.css'
if css.is_file():
    st.markdown('<style>' + css.read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.caption('MACHINE LEARNING / PREDICTIVE INTELLIGENCE')
st.title('Carbon Emission Prediction Center')
st.write('Compare regression models and estimate emissions from operational parameters.')

features = ['Usage_kWh', 'Lagging_Current_Reactive.Power_kVarh', 'Leading_Current_Reactive_Power_kVarh', 'Lagging_Current_Power_Factor', 'Leading_Current_Power_Factor', 'NSM']
target = 'CO2(tCO2)'
try:
    uploaded = st.session_state.get('dataset')
    df = uploaded.copy() if isinstance(uploaded, pd.DataFrame) else pd.read_csv(ROOT / 'data' / 'Steel_industry_data.csv')
except Exception as e:
    st.error(f'Dataset load error: {e}')
    st.stop()
missing = [c for c in features + [target] if c not in df.columns]
if missing:
    st.error(f'Missing columns: {missing}')
    st.stop()
data = df[features + [target]].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan).dropna()
if len(data) < 10:
    st.error('At least 10 valid records are required for training and evaluation.')
    st.stop()

@st.cache_resource(show_spinner='Training and evaluating regression models...')
def train_models(data):
    X_train, X_test, y_train, y_test = train_test_split(data[features], data[target], test_size=0.2, random_state=42)
    candidates = {'Linear Regression': LinearRegression(), 'Random Forest': RandomForestRegressor(n_estimators=200, random_state=42), 'Gradient Boosting': GradientBoostingRegressor(random_state=42)}
    fitted, rows = {}, []
    for name, estimator in candidates.items():
        pipe = Pipeline([('scaler', StandardScaler()), ('model', estimator)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        fitted[name] = pipe
        rows.append({'Model': name, 'R²': r2_score(y_test, preds), 'MAE': mean_absolute_error(y_test, preds), 'RMSE': np.sqrt(mean_squared_error(y_test, preds))})
    results = pd.DataFrame(rows).sort_values('R²', ascending=False).reset_index(drop=True)
    return fitted, results

try:
    models, results = train_models(data)
except Exception as e:
    st.error(f'Model training failed: {e}')
    st.stop()
best_name = results.iloc[0]['Model']
try:
    path = ROOT / 'models' / 'best_carbon_model.pkl'
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models[best_name], path)
except Exception as e:
    st.warning(f'Model could not be saved to disk: {e}. Predictions remain available.')
st.success(f'Best model: {best_name} | R² = {results.iloc[0]["R²"]:.4f}')
st.subheader('Model performance')
selected = st.selectbox('Prediction model', results['Model'].tolist())
metrics = results.loc[results['Model'] == selected].iloc[0]
a, b, c = st.columns(3)
a.metric('R² score', f'{metrics["R²"]:.4f}')
b.metric('MAE (tCO₂)', f'{metrics["MAE"]:.6f}')
c.metric('RMSE (tCO₂)', f'{metrics["RMSE"]:.6f}')
with st.expander('Compare all three models', expanded=True):
    fig = px.bar(results, x='Model', y='R²', color='Model', color_discrete_sequence=[ORANGE, NAVY, '#64748B'])
    fig.update_layout(template='plotly_white', height=320, showlegend=False, margin=dict(l=20,r=20,t=20,b=20))
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(results, hide_index=True, use_container_width=True)
    st.caption('Metrics use the same random 20% holdout. They do not establish future forecasting accuracy.')

st.subheader('Operational parameters')
labels = ['Energy usage (kWh)', 'Lagging reactive power (kVarh)', 'Leading reactive power (kVarh)', 'Lagging power factor', 'Leading power factor', 'NSM (seconds since midnight)']
with st.form('prediction_form'):
    cols = st.columns(3)
    values = []
    for i, (feature, label) in enumerate(zip(features, labels)):
        with cols[i % 3]:
            values.append(st.number_input(label, value=float(data[feature].median()), format='%.4f', key='prediction_' + feature))
    intervals = st.number_input('Operating intervals per day (for projections)', min_value=1, max_value=86400, value=96, step=1, help='96 assumes 15-minute records and continuous operation. Adjust to your dataset and schedule.')
    submitted = st.form_submit_button('Predict CO₂ emissions', use_container_width=True)
if submitted:
    if not np.isfinite(values).all() or values[0] < 0 or not 0 <= values[5] < 86400:
        st.error('Enter finite values, nonnegative energy usage and NSM between 0 and 86399.')
    else:
        sample = pd.DataFrame([values], columns=features)
        prediction = float(models[selected].predict(sample)[0])
        outside = [label for feature, label, value in zip(features, labels, values) if value < data[feature].min() or value > data[feature].max()]
        if outside:
            st.warning('Outside training data range: ' + ', '.join(outside) + '. Prediction may be unreliable.')
        st.subheader('Prediction result')
        st.metric('Predicted emissions per record', f'{prediction:.6f} tCO₂')
        st.caption(f'Model: {selected}')
        if prediction < 0:
            st.warning('The model returned a negative emission estimate. This is physically questionable; projections are withheld.')
        else:
            st.subheader('Constant-operation projections')
            a, b, c = st.columns(3)
            a.metric('1 day', f'{prediction * intervals:,.6f} tCO₂')
            b.metric('7 days', f'{prediction * intervals * 7:,.6f} tCO₂')
            c.metric('30 days', f'{prediction * intervals * 30:,.6f} tCO₂')
            st.caption('Assumes identical emissions for every operating interval. These are scenario estimates, not time-series forecasts.')
st.divider()
st.caption('Steel Industry Carbon Footprint & ESG Analytics Platform')
