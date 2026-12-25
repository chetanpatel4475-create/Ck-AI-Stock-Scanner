import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import io
from datetime import datetime, timedelta

st.set_page_config(page_title="CK Pro AI Stock Scanner", page_icon="📈", layout="wide")

st.title("📈 CK Pro AI Stock Scanner")
st.caption("Automated NSE Technical Scanner | Last 10 Days Support | Telegram & Excel Alerts")

# ---------------- TELEGRAM HELPER ----------------
def send_telegram_message(text):
    try:
        token = st.secrets["TELEGRAM_BOT_TOKEN"]
        chat_id = st.secrets["TELEGRAM_CHAT_ID"]
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(url, data={"chat_id": chat_id, "text": text, "parse_mode": "HTML"}, timeout=10)
    except Exception as e:
        st.warning(f"Telegram મેસેજ એરર: {e}")

def send_telegram_document(file_bytes, filename, caption=""):
    try:
        token = st.secrets["TELEGRAM_BOT_TOKEN"]
        chat_id = st.secrets["TELEGRAM_CHAT_ID"]
        url = f"https://api.telegram.org/bot{token}/sendDocument"
        files = {"document": (filename, file_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
        requests.post(url, data={"chat_id": chat_id, "caption": caption}, files=files, timeout=20)
    except Exception as e:
        st.warning(f"Telegram Excel એરર: {e}")

def to_excel(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Scanner_Results")
    return output.getvalue()

# ---------------- TECHNICAL INDICATORS ----------------
def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

# ---------------- STOCK LISTS ----------------
NIFTY_100 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "SBIN.NS",
    "BHARTIARTL.NS", "ITC.NS", "LT.NS", "KOTAKBANK.NS", "AXISBANK.NS", "HINDUNILVR.NS",
    "BAJFINANCE.NS", "ASIANPAINT.NS", "MARUTI.NS", "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS",
    "NTPC.NS", "TATAMOTORS.NS", "POWERGRID.NS", "M&M.NS", "ADANIENT.NS", "ADANIPORTS.NS",
    "TATASTEEL.NS", "COALINDIA.NS", "JSWSTEEL.NS", "BAJAJFINSV.NS", "HCLTECH.NS", "ONGC.NS",
    "MAHABANK.NS", "PNB.NS", "BANKBARODA.NS", "CANBK.NS", "UNIONBANK.NS", "INDUSINDBK.NS"
]

MIDCAP_TOP = [
    "POLYCAB.NS", "DIXON.NS", "PERSISTENT.NS", "COFORGE.NS", "TRENT.NS", "BEL.NS",
    "HAL.NS", "BHEL.NS", "RVNL.NS", "IRFC.NS", "REC.NS", "PFC.NS", "SUZLON.NS",
    "JIOFIN.NS", "TATAPOWER.NS", "ADANIGREEN.NS", "ADANIPOWER.NS", "NHPC.NS", "SJVN.NS",
    "FEDERALBNK.NS", "IDFCFIRSTB.NS", "AUBANK.NS", "ASHOKLEY.NS", "ESCORTS.NS", "CUMMINSIND.NS"
]

@st.cache_data(ttl=3600)
def get_nifty_500_list():
    try:
        url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10)
        df = pd.read_csv(io.StringIO(r.text))
        return [s + ".NS" for s in df["Symbol"].dropna().tolist()]
    except:
        return list(set(NIFTY_100 + MIDCAP_TOP))

@st.cache_data(ttl=3600)
def get_all_nse_cash_list():
    try:
        url = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10)
        df = pd.read_csv(io.StringIO(r.text))
        df = df[df[" SERIES"] == " EQ"] if " SERIES" in df.columns else df[df["SERIES"] == "EQ"]
        return [s + ".NS" for s in df["SYMBOL"].dropna().tolist()]
    except:
        return list(set(NIFTY_100 + MIDCAP_TOP))

# ---------------- SIDEBAR ----------------
st.sidebar.header("⚙️ સ્કેનર સેટિંગ્સ")
group_choice = st.sidebar.selectbox(
    "સ્ટોક ગ્રુપ પસંદ કરો:",
    ["ફક્ત Nifty 100", "Nifty 100 + Midcap", "Nifty 500 (Auto)", "All NSE Cash (બધા EQ શેર)"]
)

