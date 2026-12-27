import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from io import BytesIO
from datetime import datetime

st.set_page_config(page_title="CK Pro AI Stock Scanner", layout="wide")
st.title("📈 CK Pro AI Stock Scanner (10-Day Pro Edition)")

# ==================== HELPER FUNCTIONS ====================
def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def calculate_adx(df, period=14):
    high = df["High"]
    low = df["Low"]
    close = df["Close"]
    plus_dm = high.diff()
    minus_dm = -low.diff()
    plus_dm = plus_dm.where((plus_dm > minus_dm) & (plus_dm > 0), 0.0)
    minus_dm = minus_dm.where((minus_dm > plus_dm) & (minus_dm > 0), 0.0)
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    plus_di = 100 * (plus_dm.rolling(period).mean() / atr.replace(0, np.nan))
    minus_di = 100 * (minus_dm.rolling(period).mean() / atr.replace(0, np.nan))
    dx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan))
    return dx.rolling(period).mean()

def get_gemini_summary(prompt_text):
    if "GEMINI_API_KEY" not in st.secrets:
        return None
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        payload = {"contents": [{"parts": [{"text": prompt_text}]}]}
        resp = requests.post(url, json=payload, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        pass
    return None

def send_to_telegram(message, df_result=None, filename="scan_results.xlsx"):
    if "TELEGRAM_BOT_TOKEN" not in st.secrets or "TELEGRAM_CHAT_ID" not in st.secrets:
        st.error("Streamlit Secrets માં TELEGRAM_BOT_TOKEN અથવા TELEGRAM_CHAT_ID નથી.")
        return
    token = st.secrets["TELEGRAM_BOT_TOKEN"]
    chat_id = st.secrets["TELEGRAM_CHAT_ID"]
    disclaimer = "\n\n⚠️ <i>Disclaimer: Educational & technical scanner data only. No Buy/Sell tips or SEBI-registered advisory.</i>"
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data={"chat_id": chat_id, "text": message + disclaimer, "parse_mode": "HTML"},
            timeout=15
        )
        if df_result is not None and not df_result.empty:
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                df_result.to_excel(writer, index=False, sheet_name="Scan_Results")
            buffer.seek(0)
            requests.post(
                f"https://api.telegram.org/bot{token}/sendDocument",
                data={"chat_id": chat_id, "caption": f"📊 {filename}"},
                files={"document": (filename, buffer, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                timeout=30
            )
        st.success("✅ Telegram પર મેસેજ અને Excel ફાઇલ મોકલાઈ ગઈ છે!")
    except Exception as e:
        st.warning(f"Telegram એરર: {e}")

def to_excel_bytes(df):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Scan_Results")
    return buffer.getvalue()

@st.cache_data(ttl=86400)
def get_market_cap_cr(symbol):
    try:
        info = yf.Ticker(symbol).fast_info
        mcap = getattr(info, "market_cap", None)
        if mcap:
            return round(mcap / 1e7, 2)
    except Exception:
        pass
    return None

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

# ટેબ્સ બનાવો
tab1, tab2, tab3 = st.tabs([
    "🔥 1: Intraday BB Blast (1H/15m)",
    "🚀 2: Swing MTF (M/W BB + D SMA20)",
    "📈 3: Real Trend Scanner"
])

# ==================== TAB 1: INTRADAY BULLISH BB BLAST (1H / 15m) ====================
with tab1:
    st.subheader("Intraday Bullish BB Blast Pro (1H / 15m — 70%+ Green Candle)")
    col_tf, col_mode = st.columns(2)
    with col_tf:
        t1_tf = st.radio(
            "ટાઈમફ્રેમ પસંદ કરો:",
            ["1h", "15m"],
            horizontal=True,
            key="t1_tf"
        )
    with col_mode:
        scan_mode_1 = st.radio(
            "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
            ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Confirmed)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
            horizontal=True,
            key="t1_mode"
        )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        t1_use_vol = st.checkbox("Volume Filter", value=True, key="t1_uv")
        t1_vol = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.5, 0.1, disabled=not t1_use_vol, key="t1_vol")
    with c2:
        t1_use_rsi = st.checkbox("RSI (14) Filter", value=True, key="t1_ur")
        t1_rsi = st.slider("Min RSI", 50, 75, 60, disabled=not t1_use_rsi, key="t1_rsi")
    with c3:
        t1_use_body = st.checkbox("Powerful Green Candle", value=True, key="t1_ub")
        t1_body = st.slider("ઓછામાં ઓછી બોડી (%)", 50, 90, 70, 5, disabled=not t1_use_body, key="t1_body")
    with c4:
        t1_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t1_um")
        t1_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t1_use_mcap, key="t1_mcap")

    t1_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t1_tg")

    if st.button("🚀 Intraday BB Blast સ્કેન શરૂ કરો", key="btn_t1"):
        results_t1 = []
        progress = st.progress(0)
        status = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        yf_period = "1mo" if t1_tf == "15m" else "2mo"
        candles_10d = 250 if t1_tf == "15m" else 70

        for idx, batch in enumerate(batches):
            status.text(f"બેચ {idx+1}/{len(batches)} ({t1_tf}) સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period=yf_period, interval=t1_tf, group_by="ticker", progress=False, threads=True)
            except Exception:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) >= 35:
                        df["SMA20"] = df["Close"].rolling(20).mean()
                        df["STD20"] = df["Close"].rolling(20).std()
                        df["Upper"] = df["SMA20"] + (2 * df["STD20"])
                        df["Lower"] = df["SMA20"] - (2 * df["STD20"])
                        df["BandWidth"] = ((df["Upper"] - df["Lower"]) / df["SMA20"]) * 100
                        df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)

                        indices = (
                            range(max(21, len(df) - candles_10d), len(df))
                            if scan_mode_1 == "છેલ્લા 10 દિવસ (Last 10 Days)"
                            else [len(df) - 1]
                        )
                        mcap_cr, mcap_checked = None, False

                        for i in indices:
                            row = df.iloc[i]
                            prev = df.iloc[i - 1]
                            if pd.isna(row["Upper"]) or pd.isna(prev["Upper"]) or pd.isna(row["RSI"]) or pd.isna(row["Vol_Avg20"]):
                                continue

                            candle_range = row["High"] - row["Low"]
                            body_pct = ((row["Close"] - row["Open"]) / candle_range * 100) if candle_range > 0 else 0
                            vol_ratio = (row["Volume"] / row["Vol_Avg20"]) if row["Vol_Avg20"] > 0 else 0

                            cond_bb = (row["Close"] > row["Upper"]) and (prev["Close"] <= prev["Upper"]) and (row["Close"] > row["Open"])
                            cond_vol = (vol_ratio >= t1_vol) if t1_use_vol else True
                            cond_rsi = (row["RSI"] >= t1_rsi) if t1_use_rsi else True
                            cond_body = (body_pct >= t1_body) if t1_use_body else True

                            if cond_bb and cond_vol and cond_rsi and cond_body:
                                if t1_use_mcap and not mcap_checked:
                                    mcap_cr = get_market_cap_cr(sym)
                                    mcap_checked = True
                                if t1_use_mcap and (mcap_cr is None or mcap_cr < t1_mcap):
                                    break
                                results_t1.append({
                                    "Symbol": sym.replace(".NS", ""),
                                    "TF": t1_tf,
                                    "Date/Time": str(df.index[i])[:16],
                                    "Close": round(float(row["Close"]), 2),
                                    "RSI(14)": round(float(row["RSI"]), 1),
                                    "Volume(x)": round(float(vol_ratio), 2),
                                    "Body(%)": round(float(body_pct), 1),
                                    "BandWidth(%)": round(float(row["BandWidth"]), 2),
                                    "M-Cap(Cr)": mcap_cr if mcap_cr else "N/A"
                                })
                except Exception:
                    continue
            progress.progress((idx + 1) / len(batches))

        status.empty()
        if results_t1:
            res_df1 = pd.DataFrame(results_t1)
            st.success(f"✅ કુલ {len(res_df1)} Intraday BB Blast ({t1_tf}) સેટઅપ મળ્યા!")
            st.dataframe(res_df1, use_container_width=True)

            ai_note = get_gemini_summary(
                f"ગુજરાતીમાં 3-4 ટૂંકા પોઇન્ટ્સમાં આ NSE ઇન્ટ્રાડે સ્ટોક સ્કેનર પરિણામનું શૈક્ષણિક (Educational) ટેકનિકલ વિશ્લેષણ આપો (કોઈ Buy/Sell ટિપ્સ વગર):\n{res_df1.head(10).to_string(index=False)}"
            )
            if ai_note:
                st.markdown("### 🤖 AI ટેકનિકલ એનાલિસિસ")
                st.info(ai_note)

            fname1 = f"Intraday_BB_Blast_{t1_tf}_10D_{datetime.now().strftime('%Y%m%d')}.xlsx"
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=to_excel_bytes(res_df1),
                file_name=fname1,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            if t1_tg:
                msg = f"🔥 <b>Intraday BB Blast ({t1_tf})</b>\nકુલ સેટઅપ: {len(res_df1)}"
                send_to_telegram(msg, res_df1, fname1)
        else:
            st.info("આ શરતો મુજબ કોઈ શેર મળ્યો નથી.")
            # ==================== TAB 2: SWING MTF (Monthly/Weekly > Upper BB + Daily Crossed SMA 20) ====================
