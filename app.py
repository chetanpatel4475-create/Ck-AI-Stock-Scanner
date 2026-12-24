import streamlit as st
import yfinance as yf
from google import genai

st.set_page_config(page_title="AI Stock Scanner", page_icon="📈")
st.title("📈 મારું AI Stock Scanner (NSE)")

# Sidebar માં શેરનું લિસ્ટ
symbols_input = st.text_area(
    "NSE શેરના સિમ્બોલ લખો (અલ્પવિરામથી અલગ પાડો):",
    "RELIANCE.NS, TCS.NS, HDFCBANK.NS, INFY.NS, TATAMOTORS.NS"
)

if st.button("🔍 સ્કેન અને AI એનાલિસિસ કરો"):
    symbols = [s.strip().upper() for s in symbols_input.split(",") if s.strip()]
    
    # Streamlit Secrets માંથી API Key લેવી
    if "GEMINI_API_KEY" not in st.secrets:
        st.error("કૃપા કરીને Streamlit Secrets માં GEMINI_API_KEY ઉમેરો.")
        st.stop()
        
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    
    stock_summary = []
    with st.spinner("શેરબજારનો ડેટા આવી રહ્યો છે..."):
        for sym in symbols:
            try:
                ticker = yf.Ticker(sym)
                hist = ticker.history(period="3mo")
                if not hist.empty:
                    current_price = round(hist["Close"].iloc[-1], 2)
                    ma20 = round(hist["Close"].rolling(20).mean().iloc[-1], 2)
                    high_3m = round(hist["High"].max(), 2)
                    trend = "20 DMA થી ઉપર (Bullish)" if current_price > ma20 else "20 DMA થી નીચે (Bearish)"
                    
                    st.write(f"**{sym}** | ભાવ: ₹{current_price} | 20 DMA: ₹{ma20} | સ્થિતિ: {trend}")
                    stock_summary.append(f"{sym}: Price ₹{current_price}, 20-DMA ₹{ma20}, 3M High ₹{high_3m}, Trend: {trend}")
            except Exception as e:
                st.warning(f"{sym} નો ડેટા મળ્યો નહીં.")

    if stock_summary:
        st.subheader("🤖 Gemini AI નું તારણ")
        with st.spinner("AI એનાલિસિસ કરી રહ્યું છે..."):
            prompt = (
                "નીચે ભારતીય શેરબજાર (NSE) ના કેટલાક શેરનો ડેટા છે. "
                "તેનું ટૂંકમાં અને સરળ ગુજરાતીમાં ટેકનિકલ એનાલિસિસ આપો અને કયા શેર મજબૂત લાગે છે તે જણાવો:\n\n"
                + "\n".join(stock_summary)
            )
            response = client.models.generate_content(
                model="gemini-3.5-flash",
                contents=prompt,
            )
            st.write(response.text)