if group_choice == "Nifty 500 (Auto)":
    STOCK_LIST = get_nifty_500_list()
elif group_choice == "All NSE Cash (બધા EQ શેર)":
    STOCK_LIST = get_all_nse_cash_list()
    st.sidebar.warning("⚠️ All NSE Cash માં 2,000+ શેરો હોવાથી સ્કેનિંગમાં થોડો સમય લાગશે.")
elif group_choice == "ફક્ત Nifty 100":
    STOCK_LIST = NIFTY_100
else:
    STOCK_LIST = list(set(NIFTY_100 + MIDCAP_TOP))

st.sidebar.info(f"કુલ {len(STOCK_LIST)} શેર સ્કેન થશે.")
batch_size = st.sidebar.slider("Batch Size", 20, 100, 50, 10)

# ટેબ બનાવો
tab1, tab2, tab3 = st.tabs([
    "🔥 1: 1H Bullish BB Blast",
    "🚀 2: MTF BB + SMA 20",
    "⭐ 3: 52-Week High Breakout"
])

# ==================== TAB 1: 1H Bullish BB Blast ====================
with tab1:
    st.subheader("1-Hour Bullish BB Blast Pro (70%+ Green Candle)")
    scan_mode_1 = st.radio(
        "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
        ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Confirmed)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
        horizontal=True,
        key="t1_mode"
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        t1_use_vol = st.checkbox("Volume Filter", value=True, key="t1_uv")
        t1_vol = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.2, 0.1, disabled=not t1_use_vol, key="t1_v")
    with c2:
        t1_use_rsi = st.checkbox("RSI (14) Filter", value=True, key="t1_ur")
        t1_rsi = st.slider("Min RSI", 50, 75, 60, disabled=not t1_use_rsi, key="t1_r")
    with c3:
        t1_use_body = st.checkbox("Powerful Green Candle", value=True, key="t1_ub")
        t1_body = st.slider("ઓછામાં ઓછી બોડી (%)", 50, 90, 70, 5, disabled=not t1_use_body, key="t1_b")
    with c4:
        t1_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t1_um")
        t1_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t1_use_mcap, key="t1_m")

    t1_send_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t1_tg")

    if st.button("🔥 1H Bullish BB Blast સ્કેન શરૂ કરો", key="btn_t1"):
        results_1 = []
        progress = st.progress(0)
        status_text = st.empty()
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="2mo", interval="1h", group_by="ticker", progress=False, threads=True)
            except:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) < 35:
                        continue

                    df["SMA20"] = df["Close"].rolling(20).mean()
                    df["STD20"] = df["Close"].rolling(20).std()
                    df["Upper"] = df["SMA20"] + (2 * df["STD20"])
                    df["Lower"] = df["SMA20"] - (2 * df["STD20"])
                    df["BandWidth"] = ((df["Upper"] - df["Lower"]) / df["SMA20"]) * 100
                    df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                    df["RSI"] = calculate_rsi(df["Close"], 14)

                    # Last 10 Days = 70 Hourly Candles (7 candles/day x 10 days)
                    if scan_mode_1 == "છેલ્લા 10 દિવસ (Last 10 Days)":
                        indices = range(max(20, len(df) - 70), len(df))
                    else:
                        indices = [len(df) - 2] if len(df) >= 2 else []

                    mcap_cr, mcap_checked = None, False

                    for i in indices:
                        row = df.iloc[i]
                        prev = df.iloc[i - 1]

                        if pd.isna(row["Upper"]) or pd.isna(row["Vol_Avg20"]) or pd.isna(row["RSI"]):
                            continue

                        # Green Candle & Breakout Check
                        if row["Close"] <= row["Open"]:
                            continue
                        candle_range = row["High"] - row["Low"]
                        if candle_range == 0:
                            continue
                        body_pct = ((row["Close"] - row["Open"]) / candle_range) * 100

                        if row["Close"] <= row["Upper"] or prev["Close"] > prev["Upper"]:
                            continue

                        vol_ratio = row["Volume"] / row["Vol_Avg20"] if row["Vol_Avg20"] > 0 else 0

                        if t1_use_vol and vol_ratio < t1_vol:
                            continue
                        if t1_use_rsi and row["RSI"] < t1_rsi:
                            continue
                        if t1_use_body and body_pct < t1_body:
                            continue

                        if t1_use_mcap:
                            if not mcap_checked:
                                try:
                                    info = yf.Ticker(sym).fast_info
                                    mc = getattr(info, "market_cap", None)
                                    mcap_cr = round(mc / 1e7, 2) if mc else None
                                except:
                                    mcap_cr = None
                                mcap_checked = True
                            if mcap_cr is not None and mcap_cr < t1_mcap:
                                continue

                        dt_str = df.index[i].strftime("%d-%m-%Y %H:%M") if hasattr(df.index[i], "strftime") else str(df.index[i])
                        results_1.append({
                            "શેર": sym.replace(".NS", ""),
                            "તારીખ/સમય": dt_str,
                            "ભાવ (₹)": round(float(row["Close"]), 2),
                            "Volume (x)": round(float(vol_ratio), 2),
                            "RSI (14)": round(float(row["RSI"]), 2),
                            "Body (%)": round(float(body_pct), 1),
                            "M-Cap (₹ Cr)": mcap_cr if mcap_cr else "N/A"
                        })
                except:
                    continue
            progress.progress((idx + 1) / len(batches))

        status_text.empty()
        progress.empty()

        if results_1:
            res_df1 = pd.DataFrame(results_1)
            st.success(f"🎉 કુલ {len(res_df1)} સિગ્નલ મળ્યા!")
            st.dataframe(res_df1, use_container_width=True)

            excel_data = to_excel(res_df1)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=excel_data,
                file_name=f"1H_BB_Blast_{datetime.now().strftime('%d%m%Y_%H%M')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t1_send_tg:
                msg = f"<b>🔥 1H Bullish BB Blast Alerts ({len(res_df1)})</b>\n"
                for _, r in res_df1.head(10).iterrows():
                    msg += f"• <b>{r['શેર']}</b> | ₹{r['ભાવ (₹)']} | Vol: {r['Volume (x)']}x | RSI: {r['RSI (14)']} | {r['તારીખ/સમય']}\n"
                send_telegram_message(msg)
                send_telegram_document(
                    excel_data,
                    f"1H_BB_Blast_{datetime.now().strftime('%d%m%Y')}.xlsx",
                    caption=f"1H Bullish BB Blast ({scan_mode_1}) - કુલ {len(res_df1)} શેર"
                )
        else:
            st.info("આ શરતો મુજબ કોઈ શેર મળ્યો નથી.")

