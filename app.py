import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from io import BytesIO
from datetime import datetime
# ==================== STOCK LISTS ====================
NIFTY_100 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
    "BHARTIARTL.NS", "SBIN.NS", "ITC.NS", "LT.NS", "KOTAKBANK.NS",
    "AXISBANK.NS", "HINDUNILVR.NS", "BAJFINANCE.NS", "MARUTI.NS", "M&M.NS",
    "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS", "NTPC.NS", "POWERGRID.NS",
    "TATAMOTORS.NS", "TATASTEEL.NS", "HCLTECH.NS", "ASIANPAINT.NS", "ADANIENT.NS"
]

MIDCAP_TOP = [
    "MAHABANK.NS", "INDIANB.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS", "REC.NS",
    "PFC.NS", "BEL.NS", "HAL.NS", "BHEL.NS", "IRCTC.NS"
]

@st.cache_data(ttl=86400)
def fetch_nse_index_csv(url, fallback):
    try:
        df = pd.read_csv(url)
        col = "Symbol" if "Symbol" in df.columns else "SYMBOL"
        return [f"{s.strip()}.NS" for s in df[col].dropna().unique()]
    except Exception:
        return fallback

def get_nifty_midcap_150():
    return fetch_nse_index_csv(
        "https://archives.nseindia.com/content/indices/ind_niftymidcap150list.csv",
        list(set(NIFTY_100 + MIDCAP_TOP))
    )

def get_nifty_smallcap_250():
    return fetch_nse_index_csv(
        "https://archives.nseindia.com/content/indices/ind_niftysmallcap250list.csv",
        MIDCAP_TOP
    )

def get_nifty_500_list():
    return fetch_nse_index_csv(
        "https://archives.nseindia.com/content/indices/ind_nifty500list.csv",
        list(set(NIFTY_100 + MIDCAP_TOP))
    )

@st.cache_data(ttl=86400)
def get_all_nse_cash_list():
    try:
        url = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
        df = pd.read_csv(url)
        if " SERIES" in df.columns:
            df = df[df[" SERIES"].str.strip() == "EQ"]
        elif "SERIES" in df.columns:
            df = df[df["SERIES"].str.strip() == "EQ"]
        return [f"{s.strip()}.NS" for s in df["SYMBOL"].dropna().unique()]
    except Exception:
        return get_nifty_500_list()

# ==================== GROUP SELECTION ====================
group_choice = st.selectbox(
    "કયા ગ્રુપના શેર સ્કેન કરવા છે?",
    [
        "Nifty 500 (Auto)",
        "Nifty Midcap 150 (Auto)",
        "Nifty Smallcap / Midcap 250 (Auto)",
        "All NSE Cash (બધા EQ શેર)",
        "ફક્ત Nifty 100",
        "Nifty 100 + Midcap Top"
    ]
)

if group_choice == "Nifty 500 (Auto)":
    STOCK_LIST = get_nifty_500_list()
elif group_choice == "Nifty Midcap 150 (Auto)":
    STOCK_LIST = get_nifty_midcap_150()
elif group_choice == "Nifty Smallcap / Midcap 250 (Auto)":
    STOCK_LIST = get_nifty_smallcap_250()
elif group_choice == "All NSE Cash (બધા EQ શેર)":
    STOCK_LIST = get_all_nse_cash_list()
    st.warning("⚠️ All NSE Cash માં 2,000+ શેરો હોવાથી સ્કેનિંગમાં થોડો સમય લાગી શકે છે.")
elif group_choice == "ફક્ત Nifty 100":
    STOCK_LIST = NIFTY_100
else:
    STOCK_LIST = list(set(NIFTY_100 + MIDCAP_TOP))