with tab2:
    st.subheader("Swing Trading MTF: Monthly & Weekly > Upper BB + Daily Crossed SMA 20")
    st.caption("શરતો: Monthly Close > Monthly Upper BB(20,2) | Weekly Close > Weekly Upper BB(20,2) | Daily Crossed Above SMA 20 | Price > ₹100")

    scan_mode_2 = st.radio(
        "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
        ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Confirmed)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
        horizontal=True,
        key="t2_mode"
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        t2_use_vol = st.checkbox("Volume Filter", value=True, key="t2_uv")
        t2_vol = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.5, 0.1, disabled=not t2_use_vol, key="t2_vol")
    with c2:
        t2_use_rsi = st.checkbox("RSI (14) Filter", value=True, key="t2_ur")
        t2_rsi = st.slider("Min RSI", 45, 75, 55, disabled=not t2_use_rsi, key="t2_rsi")
    with c3:
        t2_use_body = st.checkbox("Powerful Green Candle", value=True, key="t2_ub")
        t2_body = st.slider("ઓછામાં ઓછી બોડી (%)", 50, 90, 70, 5, disabled=not t2_use_body, key="t2_body")
    with c4:
        t2_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t2_um")
        t2_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t2_use_mcap, key="t2_mcap")

    t2_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t2_tg")

    if st.button("🚀 Swing MTF સ્કેન શરૂ કરો", key="btn_t2"):
        results_t2 = []
        progress = st.progress(0)
        status = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status.text(f"બેચ {idx+1}/{len(batches)} (Monthly + Weekly + Daily) સ્કેન થઈ રહી છે...")
            try:
                data_d = yf.download(tickers=" ".join(batch), period="6mo", interval="1d", group_by="ticker", progress=False, threads=True)
                data_w = yf.download(tickers=" ".join(batch), period="2y", interval="1wk", group_by="ticker", progress=False, threads=True)
                data_m = yf.download(tickers=" ".join(batch), period="5y", interval="1mo", group_by="ticker", progress=False, threads=True)
            except Exception:
                continue

            for sym in batch:
                try:
                    # 1. MONTHLY > UPPER BB (20, 2)
                    df_m = data_m[sym].dropna() if len(batch) > 1 else data_m.dropna()
                    if len(df_m) < 21:
                        continue
                    m_sma20 = df_m["Close"].rolling(20).mean().iloc[-1]
                    m_std20 = df_m["Close"].rolling(20).std().iloc[-1]
                    m_upper = m_sma20 + (2 * m_std20)
                    if not (df_m["Close"].iloc[-1] > m_upper):
                        continue

                    # 2. WEEKLY > UPPER BB (20, 2)
                    df_w = data_w[sym].dropna() if len(batch) > 1 else data_w.dropna()
                    if len(df_w) < 21:
                        continue
                    w_sma20 = df_w["Close"].rolling(20).mean().iloc[-1]
                    w_std20 = df_w["Close"].rolling(20).std().iloc[-1]
                    w_upper = w_sma20 + (2 * w_std20)
                    if not (df_w["Close"].iloc[-1] > w_upper):
                        continue

                    # 3. DAILY CROSSED ABOVE SMA 20 + PRICE > 100
                    df_d = data_d[sym].dropna() if len(batch) > 1 else data_d.dropna()
                    if len(df_d) < 30:
                        continue
                    df_d["SMA20"] = df_d["Close"].rolling(20).mean()
                    df_d["Vol_Avg20"] = df_d["Volume"].rolling(20).mean()
                    df_d["RSI"] = calculate_rsi(df_d["Close"], 14)

                    indices_t2 = (
                        range(max(21, len(df_d) - 10), len(df_d))
                        if scan_mode_2 == "છેલ્લા 10 દિવસ (Last 10 Days)"
                        else [len(df_d) - 1]
                    )

                    mcap_cr, mcap_checked = None, False
                    for i in indices_t2:
                        row = df_d.iloc[i]
                        prev = df_d.iloc[i - 1]
                        if pd.isna(row["SMA20"]) or pd.isna(prev["SMA20"]) or pd.isna(row["Vol_Avg20"]):
                            continue

                        candle_range = row["High"] - row["Low"]
                        body_pct = ((row["Close"] - row["Open"]) / candle_range * 100) if candle_range > 0 else 0
                        vol_ratio = (row["Volume"] / row["Vol_Avg20"]) if row["Vol_Avg20"] > 0 else 0

                        cond_price = row["Close"] > 100
                        cond_cross = (prev["Close"] <= prev["SMA20"]) and (row["Close"] > row["SMA20"]) and (row["Close"] > row["Open"])
                        cond_vol = (vol_ratio >= t2_vol) if t2_use_vol else True
                        cond_rsi = (row["RSI"] >= t2_rsi) if (t2_use_rsi and not pd.isna(row["RSI"])) else (not t2_use_rsi)
                        cond_body = (body_pct >= t2_body) if t2_use_body else True

                        if cond_price and cond_cross and cond_vol and cond_rsi and cond_body:
                            if t2_use_mcap and not mcap_checked:
                                mcap_cr = get_market_cap_cr(sym)
                                mcap_checked = True
                            if t2_use_mcap and (mcap_cr is None or mcap_cr < t2_mcap):
                                break
                            results_t2.append({
                                "Symbol": sym.replace(".NS", ""),
                                "Date": str(df_d.index[i])[:10],
                                "Close": round(float(row["Close"]), 2),
                                "Daily SMA20": round(float(row["SMA20"]), 2),
                                "Monthly > UBB": "Yes",
                                "Weekly > UBB": "Yes",
                                "RSI(14)": round(float(row["RSI"]), 1) if not pd.isna(row["RSI"]) else "N/A",
                                "Volume(x)": round(float(vol_ratio), 2),
                                "Body(%)": round(float(body_pct), 1),
                                "M-Cap(Cr)": mcap_cr if mcap_cr else "N/A"
                            })
                            break
                except Exception:
                    continue
            progress.progress((idx + 1) / len(batches))

        status.empty()
        if results_t2:
            res_df2 = pd.DataFrame(results_t2)
            st.success(f"✅ કુલ {len(res_df2)} Swing MTF સેટઅપ મળ્યા!")
            st.dataframe(res_df2, use_container_width=True)
            fname2 = f"Swing_MTF_{datetime.now().strftime('%Y%m%d')}.xlsx"
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=to_excel_bytes(res_df2),
                file_name=fname2,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            if t2_tg:
                msg = f"🚀 <b>Swing MTF (M/W > Upper BB + D SMA20)</b>\nકુલ સેટઅપ: {len(res_df2)}"
                send_to_telegram(msg, res_df2, fname2)
        else:
            st.info("આ શરતો મુજબ કોઈ Swing MTF શેર મળ્યો નથી.")

