import streamlit as st
import yfinance as yf
import pandas as pd
import requests
import io
from google import genai

st.set_page_config(page_title="1H Bullish BB Blast Pro", layout="wide")
st.title("🔥 1-Hour Bullish BB Blast Pro Scanner")
st.write("ફક્ત **🟢 Bullish ટ્રેન્ડ** અને **70%+ Powerful Green Candle** વાળા Nifty 500 શેરોનું ઓટો-સ્કેનિંગ + **Telegram Alert**.")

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

# ૨. ફિલ્ટર સેટિંગ્સ
group_choice = st.radio(
    "કયા શેર સ્કેન કરવા છે?",
    ["Nifty 500 (Auto)", "Nifty 100 + Top Midcap", "ફક્ત Nifty 100", "ફક્ત Top Midcap"],
    horizontal=True
)

scan_mode = st.radio(
    "કેટલા સમયનો ડેટા સ્કેન કરવો છે?",
    ["છેલ્લી 1 પૂરી થયેલી કેન્ડલ (Confirmed)", "છેલ્લા 2 દિવસ (Last 2 Days)"],
    horizontal=True
)

col1, col2, col3, col4 = st.columns(4)
with col1:
    use_vol_filter = st.checkbox("Volume Filter (20-Avg)", value=True)
    vol_multiplier = st.slider("વોલ્યુમ (x)", 1.0, 3.0, 1.2, 0.1, disabled=not use_vol_filter)
with col2:
    use_rsi_filter = st.checkbox("RSI (14) Filter", value=True)
    bull_rsi_min = st.slider("Bullish Min RSI", 50, 75, 60, disabled=not use_rsi_filter)
with col3:
    use_strong_candle = st.checkbox("Powerful Green Candle", value=True)
    min_body_pct = st.slider("ઓછામાં ઓછી બોડી (%)", 50, 90, 70, 5, disabled=not use_strong_candle)
with col4:
    use_mcap_filter = st.checkbox("Market Cap Filter", value=True)
    min_mcap_cr = st.number_input("Min M-Cap (₹ Cr)", min_value=50, max_value=50000, value=250, step=50, disabled=not use_mcap_filter)

send_tg = st.checkbox("📲 પરિણામ ઓટોમેટિક Telegram પર મોકલો", value=True)

if group_choice == "Nifty 500 (Auto)":
    STOCK_LIST = get_nifty_500_list()
elif group_choice == "ફક્ત Nifty 100":
    STOCK_LIST = NIFTY_100
elif group_choice == "ફક્ત Top Midcap":
    STOCK_LIST = MIDCAP_TOP
else:
    STOCK_LIST = list(set(NIFTY_100 + MIDCAP_TOP))

st.info(f"કુલ {len(STOCK_LIST)} શેર સ્કેન થશે — ફક્ત 🟢 Bullish BB Blast (Min {min_body_pct}% Body).")

