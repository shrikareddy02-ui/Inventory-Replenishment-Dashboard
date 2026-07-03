import pandas as pd
import math


def read_sales(sales_file):
    """
    Reads the uploaded sales Excel file.
    """
    sales_df = pd.read_excel(sales_file)

    # Remove extra spaces from column names
    sales_df.columns = sales_df.columns.str.strip()

    return sales_df

def read_inventory(inventory_file):
    """
    Reads the uploaded inventory Excel file.
    """
    inventory_df = pd.read_excel(inventory_file)

    inventory_df.columns = inventory_df.columns.str.strip()

    return inventory_df

def read_leadtime():
    """
    Reads the lead time configuration.
    """
    leadtime_df = pd.read_csv("leadtime.csv")

    leadtime_df.columns = leadtime_df.columns.str.strip()

    return leadtime_df

def merge_data(sales_df, inventory_df, leadtime_df):
    """
    Merges sales, inventory and lead time.
    """

    merged_df = pd.merge(
        sales_df,
        inventory_df,
        on=["branch_name", "sku_code"],
        how="left"
    )

    merged_df = pd.merge(
        merged_df,
        leadtime_df,
        on="branch_name",
        how="left"
    )

    # Keep only one product column
    if "subbrand_form_x" in merged_df.columns:
        merged_df.rename(columns={"subbrand_form_x": "product_name"}, inplace=True)

    if "subbrand_form_y" in merged_df.columns:
        merged_df.drop(columns=["subbrand_form_y"], inplace=True)

    return merged_df

def calculate_stock(merged_df):
    """
    Calculates required stock and reorder quantity.
    """

    # Replace missing inventory with 0
    merged_df["current_inventory"] = merged_df["current_inventory"].fillna(0)

    # Required Stock
    merged_df["required_stock"] = (
        merged_df["avg_daily_sales"] *
        merged_df["lead_time"]
    ).apply(math.ceil)

    # Reorder Quantity
    merged_df["reorder_qty"] = (
        merged_df["required_stock"] -
        merged_df["current_inventory"]
    )

    merged_df["reorder_qty"] = merged_df["reorder_qty"].clip(lower=0)

    # Inventory Days
    merged_df["inventory_days"] = (
        merged_df["current_inventory"] /
        merged_df["avg_daily_sales"]
    ).round(2)

    # Avoid divide-by-zero issues
    merged_df["inventory_days"] = merged_df["inventory_days"].replace(
        [float("inf"), -float("inf")],
        0
    ).fillna(0)

    # Status
    merged_df["status"] = merged_df["reorder_qty"].apply(
        lambda x: "Reorder" if x > 0 else "Healthy"
    )

    return merged_df

def generate_output(sales_file, inventory_file):

    sales_df = read_sales(sales_file)

    inventory_df = read_inventory(inventory_file)

    leadtime_df = read_leadtime()

    merged_df = merge_data(
        sales_df,
        inventory_df,
        leadtime_df
    )

    final_df = calculate_stock(merged_df)

    return final_df