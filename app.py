import streamlit as st
import pandas as pd
import plotly.express as px

from calculations import generate_output

# ---------------- PAGE CONFIG ---------------- #

st.set_page_config(
    page_title="Inventory Replenishment Dashboard",
    page_icon="📦",
    layout="wide"
)

st.title("📦 Inventory Replenishment Dashboard")
st.caption("AI Assisted Inventory Recommendation System")

st.divider()

# ---------------- FILE UPLOAD ---------------- #

col1, col2 = st.columns(2)

with col1:
    sales_file = st.file_uploader(
        "Upload 6 Month Sales File",
        type=["xlsx"]
    )

with col2:
    inventory_file = st.file_uploader(
        "Upload Current Inventory File",
        type=["xlsx"]
    )

st.divider()

# ---------------- SESSION STATE ---------------- #

if "sales_name" not in st.session_state:
    st.session_state.sales_name = None

if "inventory_name" not in st.session_state:
    st.session_state.inventory_name = None

if "final_df" not in st.session_state:
    st.session_state.final_df = None

if sales_file is not None and inventory_file is not None:

    if (
        sales_file.name != st.session_state.sales_name
        or inventory_file.name != st.session_state.inventory_name
    ):

        with st.spinner("Generating Recommendation..."):

            st.session_state.final_df = generate_output(
                sales_file,
                inventory_file
            )

        st.session_state.sales_name = sales_file.name
        st.session_state.inventory_name = inventory_file.name

        st.success("Recommendation Generated Successfully")
        

if st.session_state.final_df is not None:

    # ---------------- KPIs ---------------- #

    total_branches = st.session_state.final_df["branch_name"].nunique()

    total_stocking_points = len(st.session_state.final_df)

    reorder_points = len(
        st.session_state.final_df[
            st.session_state.final_df["status"]=="Reorder"
        ]
    )

    total_reorder_qty = int(
        st.session_state.final_df["reorder_qty"].sum()
    )

    c1,c2,c3,c4 = st.columns(4)

    c1.metric(
        "Branches",
        total_branches
    )

    c2.metric(
        "Stocking Points",
        total_stocking_points
    )

    reorder_percent = round(
    reorder_points / total_stocking_points * 100,
    1
    )

    c3.metric(
        "Need Reorder",
        reorder_points,
        f"{reorder_percent}%"
    )
    

    c4.metric(
        "Reorder Qty",
        total_reorder_qty
    )

    st.divider()

    # ---------------- BRANCH SUMMARY ---------------- #

    st.subheader("📍 Branch Wise Summary")

    branch_summary = (
        st.session_state.final_df
        .groupby("branch_name")
        .agg(
            Total_SKUs=("sku_code","count"),
            Need_Reorder=("status",
                            lambda x:(x=="Reorder").sum()),
            Healthy=("status",
                        lambda x:(x=="Healthy").sum()),
            Reorder_Qty=("reorder_qty","sum")
        )
        .reset_index()
    )

    branch_summary["Criticality %"] = (
        branch_summary["Need_Reorder"]
        /
        branch_summary["Total_SKUs"]
        *100
    ).round(1)

    def criticality(score):

        if score>=70:
            return "🔴 High"

        elif score>=40:
            return "🟠 Medium"

        else:
            return "🟢 Low"

    branch_summary["Criticality"] = branch_summary[
        "Criticality %"
    ].apply(criticality)

    branch_summary = branch_summary.sort_values(
        by="Criticality %",
        ascending=False
    )

    st.dataframe(
    branch_summary,
    use_container_width=True
    )
    

    st.divider()

    # ---------------- CHARTS ---------------- #

    left, right = st.columns(2)

    with left:

        st.subheader("📊 Top 10 Branches by Reorder Quantity")

        top_branch = (
            branch_summary
            .sort_values(
                by="Reorder_Qty",
                ascending=False
            )
            .head(10)
        )

        fig = px.bar(
            top_branch,
            x="branch_name",
            y="Reorder_Qty",
            color="Criticality",
            title="Top Branches Requiring Replenishment"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        st.subheader("🥧 Inventory Status")

        pie = (
            st.session_state.final_df["status"]
            .value_counts()
            .reset_index()
        )

        pie.columns = ["Status","Count"]

        fig2 = px.pie(
            pie,
            names="Status",
            values="Count",
            hole=0.45
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

    st.divider()

    # ---------------- BRANCH FILTER ---------------- #

    st.subheader("🔍 Branch-wise Detailed Analysis")

    st.sidebar.header("Filters")

    selected_branch = st.sidebar.selectbox(
        "Select Branch",
        sorted(st.session_state.final_df["branch_name"].unique())
    )

    search_sku = st.sidebar.text_input(
    "Search SKU Code"
    )
            
    branch_df = st.session_state.final_df[
    st.session_state.final_df["branch_name"] == selected_branch
    ]

    if search_sku:
        branch_df = branch_df[
            branch_df["sku_code"].astype(str).str.contains(
                search_sku,
                case=False
            )
        ]


    st.dataframe(
        branch_df,
        use_container_width=True
    )

    st.divider()

    # ---------------- DOWNLOAD ---------------- #


    from io import BytesIO

    buffer = BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        st.session_state.final_df.to_excel(
            writer,
            index=False
        )

    st.download_button(
        "📥 Download Complete Recommendation",
        data=buffer.getvalue(),
        file_name="Inventory_Recommendation.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )