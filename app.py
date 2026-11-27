import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

st.set_page_config(
    page_title="InsightLab | CSV Explorer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------------------- Theme -----------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0b1020; color: #e8edf8; }
[data-testid="stHeader"] { background: rgba(11,16,32,0.85); }
[data-testid="stAppDeployButton"],
[data-testid="stToolbarActions"],
#MainMenu {
  display: none !important;
}
[data-testid="stToolbar"] {
  visibility: hidden;
  pointer-events: none;
}
[data-testid="stSidebar"] { background: #11182b; border-right: 1px solid #26324b; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1500px; }
h1,h2,h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.035em; }
.hero {
  padding: 1.6rem 1.8rem; border: 1px solid #283653; border-radius: 22px;
  background: radial-gradient(circle at 85% 10%, rgba(88,101,242,.25), transparent 32%),
              linear-gradient(135deg,#151f38,#10172a 70%);
  margin-bottom: 1.2rem;
}
.eyebrow { color:#91a5ff; font-size:.75rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }
.hero h1 { font-size:2.5rem; margin:.35rem 0; color:#f4f7ff; }
.hero p { color:#aab7d1; margin:0; font-size:1rem; }
.metric {
  background: linear-gradient(145deg,#17233d,#121b30);
  border:1px solid #293957; border-radius:17px; padding:1rem 1.1rem;
}
.metric-label { color:#9eacc7; font-size:.78rem; text-transform:uppercase; letter-spacing:.08em; }
.metric-value { color:#f5f7ff; font-family:'Space Grotesk'; font-size:1.85rem; font-weight:700; margin-top:.15rem; }
.metric-note { color:#8f9db8; font-size:.76rem; }
.section-kicker { color:#91a5ff; font-size:.74rem; text-transform:uppercase; letter-spacing:.14em; font-weight:700; }
div[data-testid="stTabs"] button { color:#aebbd4; }
div[data-testid="stTabs"] button[aria-selected="true"] { color:#91a5ff; }
[data-testid="stDataFrame"] { border:1px solid #293957; border-radius:12px; }
div.stButton > button, div.stDownloadButton > button {
  border-radius:10px; border:1px solid #5268df; background:#5268df; color:white; font-weight:600;
}
div.stButton > button:hover, div.stDownloadButton > button:hover { background:#6679f0; border-color:#6679f0; color:white; }
.small-muted { color:#92a0bb; font-size:.82rem; }
hr { border-color:#26324b; }
</style>
""", unsafe_allow_html=True)

# ----------------------------- Helpers ---------------------------------------
PLOT_TEMPLATE = "plotly_dark"
PALETTE = ["#7c8cff", "#31c6a4", "#ffb86b", "#ff6f91", "#a78bfa", "#5bc0eb"]

def metric_card(label, value, note=""):
    st.markdown(
        f'<div class="metric"><div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',
        unsafe_allow_html=True
    )

def infer_types(data):
    numeric = data.select_dtypes(include=np.number).columns.tolist()
    datetime_cols = []
    for col in data.columns:
        if col not in numeric and data[col].dtype == "object":
            parsed = pd.to_datetime(data[col], errors="coerce")
            if len(data) and parsed.notna().mean() >= 0.85:
                datetime_cols.append(col)
    categorical = [c for c in data.columns if c not in numeric and c not in datetime_cols]
    return numeric, categorical, datetime_cols

def safe_name(value):
    return str(value).replace("<", "&lt;").replace(">", "&gt;")

def to_csv_bytes(data):
    return data.to_csv(index=False).encode("utf-8")

def profile_table(data):
    rows = []
    for col in data.columns:
        s = data[col]
        rows.append({
            "Column": col,
            "Data type": str(s.dtype),
            "Non-null": int(s.notna().sum()),
            "Missing": int(s.isna().sum()),
            "Missing %": round(s.isna().mean() * 100, 2),
            "Unique": int(s.nunique(dropna=True)),
            "Sample": ", ".join(map(str, s.dropna().astype(str).head(3).tolist()))
        })
    return pd.DataFrame(rows)

def outlier_summary(data, numeric_cols):
    records = []
    for col in numeric_cols:
        s = data[col].dropna()
        if len(s) < 4:
            continue
        q1, q3 = s.quantile(.25), s.quantile(.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        count = int(((s < low) | (s > high)).sum())
        records.append({"Column": col, "Lower fence": low, "Upper fence": high, "Outliers": count})
    return pd.DataFrame(records)

# ----------------------------- Header ----------------------------------------
st.markdown("""
<div class="hero">
  <div class="eyebrow">DATA EXPLORATION WORKSPACE</div>
  <h1>InsightLab <span style="color:#91a5ff">/</span> CSV Explorer</h1>
  <p>Upload a dataset. Discover its structure, quality, distributions, relationships and patterns — all in one place.</p>
</div>
""", unsafe_allow_html=True)

# ----------------------------- Upload ----------------------------------------
with st.sidebar:
    st.markdown("## 📂 Your dataset")
    uploaded = st.file_uploader("Upload a CSV file", type=["csv"])
    st.caption("Your file is processed locally by this Streamlit app.")
    st.divider()
    st.markdown("### ⚙️ Analysis settings")
    show_sample = st.slider("Preview rows", min_value=5, max_value=50, value=10, step=5)
    max_categories = st.slider("Categories shown in charts", 5, 30, 12)
    st.caption("For large datasets, charts may use a sample for responsiveness.")

if uploaded is None:
    st.markdown("### Start with a CSV file")
    left, right = st.columns([1.2, 1])
    with left:
        st.markdown("""
        **What you get**
        - Dataset overview and data dictionary
        - Missing values and duplicate checks
        - Interactive distributions and category charts
        - Correlation, scatter and box plots
        - Outlier detection using the IQR rule
        - Optional cleaning and CSV export
        """)
        st.info("Use the uploader in the left sidebar to begin. You can upload the `synthetic_student_support.csv` file or any other CSV.")
    with right:
        st.markdown("""
        <div class="metric">
          <div class="metric-label">BUILT FOR</div>
          <div class="metric-value">Any CSV</div>
          <div class="metric-note">Numeric • categorical • dates • mixed datasets</div>
        </div>
        """, unsafe_allow_html=True)
    st.stop()

try:
    uploaded.seek(0)
    raw = pd.read_csv(uploaded)
except Exception as e:
    st.error(f"Could not read this CSV: {e}")
    st.stop()

if raw.empty:
    st.warning("The uploaded CSV has no rows.")
    st.stop()

df = raw.copy()
numeric_cols, categorical_cols, datetime_cols = infer_types(df)
missing_total = int(df.isna().sum().sum())
duplicate_count = int(df.duplicated().sum())
memory_mb = df.memory_usage(deep=True).sum() / (1024 ** 2)

# ----------------------------- Top metrics -----------------------------------
st.markdown(f"**Dataset:** `{safe_name(uploaded.name)}`")
m1, m2, m3, m4, m5 = st.columns(5)
with m1: metric_card("Rows", f"{len(df):,}")
with m2: metric_card("Columns", f"{df.shape[1]:,}")
with m3: metric_card("Missing cells", f"{missing_total:,}", f"{(missing_total / df.size * 100):.1f}% of all cells")
with m4: metric_card("Duplicate rows", f"{duplicate_count:,}")
with m5: metric_card("Memory", f"{memory_mb:.2f} MB")
st.write("")

# ----------------------------- Tabs ------------------------------------------
tabs = st.tabs(["✨ Overview", "🧹 Data quality", "📈 Univariate", "🔗 Relationships", "🎯 Deep dive", "⬇️ Export"])

with tabs[0]:
    st.markdown("### Dataset at a glance")
    a, b = st.columns([1.1, 1])
    with a:
        st.markdown("#### Data preview")
        st.dataframe(df.head(show_sample), use_container_width=True, height=350)
    with b:
        st.markdown("#### Column profile")
        st.dataframe(profile_table(df), use_container_width=True, height=350)
    st.markdown("#### Statistical summary")
    if numeric_cols:
        st.dataframe(df[numeric_cols].describe().T.round(3), use_container_width=True)
    else:
        st.info("No numeric columns detected.")
    if categorical_cols:
        st.markdown("#### Categorical summary")
        cat_summary = pd.DataFrame({
            "Unique values": df[categorical_cols].nunique(),
            "Most frequent": [df[c].mode(dropna=True).iloc[0] if not df[c].mode(dropna=True).empty else "—" for c in categorical_cols],
            "Frequency": [int(df[c].value_counts(dropna=True).iloc[0]) if not df[c].value_counts(dropna=True).empty else 0 for c in categorical_cols]
        })
        st.dataframe(cat_summary, use_container_width=True)

with tabs[1]:
    st.markdown("### Data quality report")
    q1, q2 = st.columns(2)
    with q1:
        st.markdown("#### Missing values by column")
        miss = df.isna().sum().sort_values(ascending=False)
        miss = miss[miss > 0]
        if len(miss):
            miss_df = miss.rename("Missing").reset_index().rename(columns={"index": "Column"})
            fig = px.bar(miss_df, x="Missing", y="Column", orientation="h", text="Missing",
                         color="Missing", color_continuous_scale=["#5268df", "#ff8a8a"],
                         template=PLOT_TEMPLATE)
            fig.update_layout(height=max(300, 45 * len(miss_df)), coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.success("No missing values found.")
    with q2:
        st.markdown("#### Duplicate records")
        dup_df = pd.DataFrame({"Type": ["Unique rows", "Duplicate rows"],
                               "Count": [len(df) - duplicate_count, duplicate_count]})
        fig = px.pie(dup_df, names="Type", values="Count", hole=.65,
                     color="Type", color_discrete_map={"Unique rows": "#31c6a4", "Duplicate rows": "#ff8a8a"},
                     template=PLOT_TEMPLATE)
        fig.update_layout(height=330)
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("#### Column-level quality")
    st.dataframe(profile_table(df), use_container_width=True)
    st.markdown("#### Potential issues")
    issues = []
    for col in numeric_cols:
        s = df[col].dropna()
        if len(s):
            if (s < 0).any():
                issues.append(f"`{col}` contains negative values.")
            if col.lower().endswith(("_pct", "_percent", "_percentage")) and ((s < 0) | (s > 100)).any():
                issues.append(f"`{col}` looks like a percentage but has values outside 0–100.")
    if issues:
        for issue in issues: st.warning(issue)
    else:
        st.caption("No automatic range warnings detected. Review domain-specific rules for your dataset.")

with tabs[2]:
    st.markdown("### Explore individual variables")
    if numeric_cols:
        chosen_num = st.selectbox("Choose a numerical column", numeric_cols, key="uni_num")
        c1, c2 = st.columns(2)
        with c1:
            fig = px.histogram(df, x=chosen_num, nbins=30, marginal="box",
                               color_discrete_sequence=["#7c8cff"], template=PLOT_TEMPLATE,
                               title=f"Distribution of {chosen_num}")
            fig.update_layout(height=430)
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.box(df, y=chosen_num, points="outliers",
                         color_discrete_sequence=["#31c6a4"], template=PLOT_TEMPLATE,
                         title=f"Spread and potential outliers: {chosen_num}")
            fig.update_layout(height=430)
            st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df[chosen_num].describe().to_frame("Value").round(3), use_container_width=True)
    else:
        st.info("No numerical columns detected.")
    if categorical_cols:
        st.markdown("#### Categorical variables")
        chosen_cat = st.selectbox("Choose a categorical column", categorical_cols, key="uni_cat")
        counts = df[chosen_cat].astype("string").fillna("(Missing)").value_counts().head(max_categories).reset_index()
        counts.columns = [chosen_cat, "Count"]
        fig = px.bar(counts, x=chosen_cat, y="Count", text="Count",
                     color="Count", color_continuous_scale=["#5268df", "#31c6a4"],
                     template=PLOT_TEMPLATE, title=f"Top categories in {chosen_cat}")
        fig.update_layout(height=430, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Showing up to {max_categories} most frequent categories.")
    if datetime_cols:
        st.markdown("#### Date columns detected")
        st.write(", ".join(datetime_cols))

with tabs[3]:
    st.markdown("### Explore relationships")
    if len(numeric_cols) >= 2:
        xcol, ycol = st.columns(2)
        with xcol: x_axis = st.selectbox("X-axis", numeric_cols, index=0, key="scatter_x")
        with ycol: y_axis = st.selectbox("Y-axis", numeric_cols, index=1, key="scatter_y")
        color_options = ["None"] + categorical_cols
        color_by = st.selectbox("Color points by (optional)", color_options)
        plot_df = df
        if len(plot_df) > 10000:
            plot_df = plot_df.sample(10000, random_state=42)
            st.caption("Scatter plot uses a random sample of 10,000 rows.")
        fig = px.scatter(plot_df, x=x_axis, y=y_axis,
                         color=None if color_by == "None" else color_by,
                         hover_data=plot_df.columns[:min(5, len(plot_df.columns))],
                         opacity=.78, template=PLOT_TEMPLATE,
                         color_discrete_sequence=PALETTE,
                         title=f"{x_axis} vs {y_axis}")
        fig.update_layout(height=520)
        st.plotly_chart(fig, use_container_width=True)
        corr = df[numeric_cols].corr(numeric_only=True)
        st.markdown("#### Correlation matrix")
        fig = px.imshow(corr, text_auto=".2f", aspect="auto",
                        color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                        template=PLOT_TEMPLATE, title="Pearson correlation")
        fig.update_layout(height=max(400, 55 * len(numeric_cols)))
        st.plotly_chart(fig, use_container_width=True)
        if len(numeric_cols) >= 2:
            corr_pairs = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack().reset_index()
            corr_pairs.columns = ["Variable 1", "Variable 2", "Correlation"]
            corr_pairs["Absolute correlation"] = corr_pairs["Correlation"].abs()
            st.markdown("#### Strongest numeric relationships")
            st.dataframe(corr_pairs.sort_values("Absolute correlation", ascending=False).drop(columns="Absolute correlation").head(10).round(3), use_container_width=True)
    else:
        st.info("At least two numerical columns are required for scatter and correlation analysis.")

with tabs[4]:
    st.markdown("### Group comparison and outlier analysis")
    if categorical_cols and numeric_cols:
        st.markdown("#### Compare a numerical metric across categories")
        g1, g2 = st.columns(2)
        with g1: group_col = st.selectbox("Group by", categorical_cols, key="group_col")
        with g2: metric_col = st.selectbox("Measure", numeric_cols, key="metric_col")
        grouped = df.groupby(group_col, dropna=False)[metric_col].agg(["mean", "median", "count"]).reset_index()
        grouped[group_col] = grouped[group_col].astype("string").fillna("(Missing)")
        fig = px.bar(grouped, x=group_col, y="mean", color=group_col,
                     text_auto=".2f", template=PLOT_TEMPLATE,
                     title=f"Average {metric_col} by {group_col}",
                     color_discrete_sequence=PALETTE)
        fig.update_layout(height=430, showlegend=False, xaxis_title=group_col, yaxis_title=f"Mean {metric_col}")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(grouped.rename(columns={"mean": "Mean", "median": "Median", "count": "Records"}).round(3), use_container_width=True)
    else:
        st.info("Group comparison requires at least one categorical and one numerical column.")
    st.markdown("#### IQR outlier scan")
    out_df = outlier_summary(df, numeric_cols)
    if not out_df.empty:
        st.dataframe(out_df.round(3), use_container_width=True)
        selected_outlier_col = st.selectbox("Inspect outliers in", out_df["Column"].tolist())
        s = df[selected_outlier_col]
        q1, q3 = s.quantile(.25), s.quantile(.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        flagged = df[(s < low) | (s > high)]
        st.caption(f"IQR fences: {low:.3f} to {high:.3f} • {len(flagged)} flagged rows")
        st.dataframe(flagged, use_container_width=True)
    else:
        st.info("Not enough numeric data to calculate IQR outliers.")

with tabs[5]:
    st.markdown("### Prepare an export")
    st.write("Choose optional cleaning operations. The original uploaded data remains unchanged.")
    remove_duplicates = st.checkbox("Remove exact duplicate rows", value=True)
    missing_action = st.selectbox(
        "Handle missing values",
        ["Keep as-is", "Drop rows containing missing values", "Fill numeric with median and text with mode"]
    )
    cleaned = df.copy()
    if remove_duplicates:
        cleaned = cleaned.drop_duplicates()
    if missing_action == "Drop rows containing missing values":
        cleaned = cleaned.dropna()
    elif missing_action == "Fill numeric with median and text with mode":
        for col in cleaned.columns:
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                if cleaned[col].notna().any():
                    cleaned[col] = cleaned[col].fillna(cleaned[col].median())
            else:
                modes = cleaned[col].mode(dropna=True)
                if not modes.empty:
                    cleaned[col] = cleaned[col].fillna(modes.iloc[0])
    st.markdown("#### Export preview")
    e1, e2, e3 = st.columns(3)
    with e1: metric_card("Original rows", f"{len(df):,}")
    with e2: metric_card("Export rows", f"{len(cleaned):,}")
    with e3: metric_card("Remaining missing", f"{int(cleaned.isna().sum().sum()):,}")
    st.dataframe(cleaned.head(20), use_container_width=True)
    st.download_button(
        "⬇️ Download cleaned CSV",
        data=to_csv_bytes(cleaned),
        file_name="cleaned_dataset.csv",
        mime="text/csv",
        use_container_width=True
    )

st.markdown("---")
st.markdown('<p class="small-muted">InsightLab CSV Explorer • Built with Streamlit, Pandas, NumPy and Plotly • EDA results are exploratory and should be interpreted with domain context.</p>', unsafe_allow_html=True)
