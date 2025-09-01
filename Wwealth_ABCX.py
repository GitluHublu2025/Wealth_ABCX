import streamlit as st
import pandas as pd
import numpy as np
import altair as alt

# ---------------- Page config ----------------
st.set_page_config(page_title="Global Portfolio Dashboard — Final", layout="wide")
st.title("📈 Global Portfolio Dashboard — Final")

# ---------------- Utility: load CSVs ----------------
def load_stock_csv(file, is_india=True):
    if file is None:
        return pd.DataFrame()
    try:
        df = pd.read_csv(file)
        if "Ticker" not in df.columns:
            st.warning("CSV missing required column 'Ticker'")
            return pd.DataFrame()
        return df
    except Exception as e:
        st.error(f"Error loading stock CSV: {e}")
        return pd.DataFrame()

def load_asset_csv(file, currency):
    if file is None:
        return pd.DataFrame()
    try:
        df = pd.read_csv(file)
        if "Principal" not in df.columns:
            st.warning("CSV missing required column 'Principal'")
            return pd.DataFrame()
        if "InterestRate" not in df.columns:
            # use defaults
            if currency == "INR":
                df["InterestRate"] = 5.0
            else:
                df["InterestRate"] = 2.5
        return df
    except Exception as e:
        st.error(f"Error loading asset CSV: {e}")
        return pd.DataFrame()

# ---------------- Sidebar: uploads & settings ----------------
st.sidebar.header("Uploads & Settings")
india_file = st.sidebar.file_uploader("Upload Indian Portfolio CSV (Ticker,Quantity,AvgCost) — no .NS", type=["csv"])
us_file = st.sidebar.file_uploader("Upload US Portfolio CSV (Ticker,Quantity,AvgCost)", type=["csv"])
bonds_inr_file = st.sidebar.file_uploader("Upload Bonds (INR) CSV", type=["csv"])
bonds_usd_file = st.sidebar.file_uploader("Upload Bonds (USD) CSV", type=["csv"])
fds_inr_file = st.sidebar.file_uploader("Upload FDs (INR) CSV", type=["csv"])
fds_usd_file = st.sidebar.file_uploader("Upload FDs (USD) CSV", type=["csv"])

forex_rate = st.sidebar.number_input("INR/USD Exchange Rate", min_value=40.0, max_value=120.0, value=83.0, step=0.1)

# ---------------- Process Stocks ----------------
def process_stocks(df):
    if df is None or df.empty:
        return pd.DataFrame()
    df["Cost INR"] = df["Quantity"] * df["AvgCost"]
    df["Market Value INR"] = df["Quantity"] * df["PriceINR"]
    df["Cost USD"] = df["Cost INR"] / forex_rate
    df["Market Value USD"] = df["Market Value INR"] / forex_rate
    return df

# ---------------- Load uploaded data ----------------
india_raw = load_stock_csv(india_file, is_india=True)
us_raw = load_stock_csv(us_file, is_india=False)

india_hold = process_stocks(india_raw) if not india_raw.empty else pd.DataFrame()
us_hold = process_stocks(us_raw) if not us_raw.empty else pd.DataFrame()

bonds_inr_df = load_asset_csv(bonds_inr_file, "INR")
bonds_usd_df = load_asset_csv(bonds_usd_file, "USD")
fds_inr_df = load_asset_csv(fds_inr_file, "INR")
fds_usd_df = load_asset_csv(fds_usd_file, "USD")

