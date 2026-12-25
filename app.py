import streamlit as st
import yfinance as yf
import pandas as pd
import requests
import io
from google import genai

st.set_page_config(page_title="CK 3-in-1 AI Stock Scanners", layout="wide")
st.title("🔥 CK Pro AI Stock Scanners (3-in-1)")
st.write("Nifty 500, Top Midcap અને **All NSE Cash** શેરો માટે **Auto-Scanning + Telegram Excel Alert + Excel Download**.")

# ૧. બેકઅપ માટે Nifty 100 અને ટોપ Midcap લિસ્ટ
NIFTY_100 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "BHARTIARTL.NS", "INFY.NS", "SBIN.NS", "ITC.NS",
    "HINDUNILVR.NS", "LT.NS", "BAJFINANCE.NS", "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS", "ADANIENT.NS",
    "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "TATAMOTORS.NS", "NTPC.NS", "AXISBANK.NS", "DMART.NS",
    "ADANIPORTS.NS", "ULTRACEMCO.NS", "ASIANPAINT.NS", "COALINDIA.NS", "BAJAJFINSV.NS", "BAJAJ-AUTO.NS",
    "POWERGRID.NS", "NESTLEIND.NS", "WIPRO.NS", "M&M.NS", "IOC.NS", "JIOFIN.NS", "HAL.NS", "DLF.NS",
    "VBL.NS", "SIEMENS.NS", "TATASTEEL.NS", "LTIM.NS", "SBILIFE.NS", "ZOMATO.NS", "BEL.NS", "GRASIM.NS",
    "PIDILITIND.NS", "TECHM.NS", "HINDALCO.NS", "TRENT.NS", "INDIGO.NS", "JSWSTEEL.NS", "HDFCLIFE.NS",
    "ADANIPOWER.NS", "ADANIGREEN.NS", "GAIL.NS", "AMBUJACEM.NS", "BANKBARODA.NS", "PNB.NS", "CANBK.NS",
    "INDUSINDBK.NS", "EICHERMOT.NS", "DIVISLAB.NS", "TATAPOWER.NS", "DRREDDY.NS", "CIPLA.NS", "APOLLOHOSP.NS",
    "BPCL.NS", "HEROMOTOCO.NS", "BRITANNIA.NS", "SHREECEM.NS", "TATACONSUM.NS", "TVSMOTOR.NS", "ABB.NS",
    "GODREJCP.NS", "DABUR.NS", "HAVELLS.NS", "CHOLAFIN.NS", "VEDL.NS", "ICICIPRULI.NS", "SBICARD.NS",
    "NAUKRI.NS", "TORNTPHARM.NS", "BOSCHLTD.NS", "JINDALSTEL.NS", "ZYDUSLIFE.NS", "RECLTD.NS", "PFC.NS",
    "MOTHERSON.NS", "ICICIGI.NS", "BAJAJHLDNG.NS", "COLPAL.NS", "MARICO.NS", "BERGEPAINT.NS", "LUPIN.NS",
    "UNITDSPR.NS", "AUROPHARMA.NS", "IDFCFIRSTB.NS", "ASHOKLEY.NS", "CUMMINSIND.NS", "POLYCAB.NS", "CGPOWER.NS"
]

