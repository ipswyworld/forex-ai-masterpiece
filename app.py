import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from strategies import StrategyFactory
from datetime import datetime, timedelta

# Page Config
st.set_page_config(page_title="Forex AI Sentinel", page_icon="🏦", layout="wide")

st.title("🏦 Forex AI Sentinel: Institutional Trading Dashboard")
st.markdown("Multi-Strategy Algorithmic Analysis System")

# Sidebar
st.sidebar.header("Market Configuration")
ticker = st.sidebar.selectbox("Currency Pair", ["EURUSD=X", "GBPUSD=X", "JPY=X", "BTC-USD", "ETH-USD"])
interval = st.sidebar.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "1d"])
period = "1d" if interval in ["1m", "5m"] else "1y"

def generate_mock_data(symbol):
    """Generates realistic Forex candles when API fails."""
    dates = pd.date_range(end=datetime.now(), periods=200, freq="H")
    base_price = 1.1000 if "EUR" in symbol else 30000
    
    # Random Walk
    returns = np.random.normal(0, 0.001, 200)
    price_curve = base_price * (1 + returns).cumprod()
    
    df = pd.DataFrame(index=dates)
    df['Close'] = price_curve
    df['Open'] = df['Close'].shift(1).fillna(base_price)
    df['High'] = df[['Open', 'Close']].max(axis=1) * (1 + np.random.uniform(0, 0.0005, 200))
    df['Low'] = df[['Open', 'Close']].min(axis=1) * (1 - np.random.uniform(0, 0.0005, 200))
    df['Volume'] = np.random.randint(1000, 50000, 200)
    
    return df

# Load Data
@st.cache_data(ttl=60)
def load_data(symbol, interval, period):
    try:
        data = yf.download(symbol, period=period, interval=interval, progress=False)
        if data.empty:
            raise ValueError("Empty Data")
        return data, False # False means NOT mock data
    except Exception as e:
        return generate_mock_data(symbol), True # True means IS mock data

try:
    with st.spinner(f"Connecting to Exchange for {ticker}..."):
        df, is_mock = load_data(ticker, interval, period)
        
    if is_mock:
        st.warning(f"⚠️ Yahoo Finance API is blocking requests. Switched to **Demo Mode** with simulated data for {ticker}.")
    else:
        st.success("🟢 Connected to Live Data Feed")
            
    # Run Analysis
    engine = StrategyFactory(df)
    verdict, details = engine.get_best_option()
    
    # --- UI Layout ---
    
    # 1. Top Metrics
    last_price = df['Close'].iloc[-1]
    prev_price = df['Close'].iloc[-2]
    change = last_price - prev_price
    pct_change = (change / prev_price) * 100
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Live Price", f"{last_price:.4f}", f"{pct_change:.2f}%")
    col2.metric("AI Verdict", verdict, delta_color="normal")
    col3.metric("Strategies Active", len(details))
    col4.metric("Market Volatility", f"{df['Close'].std():.4f}")
    
    # 2. Main Chart
    st.subheader(f"Technical Analysis: {ticker}")
    fig = go.Figure(data=[go.Candlestick(x=df.index,
                open=df['Open'], high=df['High'],
                low=df['Low'], close=df['Close'], name='Price')])
    
    # Overlay SMA
    if 'SMA_20' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_20'], line=dict(color='orange', width=1), name='SMA 20'))
    if 'SMA_50' in df.columns:
        fig.add_trace(go.Scatter(x=df.index, y=df['SMA_50'], line=dict(color='blue', width=1), name='SMA 50'))
    
    fig.update_layout(height=500, xaxis_rangeslider_visible=False, template="plotly_dark")
    st.plotly_chart(fig, use_container_width=True)
    
    # 3. Strategy Leaderboard
    st.subheader("🤖 Strategy Breakdown")
    
    # Convert strategy results to DataFrame for nice display
    strat_df = pd.DataFrame(details)
    strat_df.columns = ["Signal", "Confidence", "Strategy"]
    
    # Add icons
    def get_icon(signal):
        if signal == "BUY": return "🟢"
        if signal == "SELL": return "🔴"
        return "⚪"
    
    strat_df['Icon'] = strat_df['Signal'].apply(get_icon)
    
    # Reorder columns
    strat_df = strat_df[['Icon', 'Strategy', 'Signal', 'Confidence']]
    
    # Display as nice cards
    c1, c2 = st.columns(2)
    with c1:
        st.dataframe(strat_df, use_container_width=True, hide_index=True)
    with c2:
        # Pie chart of sentiment
        counts = strat_df['Signal'].value_counts()
        fig_pie = go.Figure(data=[go.Pie(labels=counts.index, values=counts.values, hole=.3)])
        fig_pie.update_layout(height=300, margin=dict(t=0, b=0, l=0, r=0))
        st.plotly_chart(fig_pie, use_container_width=True)

except Exception as e:
    st.error(f"Analysis Error: {e}")
    st.exception(e)

# Disclaimer
st.markdown("---")
st.caption("⚠️ **Disclaimer:** This is an algorithmic analysis tool for educational purposes. It does not constitute financial advice. Past performance is not indicative of future results.")