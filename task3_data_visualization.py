"""
CodeAlpha Data Analytics Internship — Task 3: Data Visualization
Project Title: E-Commerce Sales Data Visualization Dashboard
Dataset: Sample_Superstore.csv
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="E-Commerce Sales Data Visualization Dashboard",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_PATH = Path(__file__).parent / "Sample_Superstore.csv"

REQUIRED_COLUMNS = [
    "Order Date",
    "Sales",
    "Profit",
    "Quantity",
    "Discount",
    "Category",
    "Sub-Category",
    "Region",
    "Segment",
    "Order ID",
]

# Accessible color palette for dark backgrounds
COLOR_PALETTE = ["#38BDF8", "#34D399", "#FBBF24", "#A78BFA", "#FB7185"]
POSITIVE_COLOR = "#10B981"
NEGATIVE_COLOR = "#F43F5E"


def apply_chart_theme(fig: go.Figure, height: int = 400) -> go.Figure:
    """Apply consistent dark-theme typography, spacing, and gridlines."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(22,31,51,0.45)",
        height=height,
        margin=dict(l=20, r=20, t=48, b=20),
        font=dict(family="sans-serif", size=12, color="#E2E8F0"),
        title_font=dict(size=15, color="#F8FAFC"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(bgcolor="#0F172A", font_size=12, font_color="#F8FAFC"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#334155")
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.15)", linecolor="#334155")
    return fig


# ---------------------------------------------------------------------------
# Data Loading, Validation & Preparation
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and validating Sample_Superstore.csv...")
def load_and_validate_data(file_path: Path) -> tuple[pd.DataFrame, dict]:
    """
    Load the CSV safely, validate required columns, clean non-transaction rows,
    parse dates/numerics, and return (clean_df, validation_report).
    """
    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at '{file_path}'. Please place 'Sample_Superstore.csv' "
            "inside the project folder."
        )

    # Read CSV with UTF-8 first, falling back to latin-1 for Superstore files
    try:
        raw_df = pd.read_csv(file_path, encoding="utf-8", low_memory=False)
    except UnicodeDecodeError:
        raw_df = pd.read_csv(file_path, encoding="latin-1", low_memory=False)

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in raw_df.columns]
    if missing_cols:
        raise ValueError(
            f"Dataset is missing required columns: {', '.join(missing_cols)}"
        )

    df = raw_df.copy()
    raw_rows = len(df)

    # Some Superstore CSV exports include appended metadata/returns rows with NaN Order Date & Sales
    non_tx_mask = df["Order Date"].isna() & df["Sales"].isna()
    non_tx_count = int(non_tx_mask.sum())
    if non_tx_count > 0:
        df = df.loc[~non_tx_mask].copy()

    # Parse dates safely
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    if "Ship Date" in df.columns:
        df["Ship Date"] = pd.to_datetime(df["Ship Date"], errors="coerce")

    invalid_dates = int(df["Order Date"].isna().sum())
    if invalid_dates > 0:
        df = df.dropna(subset=["Order Date"]).copy()

    # Convert numeric columns safely
    for num_col in ["Sales", "Profit", "Quantity", "Discount"]:
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    invalid_numerics = int(df[["Sales", "Profit", "Quantity", "Discount"]].isna().any(axis=1).sum())
    if invalid_numerics > 0:
        df = df.dropna(subset=["Sales", "Profit", "Quantity", "Discount"]).copy()

    duplicate_rows = int(df.duplicated().sum())

    # Derived date & margin fields for time-series and profitability charts
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Order Month Label"] = df["Order Date"].dt.strftime("%b %Y")
    df["Profit Margin (%)"] = df.apply(
        lambda r: (r["Profit"] / r["Sales"] * 100.0) if r["Sales"] != 0 else 0.0,
        axis=1,
    )

    validation_report = {
        "raw_rows": raw_rows,
        "non_transaction_rows_removed": non_tx_count,
        "invalid_dates_removed": invalid_dates,
        "invalid_numerics_removed": invalid_numerics,
        "duplicate_rows_detected": duplicate_rows,
        "clean_rows": len(df),
        "columns": list(raw_df.columns),
        "date_min": df["Order Date"].min().date(),
        "date_max": df["Order Date"].max().date(),
    }
    return df, validation_report


