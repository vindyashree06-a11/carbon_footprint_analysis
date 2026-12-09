import streamlit as st
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
from utils.dashboard_support import load_dashboard_data, page_header, kpi_row

st.set_page_config(page_title="Prediction Center", page_icon="🤖", layout="wide")
df=load_dashboard_data()
page_header("Carbon Prediction Center","Train candidate regression models and estimate emissions from operating conditions.")
features=["Usage_kWh","Lagging_Current_Reactive.Power_kVarh","Leading_Current_Reactive_Power_kVarh","Lagging_Current_Power_Factor","Leading_Current_Power_Factor","NSM"]
target="CO2(tCO2)"
missing=[c for c in features+[target] if c not in df.columns]
if missing:
    st.error("Prediction requires these dataset columns: "+", ".join(missing))
    st.stop()
data=df[features+[target]].replace([np.inf,-np.inf],np.nan).dropna()
if len(data)<30:
    st.warning("At least 30 complete rows are recommended for a meaningful train/test evaluation.")
    st.stop()
X,y=data[features],data[target]
X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=.2,random_state=42)
models={
    "Linear Regression":LinearRegression(),
    "Random Forest":RandomForestRegressor(n_estimators=180,min_samples_leaf=2,random_state=42,n_jobs=-1),
    "Gradient Boosting":GradientBoostingRegressor(random_state=42)
}
results=[]
trained={}
with st.spinner("Training and evaluating models..."):
    for name, estimator in models.items():
        model=Pipeline([("scaler",StandardScaler()),("model",estimator)])
        model.fit(X_train,y_train)
        pred=model.predict(X_test)
        results.append({"Model":name,"R²":r2_score(y_test,pred),"MAE":mean_absolute_error(y_test,pred),"RMSE":np.sqrt(mean_squared_error(y_test,pred))})
        trained[name]=model
scores=pd.DataFrame(results).sort_values("R²",ascending=False)
winner=scores.iloc[0]["Model"]
best_model=trained[winner]
model_dir=Path(__file__).resolve().parents[1]/"models"
model_dir.mkdir(exist_ok=True)
try:
    joblib.dump(best_model,model_dir/"best_carbon_model.pkl")
except Exception as exc:
    st.warning(f"Model evaluation completed, but the model could not be saved: {exc}")
kpi_row([("Best model",winner,None),("Test R²",f"{scores.iloc[0]['R²']:.4f}", "Higher is better; can be negative on poor fits"),("Test MAE",f"{scores.iloc[0]['MAE']:.5f} tCO₂",None),("Training rows",f"{len(X_train):,}",None)])
st.subheader("Model benchmark")
st.dataframe(scores.style.format({"R²":"{:.4f}","MAE":"{:.5f}","RMSE":"{:.5f}"}),use_container_width=True,hide_index=True)
st.caption("The best model is selected by held-out test R². The test split is fixed (20%, random_state=42) for reproducibility.")
st.subheader("Estimate CO₂ emissions")
st.write("Adjust the operating inputs below. Values are initialized from the dataset medians.")
defaults={c:float(data[c].median()) for c in features}
labels=["Energy usage (kWh)","Lagging reactive power (kVArh)","Leading reactive power (kVArh)","Lagging power factor","Leading power factor","NSM"]
cols=st.columns(3)
values={}
for i,(feature,label) in enumerate(zip(features,labels)):
    with cols[i%3]:
        values[feature]=st.number_input(label,value=defaults[feature],format="%.5f",key=f"prediction_{feature}")
if st.button("Predict CO₂ emissions",type="primary"):
    sample=pd.DataFrame([[values[c] for c in features]],columns=features)
    prediction=float(best_model.predict(sample)[0])
    st.metric("Estimated CO₂ for this operating record",f"{prediction:,.6f} tCO₂")
    st.info("This estimate represents one record at the supplied operating conditions. Multiplying it by 7 or 30 is not a validated weekly/monthly forecast.")