MIDCAP_TOP = [
    "MAHABANK.NS", "UNIONBANK.NS", "INDIANB.NS", "IOB.NS", "FEDERALBNK.NS", "BANKINDIA.NS", "CENTRALBK.NS",
    "IRCTC.NS", "RVNL.NS", "IRFC.NS", "RAILTEL.NS", "CONCOR.NS", "BHEL.NS", "NHPC.NS", "SJVN.NS",
    "SUZLON.NS", "HUDCO.NS", "NBCC.NS", "TATAELXSI.NS", "PERSISTENT.NS", "COFORGE.NS", "KPITTECH.NS",
    "MPHASIS.NS", "LTTS.NS", "OFSS.NS", "DIXON.NS", "VOLTAS.NS", "BLUESTARCO.NS", "CROMPTON.NS",
    "ASTRAL.NS", "SUPREMEIND.NS", "PIIND.NS", "SRF.NS", "DEEPAKNTR.NS", "ATUL.NS", "NAVINFLUOR.NS",
    "ALKEM.NS", "BIOCON.NS", "GLENMARK.NS", "IPCALAB.NS", "LAURUSLABS.NS", "SYNGENE.NS", "MAXHEALTH.NS",
    "FORTIS.NS", "LALPATHLAB.NS", "AUBANK.NS", "BANDHANBNK.NS", "YESBANK.NS", "MANAPPURAM.NS", "MUTHOOTFIN.NS",
    "LICHSGFIN.NS", "M&MFIN.NS", "SUNDARMFIN.NS", "POONAWALLA.NS", "ABCAPITAL.NS", "PEL.NS", "EXIDEIND.NS",
    "AMARAJABAT.NS", "BHARATFORG.NS", "APOLLOTYRE.NS", "MRF.NS", "BALKRISIND.NS", "ESCORT.NS", "SONACOMS.NS",
    "OBEROIRLTY.NS", "GODREJPROP.NS", "PRESTIGE.NS", "PHOENIXLTD.NS", "BRIGADE.NS", "NMDC.NS", "SAIL.NS",
    "NATIONALUM.NS", "HINDCOPPER.NS", "GMRINFRA.NS", "JSWENERGY.NS", "TORNTPOWER.NS", "IGL.NS", "MGL.NS",
    "GUJGASLTD.NS", "PETRONET.NS", "UBL.NS", "RADICO.NS", "JUBLFOOD.NS", "DEVYANI.NS", "PAGEIND.NS",
    "ABFRL.NS", "BATAINDIA.NS", "RELAXO.NS", "KAJARIACER.NS", "KALYANKJIL.NS", "TIINDIA.NS", "SCHAEFFLER.NS",
    "SKFINDIA.NS", "THERMAX.NS", "KEI.NS", "APLAPOLLO.NS", "COROMANDEL.NS", "UPL.NS", "CHAMBLFERT.NS",
    "TATACOMM.NS", "IDEA.NS", "INDUSTOWER.NS", "HDFCAMC.NS", "NAM-INDIA.NS", "MFSL.NS", "MCX.NS",
    "BSE.NS", "CDSL.NS", "ANGELONE.NS", "IEX.NS", "TATACHEM.NS", "SOLARINDS.NS", "COCHINSHIP.NS",
    "MAZDOCK.NS", "BDL.NS", "GRSE.NS", "FACT.NS", "RCF.NS", "KPRMILL.NS", "PATANJALI.NS"
]

@st.cache_data(ttl=86400)
def get_nifty_500_list():
    try:
        url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=10)
        if res.status_code == 200:
            df = pd.read_csv(io.StringIO(res.text))
            return [str(sym).strip() + ".NS" for sym in df["Symbol"].dropna().tolist()]
    except Exception:
        pass
    return list(set(NIFTY_100 + MIDCAP_TOP))

@st.cache_data(ttl=86400)
def get_all_nse_cash_list():
    try:
        url = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"
        headers = {"User-Agent": "Mozilla/5.0"}
        res = requests.get(url, headers=headers, timeout=15)
        if res.status_code == 200:
            df = pd.read_csv(io.StringIO(res.text))
            series_col = [c for c in df.columns if "SERIES" in c.upper()][0]
            sym_col = [c for c in df.columns if "SYMBOL" in c.upper()][0]
            eq_df = df[df[series_col].astype(str).str.strip() == "EQ"]
            return [str(s).strip() + ".NS" for s in eq_df[sym_col].dropna().tolist()]
    except Exception:
        pass
    return get_nifty_500_list()

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    return 100 - (100 / (1 + rs))

def send_telegram_alert(message):
    try:
        token = st.secrets.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = st.secrets.get("TELEGRAM_CHAT_ID", "")
        if token and chat_id:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            requests.post(
                url,
                data={"chat_id": chat_id, "text": message, "parse_mode": "HTML"},
                timeout=10
            )
            return True
    except Exception:
        pass
    return False

def to_excel_bytes(df):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="ScanResults")
    return output.getvalue()

def send_telegram_excel(excel_bytes, filename, caption=""):
    try:
        token = st.secrets.get("TELEGRAM_BOT_TOKEN", "")
        chat_id = st.secrets.get("TELEGRAM_CHAT_ID", "")
        if token and chat_id:
            url = f"https://api.telegram.org/bot{token}/sendDocument"
            files = {
                "document": (
                    filename,
                    excel_bytes,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            }
            requests.post(
                url,
                data={"chat_id": chat_id, "caption": caption},
                files=files,
                timeout=15
            )
            return True
    except Exception:
        pass
    return False

def run_ai_analysis(prompt_text):
    st.subheader("🤖 Gemini AI નું ટૂંકું તારણ")
    with st.spinner("AI એનાલિસિસ કરી રહ્યું છે..."):
        try:
            client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash",
                    contents=prompt_text,
                )
            except Exception:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt_text,
                )
            st.write(response.text)
        except Exception:
            st.warning("⚠️ અત્યારે Google AI સર્વર પર વધારે ટ્રાફિક છે (503). ઉપરનું શેરોનું ટેબલ બિલકુલ સાચું છે.")