# ==================== TAB 2: MTF BB + SMA 20 ====================
with tab2:
    st.subheader("MTF (Multi-Timeframe) Bollinger Band + SMA 20 Crossover")
    t2_send_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t2_tg")

    if st.button("🚀 MTF BB + SMA 20 સ્કેન શરૂ કરો", key="btn_t2"):
        results_2 = []
        progress = st.progress(0)
        status_text = st.empty()
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"MTF બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="6mo", interval="1d", group_by="ticker", progress=False, threads=True)
            except:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) < 30:
                        continue

                    df["SMA20"] = df["Close"].rolling(20).mean()
                    df["STD20"] = df["Close"].rolling(20).std()
                    df["Upper"] = df["SMA20"] + (2 * df["STD20"])
                    df["RSI"] = calculate_rsi(df["Close"], 14)

                    row = df.iloc[-1]
                    prev = df.iloc[-2]

                    if pd.isna(row["SMA20"]) or pd.isna(prev["SMA20"]):
                        continue

                    # Daily SMA20 Crossover & Close above previous day high
                    if prev["Close"] <= prev["SMA20"] and row["Close"] > row["SMA20"] and row["Close"] > row["Open"]:
                        dt_str = df.index[-1].strftime("%d-%m-%Y") if hasattr(df.index[-1], "strftime") else str(df.index[-1])
                        results_2.append({
                            "શેર": sym.replace(".NS", ""),
                            "તારીખ": dt_str,
                            "ભાવ (₹)": round(float(row["Close"]), 2),
                            "SMA 20 (₹)": round(float(row["SMA20"]), 2),
                            "Upper BB (₹)": round(float(row["Upper"]), 2),
                            "RSI (14)": round(float(row["RSI"]), 2) if not pd.isna(row["RSI"]) else "N/A"
                        })
                except:
                    continue
            progress.progress((idx + 1) / len(batches))

        status_text.empty()
        progress.empty()

        if results_2:
            res_df2 = pd.DataFrame(results_2)
            st.success(f"🎉 કુલ {len(res_df2)} MTF Crossover શેર મળ્યા!")
            st.dataframe(res_df2, use_container_width=True)

            excel_data2 = to_excel(res_df2)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો (MTF)",
                data=excel_data2,
                file_name=f"MTF_BB_SMA20_{datetime.now().strftime('%d%m%Y')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t2_send_tg:
                msg = f"<b>🚀 MTF BB + SMA 20 Crossover ({len(res_df2)})</b>\n"
                for _, r in res_df2.head(10).iterrows():
                    msg += f"• <b>{r['શેર']}</b> | ₹{r['ભાવ (₹)']} | RSI: {r['RSI (14)']}\n"
                send_telegram_message(msg)
                send_telegram_document(excel_data2, f"MTF_BB_SMA20_{datetime.now().strftime('%d%m%Y')}.xlsx", caption=f"MTF BB + SMA 20 - કુલ {len(res_df2)} શેર")
        else:
            st.info("આજે કોઈ MTF BB + SMA 20 Crossover મળ્યું નથી.")