# ---------------------------------------------------------------------------
# Sidebar Filters & Reset Logic
# ---------------------------------------------------------------------------
def init_filter_state(df: pd.DataFrame) -> None:
    """Initialize session state keys for sidebar filters."""
    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    all_regions = sorted(df["Region"].dropna().unique().tolist())
    all_categories = sorted(df["Category"].dropna().unique().tolist())
    all_segments = sorted(df["Segment"].dropna().unique().tolist())

    if "date_range" not in st.session_state:
        st.session_state.date_range = (min_date, max_date)
    if "regions" not in st.session_state:
        st.session_state.regions = all_regions
    if "categories" not in st.session_state:
        st.session_state.categories = all_categories
    if "segments" not in st.session_state:
        st.session_state.segments = all_segments


def reset_filters(df: pd.DataFrame) -> None:
    """Callback to reset all filters back to full dataset defaults."""
    st.session_state.date_range = (
        df["Order Date"].min().date(),
        df["Order Date"].max().date(),
    )
    st.session_state.regions = sorted(df["Region"].dropna().unique().tolist())
    st.session_state.categories = sorted(df["Category"].dropna().unique().tolist())
    st.session_state.segments = sorted(df["Segment"].dropna().unique().tolist())


def apply_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Render sidebar filters and return (filtered_df, summary_text)."""
    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    all_regions = sorted(df["Region"].dropna().unique().tolist())
    all_categories = sorted(df["Category"].dropna().unique().tolist())
    all_segments = sorted(df["Segment"].dropna().unique().tolist())

    with st.sidebar:
        st.header("Dashboard Filters", anchor=False)
        st.caption("Filter the dataset to explore specific time periods, regions, categories, or segments.")

        date_val = st.date_input(
            "Order date range",
            min_value=min_date,
            max_value=max_date,
            key="date_range",
        )
        regions = st.multiselect(
            "Region",
            options=all_regions,
            key="regions",
        )
        categories = st.multiselect(
            "Product category",
            options=all_categories,
            key="categories",
        )
        segments = st.multiselect(
            "Customer segment",
            options=all_segments,
            key="segments",
        )

        st.button(
            "Reset filters",
            icon=":material/restart_alt:",
            width="stretch",
            on_click=reset_filters,
            args=(df,),
        )

    # Support single-date selection gracefully while user picks a range
    if isinstance(date_val, tuple) and len(date_val) == 2:
        start_date, end_date = date_val
    else:
        start_date = end_date = date_val if not isinstance(date_val, tuple) else date_val[0]

    mask = (
        (df["Order Date"].dt.date >= start_date)
        & (df["Order Date"].dt.date <= end_date)
        & (df["Region"].isin(regions))
        & (df["Category"].isin(categories))
        & (df["Segment"].isin(segments))
    )
    filtered = df.loc[mask].copy()

    summary = (
        f"Showing **{len(filtered):,}** of **{len(df):,}** records | "
        f"Dates: **{start_date}** to **{end_date}** | "
        f"Regions: **{len(regions)}/{len(all_regions)}** | "
        f"Categories: **{len(categories)}/{len(all_categories)}** | "
        f"Segments: **{len(segments)}/{len(all_segments)}**"
    )
    return filtered, summary


# ---------------------------------------------------------------------------
# KPI & Chart Builders
# ---------------------------------------------------------------------------
def render_kpis(filtered_df: pd.DataFrame) -> None:
    """Calculate and display 5 dynamic KPI cards."""
    total_sales = float(filtered_df["Sales"].sum())
    total_profit = float(filtered_df["Profit"].sum())
    total_orders = int(filtered_df["Order ID"].nunique())
    total_qty = int(filtered_df["Quantity"].sum())
    avg_order_value = (total_sales / total_orders) if total_orders > 0 else 0.0
    profit_margin = (total_profit / total_sales * 100.0) if total_sales != 0 else 0.0

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric(
        "Total Sales",
        f"${total_sales:,.2f}",
        border=True,
        help="Sum of Sales across all filtered line items.",
    )
    col2.metric(
        "Total Profit",
        f"${total_profit:,.2f}",
        delta=f"{profit_margin:.1f}% margin",
        border=True,
        help="Sum of Profit across all filtered line items, with overall profit margin.",
    )
    col3.metric(
        "Total Orders",
        f"{total_orders:,}",
        border=True,
        help="Count of unique Order IDs (multiple line items can share one Order ID).",
    )
    col4.metric(
        "Total Quantity Sold",
        f"{total_qty:,}",
        border=True,
        help="Total units sold across filtered line items.",
    )
    col5.metric(
        "Avg Order Value",
        f"${avg_order_value:,.2f}",
        border=True,
        help="Calculated as Total Sales divided by Unique Order IDs.",
    )


def render_monthly_trends(filtered_df: pd.DataFrame) -> None:
    """Charts 1 & 2: Monthly Sales Trend and Monthly Profit Trend."""
    monthly = (
        filtered_df.groupby("Order Month", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("Order Month")
    )
    monthly["Month Label"] = monthly["Order Month"].dt.strftime("%b %Y")

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            fig_sales = px.line(
                monthly,
                x="Order Month",
                y="Sales",
                markers=True,
                title="Chart 1: Monthly Sales Trend",
                labels={"Order Month": "Month", "Sales": "Sales ($)"},
                hover_data={"Order Month": False, "Month Label": True, "Sales": ":$,.2f"},
                color_discrete_sequence=["#38BDF8"],
            )
            if not monthly.empty:
                peak_row = monthly.loc[monthly["Sales"].idxmax()]
                fig_sales.add_annotation(
                    x=peak_row["Order Month"],
                    y=peak_row["Sales"],
                    text=f"Peak: {peak_row['Month Label']} (${peak_row['Sales']:,.0f})",
                    showarrow=True,
                    arrowhead=2,
                    ax=0,
                    ay=-30,
                    font=dict(color="#FBBF24", size=11),
                )
            apply_chart_theme(fig_sales, height=380)
            st.plotly_chart(fig_sales, width="stretch")

    with c2:
        with st.container(border=True):
            marker_colors = [
                POSITIVE_COLOR if val >= 0 else NEGATIVE_COLOR for val in monthly["Profit"]
            ]
            fig_profit = go.Figure()
            fig_profit.add_trace(
                go.Scatter(
                    x=monthly["Order Month"],
                    y=monthly["Profit"],
                    mode="lines+markers",
                    name="Monthly Profit",
                    line=dict(color="#94A3B8", width=2),
                    marker=dict(color=marker_colors, size=8),
                    customdata=monthly["Month Label"],
                    hovertemplate="<b>%{customdata}</b><br>Profit: $%{y:,.2f}<extra></extra>",
                )
            )
            fig_profit.add_hline(
                y=0,
                line_dash="dash",
                line_color="#F43F5E",
                annotation_text="Break-even ($0)",
                annotation_position="bottom right",
            )
            fig_profit.update_layout(
                title="Chart 2: Monthly Profit Trend (Green = Profit, Red = Loss)",
                xaxis_title="Month",
                yaxis_title="Profit ($)",
            )
            apply_chart_theme(fig_profit, height=380)
            st.plotly_chart(fig_profit, width="stretch")


def render_category_charts(filtered_df: pd.DataFrame) -> None:
    """Charts 3, 4, & 5: Category Sales, Category Profit, and Sub-Category Performance."""
    cat_df = (
        filtered_df.groupby("Category", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("Sales", ascending=False)
    )

    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            fig_cat_sales = px.bar(
                cat_df,
                x="Category",
                y="Sales",
                color="Category",
                text_auto="$.3s",
                title="Chart 3: Category-wise Sales",
                labels={"Sales": "Total Sales ($)"},
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_cat_sales.update_layout(showlegend=False)
            apply_chart_theme(fig_cat_sales, height=360)
            st.plotly_chart(fig_cat_sales, width="stretch")

    with c2:
        with st.container(border=True):
            cat_profit_sorted = cat_df.sort_values("Profit", ascending=False)
            bar_colors = [
                POSITIVE_COLOR if v >= 0 else NEGATIVE_COLOR
                for v in cat_profit_sorted["Profit"]
            ]
            fig_cat_profit = go.Figure(
                go.Bar(
                    x=cat_profit_sorted["Category"],
                    y=cat_profit_sorted["Profit"],
                    marker_color=bar_colors,
                    text=[f"${v:,.0f}" for v in cat_profit_sorted["Profit"]],
                    textposition="outside",
                    hovertemplate="<b>%{x}</b><br>Profit: $%{y:,.2f}<extra></extra>",
                )
            )
            fig_cat_profit.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
            fig_cat_profit.update_layout(
                title="Chart 4: Category-wise Profit",
                xaxis_title="Category",
                yaxis_title="Total Profit ($)",
            )
            apply_chart_theme(fig_cat_profit, height=360)
            st.plotly_chart(fig_cat_profit, width="stretch")

    # Chart 5: Sub-Category Performance (Horizontal Bar with Metric Toggle)
    with st.container(border=True):
        header_col, toggle_col = st.columns([3, 1], vertical_alignment="center")
        header_col.subheader("Chart 5: Sub-Category Performance", anchor=False)
        metric_choice = toggle_col.segmented_control(
            "Compare by",
            options=["Profit", "Sales"],
            default="Profit",
            key="subcat_metric",
        )
        metric_col = metric_choice if metric_choice else "Profit"

        subcat_df = (
            filtered_df.groupby("Sub-Category", as_index=False)
            .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values(metric_col, ascending=True)
        )
        if metric_col == "Profit":
            subcat_colors = [
                POSITIVE_COLOR if v >= 0 else NEGATIVE_COLOR for v in subcat_df["Profit"]
            ]
        else:
            subcat_colors = ["#38BDF8"] * len(subcat_df)

        fig_sub = go.Figure(
            go.Bar(
                x=subcat_df[metric_col],
                y=subcat_df["Sub-Category"],
                orientation="h",
                marker_color=subcat_colors,
                text=[f"${v:,.0f}" for v in subcat_df[metric_col]],
                textposition="outside",
                hovertemplate=f"<b>%{{y}}</b><br>{metric_col}: $%{{x:,.2f}}<extra></extra>",
            )
        )
        if metric_col == "Profit":
            fig_sub.add_vline(x=0, line_dash="dash", line_color="#94A3B8")
        fig_sub.update_layout(
            title=f"Sub-Categories Ranked by {metric_col}",
            xaxis_title=f"Total {metric_col} ($)",
            yaxis_title="Sub-Category",
        )
        apply_chart_theme(fig_sub, height=500)
        st.plotly_chart(fig_sub, width="stretch")


def render_region_and_segment_charts(filtered_df: pd.DataFrame) -> None:
    """Charts 6, 9, & 10: Regional Sales, Segment Sales, Region x Category."""
    c1, c2 = st.columns(2)

    with c1:
        with st.container(border=True):
            reg_df = (
                filtered_df.groupby("Region", as_index=False)
                .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
                .sort_values("Sales", ascending=False)
            )
            fig_reg = px.bar(
                reg_df,
                x="Region",
                y="Sales",
                color="Region",
                text_auto="$.3s",
                title="Chart 6: Regional Sales Comparison",
                labels={"Sales": "Total Sales ($)"},
                hover_data={"Profit": ":$,.2f"},
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_reg.update_layout(showlegend=False)
            apply_chart_theme(fig_reg, height=370)
            st.plotly_chart(fig_reg, width="stretch")

    with c2:
        with st.container(border=True):
            seg_df = (
                filtered_df.groupby("Segment", as_index=False)
                .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
                .sort_values("Sales", ascending=False)
            )
            fig_seg = px.pie(
                seg_df,
                names="Segment",
                values="Sales",
                hole=0.48,
                title="Chart 9: Segment-wise Sales Share",
                hover_data={"Profit": ":$,.2f"},
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_seg.update_traces(textposition="inside", textinfo="percent+label")
            apply_chart_theme(fig_seg, height=370)
            st.plotly_chart(fig_seg, width="stretch")

    # Chart 10: Sales by Region and Category (Grouped Bar or Heatmap)
    with st.container(border=True):
        h_col, v_col = st.columns([3, 1], vertical_alignment="center")
        h_col.subheader("Chart 10: Sales by Region and Category", anchor=False)
        view_mode = v_col.segmented_control(
            "Chart style",
            options=["Grouped Bar", "Heatmap"],
            default="Grouped Bar",
            key="reg_cat_view",
        )
        reg_cat = (
            filtered_df.groupby(["Region", "Category"], as_index=False)
            .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
        )

        if view_mode == "Heatmap":
            pivot_df = reg_cat.pivot(index="Region", columns="Category", values="Sales").fillna(0)
            fig_rc = px.imshow(
                pivot_df,
                text_auto="$,.0f",
                aspect="auto",
                color_continuous_scale="Blues",
                title="Sales Heatmap: Region vs Category",
                labels=dict(x="Category", y="Region", color="Sales ($)"),
            )
        else:
            fig_rc = px.bar(
                reg_cat,
                x="Region",
                y="Sales",
                color="Category",
                barmode="group",
                text_auto="$.3s",
                title="Grouped Sales Comparison Across Region and Category",
                labels={"Sales": "Total Sales ($)"},
                color_discrete_sequence=COLOR_PALETTE,
            )
        apply_chart_theme(fig_rc, height=400)
        st.plotly_chart(fig_rc, width="stretch")


def render_relationship_charts(filtered_df: pd.DataFrame) -> None:
    """Charts 7 & 8: Sales vs Profit and Discount vs Profit."""
    c1, c2 = st.columns(2)

    hover_cols = [c for c in ["Sub-Category", "Product Name", "Discount", "Region"] if c in filtered_df.columns]

    with c1:
        with st.container(border=True):
            fig_sp = px.scatter(
                filtered_df,
                x="Sales",
                y="Profit",
                color="Category",
                opacity=0.72,
                title="Chart 7: Sales vs Profit by Category",
                labels={"Sales": "Sales ($)", "Profit": "Profit ($)"},
                hover_data=hover_cols,
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_sp.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
            apply_chart_theme(fig_sp, height=400)
            st.plotly_chart(fig_sp, width="stretch")

    with c2:
        with st.container(border=True):
            fig_dp = px.scatter(
                filtered_df,
                x="Discount",
                y="Profit",
                color="Category",
                opacity=0.68,
                title="Chart 8: Discount vs Profit",
                labels={"Discount": "Discount Rate (0.0 to 0.8)", "Profit": "Profit ($)"},
                hover_data=[c for c in ["Sub-Category", "Sales", "Region"] if c in filtered_df.columns],
                color_discrete_sequence=COLOR_PALETTE,
            )
            fig_dp.add_hline(
                y=0,
                line_dash="dash",
                line_color="#F43F5E",
                annotation_text="Break-even ($0)",
                annotation_position="top right",
            )
            apply_chart_theme(fig_dp, height=400)
            st.plotly_chart(fig_dp, width="stretch")


# ---------------------------------------------------------------------------
# Dynamic Business Insights
# ---------------------------------------------------------------------------
def render_business_insights(filtered_df: pd.DataFrame) -> None:
    """Compute and display data-backed business insights from filtered records."""
    st.subheader("Key Business Insights (Calculated from Active Data)", anchor=False)

    monthly_sales = filtered_df.groupby("Order Month Label", sort=False).agg(
        Sales=("Sales", "sum"), MonthSort=("Order Month", "min")
    )
    monthly_sales = monthly_sales.sort_values("Sales", ascending=False)
    top_month_name = monthly_sales.index[0]
    top_month_val = float(monthly_sales.iloc[0]["Sales"])

    cat_summary = filtered_df.groupby("Category").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    top_sales_cat = cat_summary["Sales"].idxmax()
    top_sales_cat_val = float(cat_summary.loc[top_sales_cat, "Sales"])
    top_profit_cat = cat_summary["Profit"].idxmax()
    top_profit_cat_val = float(cat_summary.loc[top_profit_cat, "Profit"])

    sub_profit = filtered_df.groupby("Sub-Category")["Profit"].sum()
    best_sub = sub_profit.idxmax()
    best_sub_val = float(sub_profit.loc[best_sub])
    worst_sub = sub_profit.idxmin()
    worst_sub_val = float(sub_profit.loc[worst_sub])

    reg_sales = filtered_df.groupby("Region")["Sales"].sum()
    top_region = reg_sales.idxmax()
    top_region_val = float(reg_sales.loc[top_region])

    # Discount vs Profit correlation
    if filtered_df["Discount"].nunique() > 1 and filtered_df["Profit"].nunique() > 1:
        disc_corr = float(filtered_df["Discount"].corr(filtered_df["Profit"]))
        corr_text = f"{disc_corr:.3f}"
    else:
        corr_text = "N/A (constant values in selection)"

    zero_disc = filtered_df[filtered_df["Discount"] == 0]["Profit"]
    high_disc = filtered_df[filtered_df["Discount"] > 0.20]["Profit"]
    zero_disc_avg = f"${zero_disc.mean():,.2f}" if not zero_disc.empty else "N/A"
    high_disc_avg = f"${high_disc.mean():,.2f}" if not high_disc.empty else "N/A"

    with st.container(border=True):
        st.markdown(
            f"""