# કોમન સ્ટોક લિસ્ટ પસંદગી (All NSE Cash સહિત)
group_choice = st.radio(
    "કયા શેર સ્કેન કરવા છે?",
    ["Nifty 500 (Auto)", "All NSE Cash (બધા EQ શેર)", "Nifty 100 + Top Midcap", "ફક્ત Nifty 100"],
    horizontal=True
)

if group_choice == "Nifty 500 (Auto)":
    STOCK_LIST = get_nifty_500_list()
elif group_choice == "All NSE Cash (બધા EQ શેર)":
    STOCK_LIST = get_all_nse_cash_list()
    st.warning("⚠️ All NSE Cash માં 2,000+ શેરો હોવાથી સ્કેનિંગમાં થોડો વધારે સમય (3-6 મિનિટ) લાગી શકે છે.")
elif group_choice == "ફક્ત Nifty 100":
    STOCK_LIST = NIFTY_100
else:
    STOCK_LIST = list(set(NIFTY_100 + MIDCAP_TOP))

st.info(f"કુલ {len(STOCK_LIST)} શેર સ્કેન થશે.")

# ૩ ટેબ બનાવો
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

    t1_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t1_tg")

    if st.button("🚀 1H Bullish BB Blast સ્કેન શરૂ કરો", key="btn_t1"):
        if "GEMINI_API_KEY" not in st.secrets:
            st.error("કૃપા કરીને Streamlit Secrets માં GEMINI_API_KEY ઉમેરો.")
            st.stop()

        blast_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે...")
            try:
                data = yf.download(tickers=" ".join(batch), period="1mo", interval="1h", group_by="ticker", threads=True, progress=False)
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

                            indices = range(len(df) - 14, len(df)) if scan_mode_1 == "છેલ્લા 10 દિવસ (Last 10 Days)" else [len(df) - 10]
                            mcap_cr, mcap_checked = None, False

                            for i in indices:
                                if i < 2:
                                    continue
                                latest, prev = df.iloc[i], df.iloc[i - 1]
                                if not ((latest["Close"] > latest["Upper"]) and (prev["Close"] <= prev["Upper"])):
                                    continue

                                vol_ratio = (latest["Volume"] / prev["Vol_Avg20"]) if prev["Vol_Avg20"] > 0 else 0
                                rsi_val = latest["RSI"]
                                candle_range = latest["High"] - latest["Low"]
                                candle_body = latest["Close"] - latest["Open"]
                                body_pct = (candle_body / candle_range * 100) if (candle_range > 0 and candle_body > 0) else 0

                                if (not t1_use_vol or vol_ratio >= t1_vol) and (not t1_use_rsi or rsi_val >= t1_rsi) and (not t1_use_body or (candle_body > 0 and body_pct >= t1_body)):
                                    if t1_use_mcap and not mcap_checked:
                                        mcap_checked = True
                                        try:
                                            mr = yf.Ticker(sym).fast_info.get("market_cap", None)
                                            mcap_cr = mr / 1e7 if mr else None
                                        except Exception:
                                            mcap_cr = None
                                        if mcap_cr is not None and mcap_cr < t1_mcap:
                                            break

                                    blast_results.append({
                                        "શેર": sym.replace(".NS", ""),
                                        "સમય": str(df.index[i])[:16],
                                        "ભાવ (₹)": round(latest["Close"], 2),
                                        "Range (₹)": round(candle_range, 2),
                                        "Body %": round(body_pct, 1),
                                        "M-Cap (₹ Cr)": round(mcap_cr, 0) if mcap_cr else "N/A",
                                        "RSI (14)": round(rsi_val, 1),
                                        "Vol (x)": round(vol_ratio, 2),
                                        "BB Squeeze %": round(prev["BandWidth"], 2)
                                    })
                    except Exception:
                        continue
            except Exception:
                pass
            progress_bar.progress((idx + 1) / len(batches))

        status_text.empty()
        progress_bar.empty()

        if blast_results:
            st.success(f"🎉 કુલ {len(blast_results)} મજબૂત 1H Bullish BB Blast સિગ્નલ મળ્યા છે!")
            res_df = pd.DataFrame(blast_results)
            st.dataframe(res_df, use_container_width=True)
            excel_bytes = to_excel_bytes(res_df)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો (1H BB Blast)",
                excel_bytes,
                "1h_bullish_bb_blast.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t1_tg:
                msg = f"<b>🟢 1H Bullish BB Blast ({len(blast_results)} શેર)</b>\nBody: {t1_body}%+ | {scan_mode_1}\n\n"
                for r in blast_results[:15]:
                    msg += f"• <b>{r['શેર']}</b> | ₹{r['ભાવ (₹)']} | Body: {r['Body %']}%\n  RSI: {r['RSI (14)']} | Vol: {r['Vol (x)']}x | {r['સમય']}\n"
                if send_telegram_alert(msg):
                    send_telegram_excel(excel_bytes, "1h_bullish_bb_blast.xlsx", "1H Bullish BB Blast Excel Report")
                    st.success("📲 Telegram પર મેસેજ અને Excel ફાઇલ બંને મોકલી દેવાયા છે!")
                else:
                    st.warning("Telegram મેસેજ ન ગયો — Secrets ચેક કરો.")

            run_ai_analysis("નીચેના 1-Hour Bullish BB Blast શેરોનું ટૂંકમાં અને સરળ ગુજરાતીમાં એનાલિસિસ કરો:\n" + res_df.to_string(index=False))
        else:
            st.info("આ ફિલ્ટર મુજબ અત્યારે કોઈ શેર મળ્યો નથી.")