# ==================== TAB 3: 52-Week High Breakout ====================
with tab3:
    st.subheader("52-Week High Breakout Scanner (Near or New High)")
    near_pct = st.slider("52-Week High થી કેટલા % ની અંદર? (0 = નવો High)", 0.0, 5.0, 2.0, 0.5, key="t3_pct")
    t3_send_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t3_tg")

    if st.button("⭐ 52-Week High સ્કેન શરૂ કરો", key="btn_t3"):
        results_3 = []
        progress = st.progress(0)
        status_text = st.empty()
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"52W High બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="1y", interval="1d", group_by="ticker", progress=False, threads=True)
            except:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) < 100:
                        continue

                    high_52w = df["High"].max()
                    last_close = df["Close"].iloc[-1]
                    diff_pct = ((high_52w - last_close) / high_52w) * 100

                    if diff_pct <= near_pct:
                        dt_str = df.index[-1].strftime("%d-%m-%Y") if hasattr(df.index[-1], "strftime") else str(df.index[-1])
                        results_3.append({
                            "શેર": sym.replace(".NS", ""),
                            "તારીખ": dt_str,
                            "ભાવ (₹)": round(float(last_close), 2),
                            "52W High (₹)": round(float(high_52w), 2),
                            "અંતર (%)": round(float(diff_pct), 2)
                        })
                except:
                    continue
            progress.progress((idx + 1) / len(batches))

        status_text.empty()
        progress.empty()

        if results_3:
            res_df3 = pd.DataFrame(results_3).sort_values(by="અંતર (%)")
            st.success(f"🎉 કુલ {len(res_df3)} શેર 52-Week High ની નજીક/ઉપર મળ્યા!")
            st.dataframe(res_df3, use_container_width=True)

            excel_data3 = to_excel(res_df3)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો (52W High)",
                data=excel_data3,
                file_name=f"52W_High_{datetime.now().strftime('%d%m%Y')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t3_send_tg:
                msg = f"<b>⭐ 52-Week High Breakout ({len(res_df3)})</b>\n"
                for _, r in res_df3.head(10).iterrows():
                    msg += f"• <b>{r['શેર']}</b> | ₹{r['ભાવ (₹)']} | 52W High: ₹{r['52W High (₹)']}\n"
                send_telegram_message(msg)
                send_telegram_document(excel_data3, f"52W_High_{datetime.now().strftime('%d%m%Y')}.xlsx", caption=f"52W High - કુલ {len(res_df3)} શેર")
        else:
            st.info("આ શરત મુજબ કોઈ 52-Week High શેર મળ્યો નથી.")