# ---------------- Holdings display ----------------
def show_holdings_table(df_hold, title, native_currency_label):
    """Display per-holding table with Cost/Market and Return % columns, plus a TOTAL row."""
    if df_hold is None or df_hold.empty:
        st.write(f"{title}: No data.")
        return

    st.write(f"**{title}**")
    display = df_hold.copy()

    # Ensure numeric cols exist
    for col in ["Market Value INR", "Market Value USD", "Cost INR", "Cost USD", "Shares"]:
        if col not in display.columns:
            display[col] = 0.0
        display[col] = pd.to_numeric(display[col], errors="coerce").fillna(0.0)

    # Compute per-row returns
    display["Return % (INR)"] = np.where(
        display["Cost INR"] > 0,
        (display["Market Value INR"] - display["Cost INR"]) / display["Cost INR"] * 100.0,
        np.nan
    )
    display["Return % (USD)"] = np.where(
        display["Cost USD"] > 0,
        (display["Market Value USD"] - display["Cost USD"]) / display["Cost USD"] * 100.0,
        np.nan
    )

    # Round
    display["Market Value INR"] = display["Market Value INR"].round(2)
    display["Market Value USD"] = display["Market Value USD"].round(4)
    display["Cost INR"] = display["Cost INR"].round(2)
    display["Cost USD"] = display["Cost USD"].round(4)
    display["Return % (INR)"] = display["Return % (INR)"].round(2)
    display["Return % (USD)"] = display["Return % (USD)"].round(2)

    # Totals
    total_cost_inr = float(display["Cost INR"].sum())
    total_mv_inr = float(display["Market Value INR"].sum())
    total_cost_usd = float(display["Cost USD"].sum())
    total_mv_usd = float(display["Market Value USD"].sum())
    total_shares = float(display["Shares"].sum())

    total_pl_inr = total_mv_inr - total_cost_inr
    total_pl_usd = total_mv_usd - total_cost_usd

    total_ret_inr = (total_pl_inr / total_cost_inr * 100.0) if total_cost_inr > 0 else np.nan
    total_ret_usd = (total_pl_usd / total_cost_usd * 100.0) if total_cost_usd > 0 else np.nan

    total_row = {
        "Ticker": "TOTAL",
        "Shares": int(total_shares) if not np.isnan(total_shares) else total_shares,
        "Avg Cost (native)": None,
        "Cost INR": round(total_cost_inr, 2),
        "Cost USD": round(total_cost_usd, 4),
        "Market Value INR": round(total_mv_inr, 2),
        "Market Value USD": round(total_mv_usd, 4),
        "Return % (INR)": round(total_ret_inr, 2) if not np.isnan(total_ret_inr) else np.nan,
        "Return % (USD)": round(total_ret_usd, 2) if not np.isnan(total_ret_usd) else np.nan
    }

    display_out = pd.concat([display, pd.DataFrame([total_row])], ignore_index=True)

    cols_to_show = [
        "Ticker", "Shares", "Avg Cost (native)",
        "Cost INR", "Cost USD",
        "Market Value INR", "Market Value USD",
        "Return % (INR)", "Return % (USD)"
    ]
    for c in cols_to_show:
        if c not in display_out.columns:
            display_out[c] = None

    st.dataframe(display_out[cols_to_show], use_container_width=True)

    # Total summary
    st.write(
        f"Total Cost (INR): {total_cost_inr:,.2f} | Market Value (INR): {total_mv_inr:,.2f} | "
        f"Unrealized P/L (INR): {total_pl_inr:,.2f} | Return % (INR): {('N/A' if np.isnan(total_ret_inr) else f'{total_ret_inr:.2f}%')}"
    )
    st.write(
        f"Total Cost (USD): {total_cost_usd:,.4f} | Market Value (USD): {total_mv_usd:,.4f} | "
        f"Unrealized P/L (USD): {total_pl_usd:,.4f} | Return % (USD): {('N/A' if np.isnan(total_ret_usd) else f'{total_ret_usd:.2f}%')}"
    )

# ---------------- Display sections ----------------
show_holdings_table(india_hold, "Indian Portfolio (INR & USD)", "INR")
show_holdings_table(us_hold, "US Portfolio (USD & INR)", "USD")

# The rest of your ROI planner, sensitivity analysis, etc. remain unchanged.