if st.button("🚀 Bullish BB Blast ઓટો-સ્કેન શરૂ કરો"):
    if "GEMINI_API_KEY" not in st.secrets:
        st.error("કૃપા કરીને Streamlit Secrets માં GEMINI_API_KEY ઉમેરો.")
        st.stop()

    blast_results = []
    progress_bar = st.progress(0)
    status_text = st.empty()

    batch_size = 50
    batches = [STOCK_LIST[i:i + batch_size] for i in range(0, len(STOCK_LIST), batch_size)]

    for idx, batch in enumerate(batches):
        status_text.text(f"બેચ {idx+1}/{len(batches)} સ્કેન થઈ રહી છે ({len(batch)} શેર)...")
        try:
            data = yf.download(
                tickers=" ".join(batch),
                period="1mo",
                interval="1h",
                group_by="ticker",
                threads=True,
                progress=False
            )
            for sym in batch:
                try:
                    df = data[sym].dropna() if len(batch) > 1 else data.dropna()
                    if len(df) >= 35:
                        df["SMA20"] = df["Close"].rolling(window=20).mean()
                        df["STD20"] = df["Close"].rolling(window=20).std()
                        df["Upper"] = df["SMA20"] + (2 * df["STD20"])
                        df["Lower"] = df["SMA20"] - (2 * df["STD20"])
                        df["BandWidth"] = ((df["Upper"] - df["Lower"]) / df["SMA20"]) * 100
                        df["Vol_Avg20"] = df["Volume"].rolling(window=20).mean()
                        df["RSI"] = calculate_rsi(df["Close"], 14)

                        if scan_mode == "છેલ્લા 2 દિવસ (Last 2 Days)":
                            indices_to_check = range(len(df) - 14, len(df))
                        else:
                            indices_to_check = [len(df) - 2]

                        mcap_cr = None
                        mcap_checked = False

                        for i in indices_to_check:
                            if i < 2:
                                continue
                            latest = df.iloc[i]
                            prev = df.iloc[i - 1]

                            # ફક્ત Bullish BB Blast ચેક
                            is_bullish_blast = (latest["Close"] > latest["Upper"]) and (prev["Close"] <= prev["Upper"])
                            if not is_bullish_blast:
                                continue

                            vol_ratio = (latest["Volume"] / prev["Vol_Avg20"]) if prev["Vol_Avg20"] > 0 else 0
                            rsi_val = latest["RSI"]

                            # કેન્ડલ રેન્જ અને 70%+ Powerful Green Body ચેક
                            candle_range = latest["High"] - latest["Low"]
                            candle_body = latest["Close"] - latest["Open"]  # ગ્રીન કેન્ડલ માટે પ્લસ હોવી જોઈએ
                            body_pct = (candle_body / candle_range * 100) if (candle_range > 0 and candle_body > 0) else 0

                            vol_ok = (vol_ratio >= vol_multiplier) if use_vol_filter else True
                            rsi_ok = (rsi_val >= bull_rsi_min) if use_rsi_filter else True
                            strong_ok = (candle_body > 0 and body_pct >= min_body_pct) if use_strong_candle else True

                            if vol_ok and rsi_ok and strong_ok:
                                if use_mcap_filter and not mcap_checked:
                                    mcap_checked = True
                                    try:
                                        mcap_raw = yf.Ticker(sym).fast_info.get("market_cap", None)
                                        if mcap_raw:
                                            mcap_cr = mcap_raw / 1e7
                                    except Exception:
                                        mcap_cr = None
                                    if mcap_cr is not None and mcap_cr < min_mcap_cr:
                                        break

                                candle_time = str(df.index[i])[:16]
                                blast_results.append({
                                    "શેર": sym.replace(".NS", ""),
                                    "સમય": candle_time,
                                    "સિગ્નલ": "🟢 Bullish BB Blast",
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
        st.success(f"🎉 કુલ {len(blast_results)} મજબૂત Bullish BB Blast સિગ્નલ મળ્યા છે!")
        result_df = pd.DataFrame(blast_results)
        st.dataframe(result_df, use_container_width=True)

        # CSV Download બટન
        csv_data = result_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Bullish BB Blast ડેટા ડાઉનલોડ કરો (CSV)",
            data=csv_data,
            file_name="bullish_bb_blast_results.csv",
            mime="text/csv"
        )

        # Telegram Alert
        if send_tg:
            msg = f"<b>🟢 1-Hour Bullish BB Blast ({len(blast_results)} શેર)</b>\n"
            msg += f"Body Filter: {min_body_pct}%+ | મોડ: {scan_mode}\n\n"
            for row in blast_results[:15]:
                msg += f"• <b>{row['શેર']}</b> | ભાવ: ₹{row['ભાવ (₹)']}\n"
                msg += f"  સમય: {row['સમય']} | Body: {row['Body %']}% (Range: ₹{row['Range (₹)']})\n"
                msg += f"  RSI: {row['RSI (14)']} | Vol: {row['Vol (x)']}x\n"
            if send_telegram_alert(msg):
                st.success("📲 Telegram પર મેસેજ મોકલી દેવાયો છે!")
            else:
                st.warning("Telegram મેસેજ ન ગયો — Secrets માં Token/Chat ID ચેક કરો.")

        # Gemini AI એનાલિસિસ
        st.subheader("🤖 Gemini AI નું ટૂંકું તારણ")
        with st.spinner("AI એનાલિસિસ કરી રહ્યું છે..."):
            try:
                client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
                prompt = (
                    "નીચેના ભારતીય શેરબજાર (NSE) ના શેરોમાં 1-Hour કેન્ડલ પર 🟢 Bullish Bollinger Band Blast "
                    "સાથે 70%+ Powerful Green Body, Market Cap, Volume અને RSI(14) ના આંકડા આપેલા છે. "
                    "દરેક શેર માટે ટૂંકમાં અને સરળ ગુજરાતીમાં જણાવો કે કયા શેરમાં સૌથી મજબૂત મોમેન્ટમ છે અને ટ્રેડિંગમાં શું ધ્યાન રાખવું:\n"
                    + result_df.to_string(index=False)
                )
                try:
                    response = client.models.generate_content(
                        model="gemini-3.5-flash",
                        contents=prompt,
                    )
                except Exception:
                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt,
                    )
                st.write(response.text)
            except Exception:
                st.warning("⚠️ અત્યારે Google AI સર્વર પર વધારે ટ્રાફિક છે (503). ઉપરનું શેરોનું ટેબલ બિલકુલ સાચું છે.")
    else:
        st.info("આ કડક ફિલ્ટર (70%+ Body + Bullish) મુજબ અત્યારે કોઈ શેર મળ્યો નથી. 'ઓછામાં ઓછી બોડી (%)' થોડી ઓછી કરીને (જેમ કે 60%) અથવા 'છેલ્લા 2 દિવસ' સિલેક્ટ કરીને ફરી ચેક કરો.")
