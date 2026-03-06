import streamlit as st
import yfinance as yf
import pandas as pd
import pandas_ta as ta

# --- PRO CONFIGURATION: MARKET UNIVERSES ---
# Categorized lists to prevent API timeouts
MARKET_UNIVERSES = {
    "Major Indices": ["^NSEI", "^NSEBANK", "^CNXIT", "^CNXAUTO", "^CNXFMCG"],
    "Nifty 50 (Top Liquid)": ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS"],
    "Top F&O Stocks": ["TATAMOTORS.NS", "HAL.NS", "ZOMATO.NS", "BHEL.NS", "VEDL.NS", "SAIL.NS", "TATASTEEL.NS", "PFC.NS", "RECLTD.NS"]
}

def get_pro_signals(df):
    """Advanced Technical Suite with Candlestick Patterns"""
    # 1. Trend & Volatility
    macd = ta.macd(df['Close'])
    df = pd.concat([df, macd], axis=1)
    df['ATR'] = ta.atr(df['High'], df['Low'], df['Close'], length=14)
    
    # 2. Bollinger Bands & Momentum
    bbands = ta.bbands(df['Close'], length=20, std=2)
    df = pd.concat([df, bbands], axis=1)
    df['RSI'] = ta.rsi(df['Close'], length=14)
    
    # 3. Candlestick Patterns (Engulfing, Hammer, Doji)
    patterns = df.ta.cdl_pattern(name=["engulfing", "hammer", "doji"])
    df = pd.concat([df, patterns], axis=1)
    
    return df

def analyze_ticker(ticker, risk_multiplier):
    try:
        data = yf.download(ticker, period="1y", interval="1d", progress=False)
        if len(data) < 50: return None
        
        df = get_pro_signals(data)
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        
        # --- POWER LOGIC ---
        bullish_cross = (prev['MACD_12_26_9'] < prev['MACDs_12_26_9']) and \
                        (curr['MACD_12_26_9'] > curr['MACDs_12_26_9'])
        uptrend = curr['Close'] > curr['BBM_20_2.0'] 
        
        if bullish_cross and uptrend and curr['RSI'] < 65:
            signal = "STRONG BUY"
            sl = curr['Close'] - (risk_multiplier * curr['ATR'])
            tp = curr['Close'] + ((risk_multiplier * 2) * curr['ATR'])
        elif curr['RSI'] > 75 or curr['Close'] > curr['BBU_20_2.0']:
            signal = "TAKE PROFIT / SELL"
            sl, tp = "N/A", "N/A"
        else:
            signal = "NEUTRAL"
            sl, tp = "N/A", "N/A"
            
        # --- PATTERN RECOGNITION EXTRACTOR ---
        detected_pattern = "None"
        if 'CDL_ENGULFING' in curr:
            if curr['CDL_ENGULFING'] == 100: detected_pattern = "Bullish Engulfing 🟢"
            elif curr['CDL_ENGULFING'] == -100: detected_pattern = "Bearish Engulfing 🔴"
        if 'CDL_HAMMER' in curr and curr['CDL_HAMMER'] != 0: 
            detected_pattern = "Hammer 🔨"
        if 'CDL_DOJI_10_0.1' in curr and curr['CDL_DOJI_10_0.1'] != 0: 
            detected_pattern = "Doji ⏸"

        return {
            "Symbol": ticker.replace(".NS", ""),
            "Price": round(float(curr['Close']), 2),
            "Signal": signal,
            "Pattern": detected_pattern,
            "RSI": round(float(curr['RSI']), 2),
            "Stop Loss": round(float(sl), 2) if isinstance(sl, float) else "N/A",
            "Target": round(float(tp), 2) if isinstance(tp, float) else "N/A"
        }
    except Exception as e:
        return None

# --- STREAMLIT UI ---
st.set_page_config(page_title="Pro F&O Scanner", layout="wide")
st.title("⚡ NSE Multi-Universe Quantitative Scanner")

col1, col2 = st.columns([1, 3])

with col1:
    st.markdown("### 🛠 Scan Settings")
    selected_universe = st.selectbox("Select Market Universe", list(MARKET_UNIVERSES.keys()))
    risk_appetite = st.slider("Risk Multiplier (ATR)", 1.0, 3.0, 2.0, 0.5)
    st.info("Scanning for MACD crosses, RSI logic, and major candlestick patterns.")

with col2:
    if st.button(f"🔥 SCAN {selected_universe.upper()}"):
        tickers_to_scan = MARKET_UNIVERSES[selected_universe]
        
        with st.spinner(f"Scanning {len(tickers_to_scan)} assets in {selected_universe}..."):
            results = [analyze_ticker(t, risk_appetite) for t in tickers_to_scan]
            results = [r for r in results if r] 
            
            if results:
                df_final = pd.DataFrame(results)
                
                # Visual Styling
                def color_cells(val):
                    if val == 'STRONG BUY' or 'Bullish' in str(val) or 'Hammer' in str(val):
                        return 'color: #00FF00; font-weight: bold'
                    elif 'SELL' in str(val) or 'Bearish' in str(val):
                        return 'color: #FF0000; font-weight: bold'
                    return 'color: gray'

                st.dataframe(
                    df_final.style.map(color_cells, subset=['Signal', 'Pattern']), 
                    use_container_width=True
                )
            else:
                st.warning("No data retrieved. Check internet connection.")
