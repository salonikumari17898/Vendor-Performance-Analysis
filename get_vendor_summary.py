
import sqlite3
import pandas as pd
import logging
import os

# Create logs folder if it does not exist
os.makedirs("logs", exist_ok=True)

# Logging configuration
logging.basicConfig(
    filename="logs/get_vendor_summary.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a",
    force=True
)


def create_vendor_summary(conn):
    """
    This function merges different tables to create
    an overall vendor summary.
    """

    vendor_sales_summary = pd.read_sql_query("""
    WITH FreightSummary AS (
        SELECT
            VendorNumber,
            SUM(Freight) AS FreightCost
        FROM vendor_invoice
        GROUP BY VendorNumber
    ),

    PurchaseSummary AS (
        SELECT
            p.VendorNumber,
            p.VendorName,
            p.Brand,
            p.Description,
            p.PurchasePrice,
            pp.Price AS ActualPrice,
            pp.Volume,
            SUM(p.Quantity) AS TotalPurchaseQuantity,
            SUM(p.Dollars) AS TotalPurchaseDollars
        FROM purchases p
        JOIN purchase_prices pp
            ON p.VendorNumber = pp.VendorNumber
            AND p.Brand = pp.Brand
        WHERE p.PurchasePrice > 0
        GROUP BY
            p.VendorNumber,
            p.VendorName,
            p.Brand,
            p.Description,
            p.PurchasePrice,
            pp.Price,
            pp.Volume
    ),

    SalesSummary AS (
        SELECT
            VendorNo,
            Brand,
            SUM(SalesQuantity) AS TotalSalesQuantity,
            SUM(SalesDollars) AS TotalSalesDollars,
            SUM(SalesPrice) AS TotalSalesPrice,
            SUM(ExciseTax) AS TotalExciseTax
        FROM sales
        GROUP BY VendorNo, Brand
    )

    SELECT
        ps.VendorNumber,
        ps.VendorName,
        ps.Brand,
        ps.Description,
        ps.PurchasePrice,
        ps.ActualPrice,
        ps.Volume,
        ps.TotalPurchaseQuantity,
        ps.TotalPurchaseDollars,
        ss.TotalSalesQuantity,
        ss.TotalSalesDollars,
        ss.TotalSalesPrice,
        ss.TotalExciseTax,
        fs.FreightCost

    FROM PurchaseSummary ps

    LEFT JOIN SalesSummary ss
        ON ps.VendorNumber = ss.VendorNo
        AND ps.Brand = ss.Brand

    LEFT JOIN FreightSummary fs
        ON ps.VendorNumber = fs.VendorNumber

    ORDER BY ps.TotalPurchaseDollars DESC
    """, conn)

    return vendor_sales_summary


def clean_data(df):
    """
    This function cleans the data and creates
    new columns for analysis.
    """

    # Convert Volume into numeric data
    df["Volume"] = pd.to_numeric(df["Volume"], errors="coerce")

    # Remove extra spaces from text columns
    df["VendorName"] = df["VendorName"].fillna("").str.strip()
    df["Description"] = df["Description"].fillna("").str.strip()

    # Fill missing numeric values with 0
    df = df.fillna(0)

    # Create new columns for better analysis
    df["GrossProfit"] = (
        df["TotalSalesDollars"] - df["TotalPurchaseDollars"]
    )

    df["ProfitMargin"] = (
        df["GrossProfit"] /
        df["TotalSalesDollars"].replace(0, float("nan"))
    ) * 100

    df["StockTurnover"] = (
        df["TotalSalesQuantity"] /
        df["TotalPurchaseQuantity"].replace(0, float("nan"))
    )

    df["SalestoPurchaseRatio"] = (
        df["TotalSalesDollars"] /
        df["TotalPurchaseDollars"].replace(0, float("nan"))
    )

    # Replace missing values created by division by zero
    df = df.fillna(0)

    return df


def ingest_db(df, table_name, conn):
    """Save the DataFrame into the SQLite database."""

    df.to_sql(
        table_name,
        con=conn,
        if_exists="replace",
        index=False
    )

    logging.info("%s table created successfully", table_name)


if __name__ == "__main__":

    # Create database connection
    conn = sqlite3.connect("inventory.db")

    try:
        logging.info("Creating Vendor Summary Table...")

        summary_df = create_vendor_summary(conn)
        logging.info("Summary created successfully")
        logging.info("\n%s", summary_df.head())

        logging.info("Cleaning Data...")

        clean_df = clean_data(summary_df)
        logging.info("Data cleaning completed")
        logging.info("\n%s", clean_df.head())

        logging.info("Ingesting data...")

        ingest_db(clean_df, "vendor_sales_summary", conn)

        logging.info("Completed successfully")

    except Exception:
        logging.exception("An error occurred")

    finally:
        conn.close()