# ==================== TAB 2: MTF BB + SMA 20 Pro ====================
with tab2:
    st.subheader("MTF Bollinger Band + Daily SMA 20 Crossover (Pro)")
    st.caption("Monthly & Weekly Close > Upper BB (20,2) | Daily Close Crossed Above SMA 20 | Close > ₹100")

    scan_mode_2 = st.radio(
        "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
        ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Latest)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
        horizontal=True,
        key="t2_mode"
    )

    d1, d2, d3, d4 = st.columns(4)
    with d1:
        t2_rsi = st.slider("Daily Min RSI (14)", 50, 75, 60, key="t2_r")
    with d2:
        t2_vol = st.slider("Daily Min Volume (x)", 1.0, 3.0, 1.5, 0.1, key="t2_v")
    with d3:
        t2_body = st.slider("Min Green Body (%)", 50, 90, 70, 5, key="t2_b")
    with d4:
        t2_price = st.number_input("Min Price (₹)", 10, 5000, 100, 10, key="t2_p")

    t2_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t2_tg")

    if st.button("🚀 MTF BB + SMA 20 સ્કેન શરૂ કરો", key="btn_t2"):
        if "GEMINI_API_KEY" not in st.secrets:
            st.error("કૃપા કરીને Streamlit Secrets માં GEMINI_API_KEY ઉમેરો.")
            st.stop()

        mtf_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે (Daily + Weekly + Monthly)...")
            try:
                data = yf.download(tickers=" ".join(batch), period="3y", interval="1d", group_by="ticker", threads=True, progress=False)
                for sym in batch:
                    try:
                        df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                        if len(df) < 120:
                            continue

                        df["SMA20"] = df["Close"].rolling(20).mean()
                        df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)

                        w_df = df["Close"].resample("W").last().dropna()
                        if len(w_df) < 22:
                            continue
                        w_upper = w_df.rolling(20).mean() + (2 * w_df.rolling(20).std())
                        if not (w_df.iloc[-1] > w_upper.iloc[-1]):
                            continue

                        m_df = df["Close"].resample("ME").last().dropna()
                        if len(m_df) < 22:
                            continue
                        m_upper = m_df.rolling(20).mean() + (2 * m_df.rolling(20).std())
                        if not (m_df.iloc[-1] > m_upper.iloc[-1]):
                            continue

                        indices = [len(df) - 2, len(df) - 1] if scan_mode_2 == "છેલ્લા 2 દિવસ (Last 2 Days)" else [len(df) - 1]

                        for i in indices:
                            if i < 2:
                                continue
                            latest, prev = df.iloc[i], df.iloc[i - 1]
                            price_ok = latest["Close"] > t2_price
                            cross_ok = (latest["Close"] > latest["SMA20"]) and (prev["Close"] <= prev["SMA20"])
                            vol_ratio = (latest["Volume"] / prev["Vol_Avg20"]) if prev["Vol_Avg20"] > 0 else 0
                            vol_ok = vol_ratio >= t2_vol
                            rsi_val = latest["RSI"]
                            rsi_ok = rsi_val >= t2_rsi
                            candle_range = latest["High"] - latest["Low"]
                            candle_body = latest["Close"] - latest["Open"]
                            body_pct = (candle_body / candle_range * 100) if (candle_range > 0 and candle_body > 0) else 0
                            body_ok = (candle_body > 0) and (body_pct >= t2_body)

                            if price_ok and cross_ok and vol_ok and rsi_ok and body_ok:
                                mtf_results.append({
                                    "શેર": sym.replace(".NS", ""),
                                    "તારીખ": str(df.index[i])[:10],
                                    "ભાવ (₹)": round(latest["Close"], 2),
                                    "Daily SMA20": round(latest["SMA20"], 2),
                                    "Body %": round(body_pct, 1),
                                    "Range (₹)": round(candle_range, 2),
                                    "RSI (14)": round(rsi_val, 1),
                                    "Vol (x)": round(vol_ratio, 2),
                                    "MTF": "✅ M+W Upper BB"
                                })
                    except Exception:
                        continue
            except Exception:
                pass
            progress_bar.progress((idx + 1) / len(batches))

        status_text.empty()
        progress_bar.empty()

        if mtf_results:
            st.success(f"🎉 કુલ {len(mtf_results)} સુપર-પાવરફુલ MTF BB + SMA 20 શેર મળ્યા છે!")
            res_df2 = pd.DataFrame(mtf_results)
            st.dataframe(res_df2, use_container_width=True)
            excel_bytes2 = to_excel_bytes(res_df2)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો (MTF BB)",
                excel_bytes2,
                "mtf_bb_sma20.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t2_tg:
                msg = f"<b>🚀 MTF BB + SMA 20 Alert ({len(mtf_results)} શેર)</b>\nમોડ: {scan_mode_2}\n\n"
                for r in mtf_results[:15]:
                    msg += f"• <b>{r['શેર']}</b> ({r['તારીખ']}) | ₹{r['ભાવ (₹)']} | Body: {r['Body %']}%\n  RSI: {r['RSI (14)']} | Vol: {r['Vol (x)']}x\n"
                if send_telegram_alert(msg):
                    send_telegram_excel(excel_bytes2, "mtf_bb_sma20.xlsx", "MTF BB + SMA 20 Excel Report")
                    st.success("📲 Telegram પર મેસેજ અને Excel ફાઇલ બંને મોકલી દેવાયા છે!")
                else:
                    st.warning("Telegram મેસેજ ન ગયો — Secrets ચેક કરો.")

            run_ai_analysis("નીચેના MTF Bollinger Band અને Daily SMA 20 Crossover શેરોનું ટૂંકમાં અને સરળ ગુજરાતીમાં એનાલિસિસ કરો:\n" + res_df2.to_string(index=False))
        else:
            st.info("આ બધા કડક નિયમો મુજબ અત્યારે કોઈ શેર મળ્યો નથી.")

