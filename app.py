    st.markdown(
        '<div class="empty-state"><div class="empty-icon">▦</div>'
        '<b>Your analytics will appear here</b><p>Upload the steel industry CSV dataset '
        'above to populate the energy, emissions and load-distribution views.</p></div>',
        unsafe_allow_html=True,
    )
else:
    trend_col, load_col = st.columns([0.64, 0.36], gap="large")
    with trend_col:
        st.markdown('<div class="chart-title">Energy and CO₂ trend</div>', unsafe_allow_html=True)
        if "Date" in df.columns and ("Usage_kWh" in df.columns or "CO2(tCO2)" in df.columns):
            plot_df = df.copy()
            plot_df["_date"] = pd.to_datetime(plot_df["Date"], errors="coerce")
            plot_df = plot_df.dropna(subset=["_date"])
            plot_df["_day"] = plot_df["_date"].dt.date
            sums = {}
            for col in ("Usage_kWh", "CO2(tCO2)"):
                if col in plot_df.columns:
                    plot_df[col] = pd.to_numeric(plot_df[col], errors="coerce")
                    sums[col] = "sum"
            if not plot_df.empty and sums:
                daily = plot_df.groupby("_day", as_index=False).agg(sums)
                melted = daily.melt(id_vars="_day", var_name="Measure", value_name="Value")
                melted["Measure"] = melted["Measure"].replace(
                    {"Usage_kWh": "Energy (kWh)", "CO2(tCO2)": "CO₂ (tCO₂)"}
                )
                fig = px.line(
                    melted, x="_day", y="Value", color="Measure",
                    color_discrete_map={"Energy (kWh)": "#2563EB", "CO₂ (tCO₂)": "#F28C28"},
                )
                fig.update_layout(
                    template="plotly_white", height=330,
                    margin=dict(l=10, r=10, t=15, b=10), legend_title_text="",
                    hovermode="x unified", paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                )
                fig.update_xaxes(title="", showgrid=False)
                fig.update_yaxes(title="Recorded value", gridcolor="#E8EDF4")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No valid dated observations were found.")
        else:
            st.info("A Date column and energy or CO₂ values are required for this trend.")

    with load_col:
        st.markdown('<div class="chart-title">Load type distribution</div>', unsafe_allow_html=True)
        if "Load_Type" in df.columns:
            counts = df["Load_Type"].fillna("Unknown").astype(str).value_counts().rename_axis(
                "Load type"
            ).reset_index(name="Records")
            pie = px.pie(
                counts, names="Load type", values="Records", hole=0.66,
                color_discrete_sequence=["#2563EB", "#F28C28", "#60A5FA", "#FDBA74", "#94A3B8"],
            )
            pie.update_layout(
                template="plotly_white", height=330, margin=dict(l=5, r=5, t=15, b=5),
                legend_title_text="", paper_bgcolor="rgba(0,0,0,0)",
            )
            pie.update_traces(textposition="inside", textinfo="percent")
            st.plotly_chart(pie, use_container_width=True)
        else:
            st.info("Load_Type column is not present in this dataset.")

# Dataset preview and quality.
st.markdown('<div class="section-label">DATA QUALITY & PLATFORM</div>', unsafe_allow_html=True)
st.subheader("Dataset details")
if df is not None:
    details, quality = st.columns([0.68, 0.32], gap="large")
    with details:
        st.markdown('<div class="chart-title">Recent records</div>', unsafe_allow_html=True)
        st.dataframe(df.head(10), use_container_width=True, hide_index=True)
        st.caption(f"Showing 10 of {len(df):,} records.")
    with quality:
        st.markdown('<div class="chart-title">Data quality snapshot</div>', unsafe_allow_html=True)
        missing = int(df.isna().sum().sum())
        cells = int(df.shape[0] * df.shape[1])
        pct = (missing / cells * 100) if cells else 0
        st.metric("Missing values", f"{missing:,}")
        st.metric("Missing cell rate", f"{pct:.2f}%")
        st.metric("Dataset dimensions", f"{df.shape[0]:,} × {df.shape[1]}")
        if missing == 0:
            st.success("No missing cells detected.")
        else:
            st.warning("Review missing values in the data preparation workflow.")
else:
    st.info("Upload a dataset to view records and its data-quality summary.")

# Existing multipage modules remain in the pages/ folder and are not replaced here.
st.markdown('<div class="section-label">WORKSPACE NAVIGATION</div>', unsafe_allow_html=True)
st.subheader("Explore the platform")
modules = [
    ("01", "Executive Summary", "KPIs, operational overview and executive indicators.", "📊"),
    ("02", "Carbon Analytics", "Emission trends, carbon intensity and contribution analysis.", "🌍"),
    ("03", "Prediction Center", "Train regression models and estimate CO₂ emissions.", "🧠"),
    ("04", "ESG Dashboard", "Environmental indicators and sustainability tracking.", "♻️"),
    ("05", "Load Analysis", "Explore weekday, weekend and load-type patterns.", "⚡"),
    ("06", "Anomaly Detection", "Review unusual consumption and emission patterns.", "🔎"),
    ("07", "Sustainability Insights", "Review data-driven findings and recommendations.", "💡"),
    ("08", "Future Scenario Lab", "Explore available scenario tools.", "🧪"),
    ("09", "Model Comparison", "Compare model evaluation metrics and performance.", "📈"),
]
cards = st.columns(3, gap="medium")
for i, (num, title, desc, icon) in enumerate(modules):
    with cards[i % 3]:
        st.markdown(
            f'<div class="module-card"><div class="module-top"><span>{icon}</span>'
            f'<small>{num}</small></div><b>{html.escape(title)}</b>'
            f'<p>{html.escape(desc)}</p></div>',
            unsafe_allow_html=True,
        )

st.markdown(
    '<div class="footer"><span>STEEL ESG · Carbon & Energy Intelligence</span>'
    '<span>Python · Streamlit · Scikit-learn · Plotly</span></div>',
    unsafe_allow_html=True,
)