# ==================== TAB 3: REAL TREND SCANNER (52W High વગર) ====================
with tab3:
    st.subheader("Real Trend Scanner (Golden Alignment + ADX + SMA 20)")
    st.caption("શરતો: Close > SMA 50 > SMA 200 | ADX(14) >= 20 | SMA 20 Crossover | Price > ₹100")

    scan_mode_3 = st.radio(
        "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
        ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Confirmed)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
        horizontal=True,
        key="t3_mode"
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        t3_use_vol = st.checkbox("Volume Filter", value=True, key="t3_uv")
        t3_vol = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.5, 0.1, disabled=not t3_use_vol, key="t3_vol")
    with c2:
        t3_use_rsi = st.checkbox("RSI (14) Filter", value=True, key="t3_ur")
        t3_rsi = st.slider("Min RSI", 45, 80, 55, disabled=not t3_use_rsi, key="t3_rsi")
    with c3:
        t3_use_body = st.checkbox("Powerful Green Candle", value=True, key="t3_ub")
        t3_body = st.slider("ઓછામાં ઓછી બોડી (%)", 50, 90, 70, 5, disabled=not t3_use_body, key="t3_body")
    with c4:
        t3_use_mcap = st.checkbox("Market Cap Filter", value=True, key="t3_um")
        t3_mcap = st.number_input("Min M-Cap (₹ Cr)", 50, 50000, 250, 50, disabled=not t3_use_mcap, key="t3_mcap")

    t3_use_adx = st.checkbox("ADX (14) Trend Strength Filter", value=True, key="t3_ua")
    t3_adx = st.slider("Min ADX (14)", 15, 40, 20, disabled=not t3_use_adx, key="t3_adx")
    t3_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t3_tg")

    if st.button("📈 Real Trend સ્કેન શરૂ કરો", key="btn_t3"):
        results_t3 = []
        progress = st.progress(0)
        status = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status.text(f"બેચ {idx+1}/{len(batches)} (Real Trend) સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="1y", interval="1d", group_by="ticker", progress=False, threads=True)
            except Exception:
                continue

            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) >= 210:
                        df["SMA20"] = df["Close"].rolling(20).mean()
                        df["SMA50"] = df["Close"].rolling(50).mean()
                        df["SMA200"] = df["Close"].rolling(200).mean()
                        df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)
                        df["ADX"] = calculate_adx(df, 14)

                        indices_t3 = (
                            range(len(df) - 10, len(df))
                            if scan_mode_3 == "છેલ્લા 10 દિવસ (Last 10 Days)"
                            else [len(df) - 1]
                        )

                        mcap_cr, mcap_checked = None, False
                        for i in indices_t3:
                            row = df.iloc[i]
                            prev = df.iloc[i - 1]
                            if pd.isna(row["SMA200"]) or pd.isna(row["SMA50"]) or pd.isna(row["SMA20"]) or pd.isna(row["Vol_Avg20"]) or pd.isna(row["RSI"]):
                                continue

                            candle_range = row["High"] - row["Low"]
                            body_pct = ((row["Close"] - row["Open"]) / candle_range * 100) if candle_range > 0 else 0
                            vol_ratio = (row["Volume"] / row["Vol_Avg20"]) if row["Vol_Avg20"] > 0 else 0

                            cond_price = row["Close"] > 100
                            cond_align = (row["Close"] > row["SMA50"]) and (row["SMA50"] > row["SMA200"])
                            cond_entry = (prev["Close"] <= prev["SMA20"]) and (row["Close"] > row["SMA20"]) and (row["Close"] > row["Open"])
                            cond_adx = (not pd.isna(row["ADX"]) and row["ADX"] >= t3_adx) if t3_use_adx else True
                            cond_vol = (vol_ratio >= t3_vol) if t3_use_vol else True
                            cond_rsi = (row["RSI"] >= t3_rsi) if t3_use_rsi else True
                            cond_body = (body_pct >= t3_body) if t3_use_body else True

                            if cond_price and cond_align and cond_entry and cond_adx and cond_vol and cond_rsi and cond_body:
                                if t3_use_mcap and not mcap_checked:
                                    mcap_cr = get_market_cap_cr(sym)
                                    mcap_checked = True
                                if t3_use_mcap and (mcap_cr is None or mcap_cr < t3_mcap):
                                    break
                                results_t3.append({
                                    "Symbol": sym.replace(".NS", ""),
                                    "Date": str(df.index[i])[:10],
                                    "Close": round(float(row["Close"]), 2),
                                    "SMA50": round(float(row["SMA50"]), 2),
                                    "SMA200": round(float(row["SMA200"]), 2),
                                    "ADX(14)": round(float(row["ADX"]), 1) if not pd.isna(row["ADX"]) else "N/A",
                                    "RSI(14)": round(float(row["RSI"]), 1),
                                    "Volume(x)": round(float(vol_ratio), 2),
                                    "Body(%)": round(float(body_pct), 1),
                                    "M-Cap(Cr)": mcap_cr if mcap_cr else "N/A"
                                })
                                break
                except Exception:
                    continue
            progress.progress((idx + 1) / len(batches))

        status.empty()
        if results_t3:
            res_df3 = pd.DataFrame(results_t3)
            st.success(f"✅ કુલ {len(res_df3)} Real Trend સેટઅપ મળ્યા!")
            st.dataframe(res_df3, use_container_width=True)
            fname3 = f"Real_Trend_{datetime.now().strftime('%Y%m%d')}.xlsx"
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો",
                data=to_excel_bytes(res_df3),
                file_name=fname3,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            if t3_tg:
                msg = f"📈 <b>Real Trend Scanner</b>\nકુલ સેટઅપ: {len(res_df3)}"
                send_to_telegram(msg, res_df3, fname3)
        else:
            st.info("આ શરતો મુજબ કોઈ Real Trend શેર મળ્યો નથી.")