st.info(f"કુલ {len(STOCK_LIST)} શેર સ્કેન થશે.")
# ==================== TAB 2: MTF BB + SMA 20 ====================
with tab2:
    st.subheader("MTF BB + SMA 20 Crossover (Last 10 Days)")
    c1, c2, c3 = st.columns(3)
    with c1:
        t2_use_vol = st.checkbox("Volume Filter", value=True, key="t2_uv")
        t2_vol = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.2, 0.1, disabled=not t2_use_vol, key="t2_vol")
    with c2:
        t2_use_rsi = st.checkbox("RSI (14) Filter", value=True, key="t2_ur")
        t2_rsi = st.slider("Min RSI", 45, 75, 55, disabled=not t2_use_rsi, key="t2_rsi")
    with c3:
        t2_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t2_um")
        t2_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t2_use_mcap, key="t2_mcap")

    t2_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t2_tg")

    if st.button("🚀 MTF BB + SMA 20 સ્કેન શરૂ કરો", key="btn_t2"):
        results_t2 = []
        progress = st.progress(0)
        status = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="3mo", interval="1d", group_by="ticker", progress=False, threads=True)
            except Exception:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) >= 30:
                        df["SMA20"] = df["Close"].rolling(20).mean()
                        df["STD20"] = df["Close"].rolling(20).std()
                        df["Upper"] = df["SMA20"] + (2 * df["STD20"])
                        df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)

                        mcap_cr, mcap_checked = None, False
                        # છેલ્લા 10 ટ્રેડિંગ દિવસ સ્કેન
                        for i in range(max(20, len(df) - 10), len(df)):
                            row = df.iloc[i]
                            prev = df.iloc[i - 1]
                            if pd.isna(row["SMA20"]) or pd.isna(prev["SMA20"]) or pd.isna(row["Vol_Avg20"]):
                                continue
                            vol_ratio = (row["Volume"] / row["Vol_Avg20"]) if row["Vol_Avg20"] > 0 else 0
                            cond_cross = (prev["Close"] <= prev["SMA20"]) and (row["Close"] > row["SMA20"]) and (row["Close"] >= row["Open"])
                            cond_vol = (vol_ratio >= t2_vol) if t2_use_vol else True
                            cond_rsi = (row["RSI"] >= t2_rsi) if (t2_use_rsi and not pd.isna(row["RSI"])) else (not t2_use_rsi)

                            if cond_cross and cond_vol and cond_rsi:
                                if t2_use_mcap and not mcap_checked:
                                    mcap_cr = get_market_cap_cr(sym)
                                    mcap_checked = True
                                if t2_use_mcap and (mcap_cr is None or mcap_cr < t2_mcap):
                                    break
                                results_t2.append({
                                    "Symbol": sym.replace(".NS", ""),
                                    "Date": str(df.index[i])[:10],
                                    "Close": round(float(row["Close"]), 2),
                                    "SMA20": round(float(row["SMA20"]), 2),
                                    "RSI(14)": round(float(row["RSI"]), 1) if not pd.isna(row["RSI"]) else "N/A",
                                    "Volume(x)": round(float(vol_ratio), 2),
                                    "M-Cap(Cr)": mcap_cr if mcap_cr else "N/A"
                                })
                except Exception:
                    continue
            progress.progress((idx + 1) / len(batches))

        status.empty()
        if results_t2:
            res_df2 = pd.DataFrame(results_t2)
            st.success(f"✅ કુલ {len(res_df2)} MTF BB + SMA 20 સેટઅપ મળ્યા!")
            st.dataframe(res_df2, use_container_width=True)
            fname2 = f"MTF_BB_SMA20_10D_{datetime.now().strftime('%Y%m%d')}.xlsx"
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=to_excel_bytes(res_df2),
                file_name=fname2,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            if t2_tg:
                msg = f"🚀 <b>MTF BB + SMA 20 (Last 10 Days)</b>\nકુલ સેટઅપ: {len(res_df2)}"
                send_to_telegram(msg, res_df2, fname2)
        else:
            st.info("આ શરતો મુજબ કોઈ શેર મળ્યો નથી.")

# ==================== TAB 3: 52-Week High Breakout ====================
with tab3:
    st.subheader("52-Week High Breakout (Last 10 Days)")
    t3_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t3_um")
    t3_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t3_use_mcap, key="t3_mcap")
    t3_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t3_tg")

    if st.button("⭐ 52-Week High સ્કેન શરૂ કરો", key="btn_t3"):
        results_t3 = []
        progress = st.progress(0)
        status = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="1y", interval="1d", group_by="ticker", progress=False, threads=True)
            except Exception:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) >= 200:
                        high_52w = df["High"].iloc[:-10].max()
                        last_10 = df.tail(10)
                        for dt, row in last_10.iterrows():
                            if row["Close"] > high_52w:
                                mcap_cr = get_market_cap_cr(sym) if t3_use_mcap else None
                                if t3_use_mcap and (mcap_cr is None or mcap_cr < t3_mcap):
                                    break
                                results_t3.append({
                                    "Symbol": sym.replace(".NS", ""),
                                    "Date": str(dt)[:10],
                                    "Close": round(float(row["Close"]), 2),
                                    "Prev 52W High": round(float(high_52w), 2),
                                    "M-Cap(Cr)": mcap_cr if mcap_cr else "N/A"
                                })
                                break
                except Exception:
                    continue
            progress.progress((idx + 1) / len(batches))

        status.empty()
        if results_t3:
            res_df3 = pd.DataFrame(results_t3)
            st.success(f"✅ કુલ {len(res_df3)} 52-Week High Breakout મળ્યા!")
            st.dataframe(res_df3, use_container_width=True)
            fname3 = f"52W_High_10D_{datetime.now().strftime('%Y%m%d')}.xlsx"
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=to_excel_bytes(res_df3),
                file_name=fname3,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            if t3_tg:
                msg = f"⭐ <b>52-Week High Breakout (Last 10 Days)</b>\nકુલ સેટઅપ: {len(res_df3)}"
                send_to_telegram(msg, res_df3, fname3)
        else:
            st.info("છેલ્લા 10 દિવસમાં કોઈ 52-Week High Breakout મળ્યું નથી.")