# ==================== TAB 3: 52-Week High Breakout ====================
with tab3:
    st.subheader("⭐ 52-Week High / Near-ATH Breakout Pro")
    st.caption("છેલ્લા 1 વર્ષના હાઈ (52-Week High) ની નજીક અથવા તોડી રહેલા શેરો | Volume + RSI + 70% Green Candle")

    scan_mode_3 = st.radio(
        "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
        ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Latest)", "છેલ્લા 10 દિવસ (Last 10 Days)"],
        horizontal=True,
        key="t3_mode"
    )

    e1, e2, e3, e4 = st.columns(4)
    with e1:
        t3_near_pct = st.slider("52W High થી અંતર (%)", 0.0, 10.0, 3.0, 0.5, key="t3_np")
    with e2:
        t3_rsi = st.slider("Daily Min RSI (14)", 50, 75, 60, key="t3_r")
    with e3:
        t3_vol = st.slider("Daily Min Volume (x)", 1.0, 3.0, 1.5, 0.1, key="t3_v")
    with e4:
        t3_body = st.slider("Min Green Body (%)", 50, 90, 70, 5, key="t3_b")

    t3_price = st.number_input("Min Price (₹)", 10, 5000, 100, 10, key="t3_p")
    t3_tg = st.checkbox("📲 પરિણામ અને Excel ઓટોમેટિક Telegram પર મોકલો", value=False, key="t3_tg")

    if st.button("🚀 52-Week High સ્કેન શરૂ કરો", key="btn_t3"):
        if "GEMINI_API_KEY" not in st.secrets:
            st.error("કૃપા કરીને Streamlit Secrets માં GEMINI_API_KEY ઉમેરો.")
            st.stop()

        high_results = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        batch_size = 50
        batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

        for idx, batch in enumerate(batches):
            status_text.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે (52-Week High)...")
            try:
                data = yf.download(tickers=" ".join(batch), period="1y", interval="1d", group_by="ticker", threads=True, progress=False)
                for sym in batch:
                    try:
                        df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                        if len(df) < 100:
                            continue

                        df["Vol_Avg20"] = df["Volume"].rolling(20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)

                        indices = [len(df) - 2, len(df) - 1] if scan_mode_3 == "છેલ્લા 10 દિવસ (Last 10 Days)" else [len(df) - 1]

                        for i in indices:
                            if i < 2:
                                continue
                            latest, prev = df.iloc[i], df.iloc[i - 1]
                            high_52w = df["High"].iloc[:i].max()
                            if high_52w <= 0:
                                continue

                            dist_pct = ((high_52w - latest["Close"]) / high_52w) * 100
                            is_near_or_above = dist_pct <= t3_near_pct
                            price_ok = latest["Close"] > t3_price
                            vol_ratio = (latest["Volume"] / prev["Vol_Avg20"]) if prev["Vol_Avg20"] > 0 else 0
                            vol_ok = vol_ratio >= t3_vol
                            rsi_val = latest["RSI"]
                            rsi_ok = rsi_val >= t3_rsi
                            candle_range = latest["High"] - latest["Low"]
                            candle_body = latest["Close"] - latest["Open"]
                            body_pct = (candle_body / candle_range * 100) if (candle_range > 0 and candle_body > 0) else 0
                            body_ok = (candle_body > 0) and (body_pct >= t3_body)

                            if is_near_or_above and price_ok and vol_ok and rsi_ok and body_ok:
                                status_lbl = "🔥 New 52W High" if latest["Close"] >= high_52w else f"નજીક ({round(dist_pct, 1)}%)"
                                high_results.append({
                                    "શેર": sym.replace(".NS", ""),
                                    "તારીખ": str(df.index[i])[:10],
                                    "ભાવ (₹)": round(latest["Close"], 2),
                                    "52W High (₹)": round(high_52w, 2),
                                    "સ્થિતિ": status_lbl,
                                    "Body %": round(body_pct, 1),
                                    "RSI (14)": round(rsi_val, 1),
                                    "Vol (x)": round(vol_ratio, 2)
                                })
                    except Exception:
                        continue
            except Exception:
                pass
            progress_bar.progress((idx + 1) / len(batches))

        status_text.empty()
        progress_bar.empty()

        if high_results:
            st.success(f"🎉 કુલ {len(high_results)} મજબૂત 52-Week High Breakout શેર મળ્યા છે!")
            res_df3 = pd.DataFrame(high_results)
            st.dataframe(res_df3, use_container_width=True)
            excel_bytes3 = to_excel_bytes(res_df3)
            st.download_button(
                "📥 Excel ડાઉનલોડ કરો (52W High)",
                excel_bytes3,
                "52w_high_breakout.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

            if t3_tg:
                msg = f"<b>⭐ 52-Week High Alert ({len(high_results)} શેર)</b>\nમોડ: {scan_mode_3}\n\n"
                for r in high_results[:15]:
                    msg += f"• <b>{r['શેર']}</b> ({r['તારીખ']}) | ₹{r['ભાવ (₹)']} ({r['સ્થિતિ']})\n  52W High: ₹{r['52W High (₹)']} | RSI: {r['RSI (14)']} | Vol: {r['Vol (x)']}x\n"
                if send_telegram_alert(msg):
                    send_telegram_excel(excel_bytes3, "52w_high_breakout.xlsx", "52-Week High Breakout Excel Report")
                    st.success("📲 Telegram પર મેસેજ અને Excel ફાઇલ બંને મોકલી દેવાયા છે!")
                else:
                    st.warning("Telegram મેસેજ ન ગયો — Secrets ચેક કરો.")

            run_ai_analysis("નીચેના 52-Week High Breakout શેરોનું ટૂંકમાં અને સરળ ગુજરાતીમાં એનાલિસિસ કરો:\n" + res_df3.to_string(index=False))
        else:
            st.info("આ ફિલ્ટર મુજબ અત્યારે કોઈ શેર મળ્યો નથી. '52W High થી અંતર (%)' અથવા સ્લાઈડર થોડા હળવા કરીને ફરી ચેક કરો.")
            openpyxl
