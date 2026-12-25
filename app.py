import streamlit as st
import yfinance as yf
import pandas as pd
import requests
import io
from google import genai

st.set_page_config(page_title="CK 3-in-1 AI Stock Scanners", layout="wide")
st.title("🔥 CK Pro AI Stock Scanners (3-in-1)")
st.write("Nifty 500, Top Midcap અને **All NSE Cash** શેરો માટે **Auto-Scanning + Telegram Alert + CSV Download**.")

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