- **Highest-Sales Month:** **{top_month_name}** recorded the highest monthly revenue at **${top_month_val:,.2f}**.
- **Top Revenue Category:** **{top_sales_cat}** leads in total sales with **${top_sales_cat_val:,.2f}**.
- **Most Profitable Category:** **{top_profit_cat}** generated the highest total profit at **${top_profit_cat_val:,.2f}**.
- **Sub-Category Extremes:** **{best_sub}** is the most profitable sub-category (**${best_sub_val:,.2f}**), whereas **{worst_sub}** is the weakest (**${worst_sub_val:,.2f}**).
- **Strongest Region:** **{top_region}** leads regional sales with **${top_region_val:,.2f}**.
- **Discount & Profitability Relationship:** The Pearson correlation between `Discount` and `Profit` in the current view is **{corr_text}**. Orders with **0% discount** average **{zero_disc_avg}** profit, compared to **{high_disc_avg}** for orders with **>20% discount**. *(Note: Observed correlation highlights an association in historical transactions and does not automatically prove causation.)*
            """
        )


# ---------------------------------------------------------------------------
# Main Application Entry Point
# ---------------------------------------------------------------------------
def main() -> None:
    st.title("E-Commerce Sales Data Visualization Dashboard", anchor=False)
    st.markdown(
        "Interactive visual analytics dashboard for **CodeAlpha Data Analytics Internship — Task 3 (Data Visualization)**. "
        "Explore sales trends, category profitability, regional performance, and discount relationships using `Sample_Superstore.csv`."
    )

    try:
        df, validation = load_and_validate_data(DATA_PATH)
    except (FileNotFoundError, ValueError) as err:
        st.error(f"Unable to load dataset: {err}", icon=":material/error:")
        st.stop()

    init_filter_state(df)
    filtered_df, filter_summary = apply_filters(df)

    # Data Validation Summary (collapsible so it stays clean)
    with st.expander("Data Validation & Cleaning Summary", icon=":material/verified:"):
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Raw CSV Rows", f"{validation['raw_rows']:,}")
        v2.metric("Non-Transaction Rows Removed", f"{validation['non_transaction_rows_removed']:,}")
        v3.metric("Clean Transaction Rows", f"{validation['clean_rows']:,}")
        v4.metric("Duplicate Rows", f"{validation['duplicate_rows_detected']:,}")
        st.caption(
            f"Date coverage: {validation['date_min']} to {validation['date_max']}. "
            "Trailing rows with missing Order Date and Sales (appended People/Returns sheet metadata) "
            "were removed while preserving all valid transaction records."
        )

    st.caption(filter_summary)

    if filtered_df.empty:
        st.warning(
            "No records match your current filter selection. Please adjust or reset the sidebar filters.",
            icon=":material/filter_alt_off:",
        )
        st.stop()

    # Section 1: KPIs
    render_kpis(filtered_df)
    st.divider()

    # Section 2: Time-Series Trends
    st.subheader("Time-Series Performance", anchor=False)
    render_monthly_trends(filtered_df)

    # Section 3: Category & Sub-Category Performance
    st.subheader("Category & Sub-Category Breakdown", anchor=False)
    render_category_charts(filtered_df)

    # Section 4: Regional & Segment Comparison
    st.subheader("Regional & Customer Segment Performance", anchor=False)
    render_region_and_segment_charts(filtered_df)

    # Section 5: Profitability & Discount Relationships
    st.subheader("Sales, Profit & Discount Relationships", anchor=False)
    render_relationship_charts(filtered_df)

    st.divider()

    # Section 6: Dynamic Business Insights
    render_business_insights(filtered_df)

    # Section 7: Filtered Data Explorer
    st.subheader("Filtered Data Explorer", anchor=False)
    display_cols = [
        c
        for c in [
            "Order ID",
            "Order Date",
            "Region",
            "Segment",
            "Category",
            "Sub-Category",
            "Product Name",
            "Sales",
            "Quantity",
            "Discount",
            "Profit",
        ]
        if c in filtered_df.columns
    ]
    st.dataframe(
        filtered_df[display_cols].sort_values("Order Date", ascending=False),
        hide_index=True,
        width="stretch",
        height=360,
    )

    csv_bytes = filtered_df[display_cols].to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Filtered Data (CSV)",
        data=csv_bytes,
        file_name="filtered_superstore_data.csv",
        mime="text/csv",
        icon=":material/download:",
    )

    st.divider()
    st.caption(
        "Educational Data Visualization Project | CodeAlpha Data Analytics Internship — Task 3 | "
        "Built with Python, Streamlit, Pandas, and Plotly."
    )


if __name__ == "__main__":
    main()
