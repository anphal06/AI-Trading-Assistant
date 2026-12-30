
import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="AI Trading Assistant",
    page_icon="📈",
    layout="wide"
)

st.title("📈 AI TRADING ASSISTANT")
st.caption("HFM • DERIV • Smart Market Analysis")

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose section",
    ["Dashboard", "Chart Analysis", "Risk Management", "Trading Journal"]
)

if page == "Dashboard":
    st.header("Trading Dashboard")
    st.success("Your trading workspace is ready.")

    col1, col2 = st.columns(2)
    col1.metric("Broker 1", "HFM")
    col2.metric("Broker 2", "DERIV")

    st.subheader("Markets")
    st.write("- XAUUSD (Gold)")
    st.write("- Volatility Indices")
    st.write("- Boom & Crash")

    st.info("AI analysis will be added in the next development steps.")

elif page == "Chart Analysis":
    st.header("Chart Analysis")

    market = st.selectbox(
        "Select market",
        ["XAUUSD", "Volatility 75", "Boom 1000", "Crash 1000"]
    )

    timeframe = st.selectbox(
        "Timeframe",
        ["M5", "M15", "M30", "H1", "H4", "D1"]
    )

    uploaded = st.file_uploader(
        "Upload your trading chart screenshot",
        type=["png", "jpg", "jpeg"]
    )

    if uploaded:
        st.image(uploaded, caption=f"{market} • {timeframe}",
                 use_container_width=True)
        st.warning("Chart uploaded. Automated chart analysis is not active yet.")

elif page == "Risk Management":
    st.header("Risk Management Calculator")

    balance = st.number_input(
        "Account balance ($)", min_value=1.0, value=50.0
    )

    risk_percent = st.select_slider(
        "Risk per trade (%)",
        options=[0.25, 0.5, 0.75, 1.0, 1.5, 2.0],
        value=0.5
    )

    risk_amount = balance * risk_percent / 100

    st.metric("Maximum risk per trade", f"${risk_amount:.2f}")
    st.caption("Position sizing requires the instrument's contract specifications.")

elif page == "Trading Journal":
    st.header("Trading Journal")

    with st.form("journal"):
        market = st.text_input("Market", "XAUUSD")
        direction = st.selectbox("Direction", ["BUY", "SELL"])
        entry = st.number_input("Entry price", min_value=0.0)
        result = st.selectbox("Trade result", ["Win", "Loss", "Break-even"])
        notes = st.text_area("Notes")
        submitted = st.form_submit_button("Save trade")

        if submitted:
            st.success("Trade details recorded for this session.")
            st.write({
                "Market": market,
                "Direction": direction,
                "Entry": entry,
                "Result": result,
                "Notes": notes,
                "Date": datetime.now().strftime("%Y-%m-%d %H:%M")
            })

st.divider()
st.caption("AI Trading Assistant V1 • Manual trade confirmation only")

# ==================================
# DERIV LIVE MARKET DATA
# ==================================

import json
import websocket
import pandas as pd

DERIV_WS = "wss://api.derivws.com/trading/v1/options/ws/public"

@st.cache_data(ttl=300)

@st.cache_data(ttl=300)
def get_deriv_symbols():
    ws = websocket.create_connection(DERIV_WS, timeout=15)
    try:
        ws.send(json.dumps({"active_symbols": "brief"}))
        response = json.loads(ws.recv())

        if "error" in response:
            raise ValueError(response["error"])

        symbols = response.get("active_symbols", [])

        result = {}
        for item in symbols:
            symbol = item.get("underlying_symbol") or item.get("symbol")
            name = (
                item.get("underlying_symbol_name")
                or item.get("display_name")
                or symbol
            )

            if symbol and any(word in str(name).lower()
                for word in ["volatility", "boom", "crash"]):
                result[str(name)] = symbol

        return result
    finally:
        ws.close()


def get_deriv_candles(symbol, granularity):
    ws = websocket.create_connection(DERIV_WS, timeout=15)
    try:
        ws.send(json.dumps({
            "ticks_history": symbol,
            "count": 100,
            "end": "latest",
            "style": "candles",
            "granularity": granularity
        }))
        response = json.loads(ws.recv())

        if "error" in response:
            raise ValueError(response["error"].get("message", "API error"))

        candles = response.get("candles", [])
        return pd.DataFrame([
            {
                "Time": pd.to_datetime(c["epoch"], unit="s"),
                "Open": float(c["open"]),
                "High": float(c["high"]),
                "Low": float(c["low"]),
                "Close": float(c["close"])
            }
            for c in candles
        ])
    finally:
        ws.close()

def get_live_candles(symbol, granularity):
    key = f"live_{symbol}_{granularity}"

    if key not in st.session_state:
        history = get_deriv_candles(symbol, granularity)

        candles = []
        for _, row in history.iterrows():
            epoch = int(pd.Timestamp(row["Time"]).timestamp())
            epoch = epoch - (epoch % granularity)

            candles.append({
                "epoch": epoch,
                "Open": row["Open"],
                "High": row["High"],
                "Low": row["Low"],
                "Close": row["Close"]
            })

        ws = websocket.create_connection(
            DERIV_WS,
            timeout=10
        )
        ws.settimeout(0.1)

        ws.send(json.dumps({
            "ticks": symbol,
            "subscribe": 1
        }))

        st.session_state[key] = {
            "ws": ws,
            "candles": candles
        }

    state = st.session_state[key]
    ws = state["ws"]
    candles = state["candles"]

    while True:
        try:
            response = json.loads(ws.recv())

            if "error" in response:
                raise ValueError(
                    response["error"].get("message", "API error")
                )

            tick = response.get("tick")

            if tick:
                epoch = int(tick["epoch"])
                price = float(tick["quote"])
                bucket = epoch - (epoch % granularity)

                if not candles or bucket > candles[-1]["epoch"]:
                    candles.append({
                        "epoch": bucket,
                        "Open": price,
                        "High": price,
                        "Low": price,
                        "Close": price
                    })

                elif bucket == candles[-1]["epoch"]:
                    candle = candles[-1]
                    candle["High"] = max(candle["High"], price)
                    candle["Low"] = min(candle["Low"], price)
                    candle["Close"] = price

                if len(candles) > 100:
                    candles.pop(0)

        except websocket.WebSocketTimeoutException:
            break

    state["candles"] = candles

    return pd.DataFrame([
        {
            "Time": pd.to_datetime(c["epoch"], unit="s"),
            "Open": c["Open"],
            "High": c["High"],
            "Low": c["Low"],
            "Close": c["Close"]
        }
        for c in candles
    ])

st.divider()
st.header("📡 DERIV LIVE MARKET DATA")

if st.button("Connect to Deriv"):
    try:
        available = get_deriv_symbols()

        if not available:
            st.warning("No matching synthetic markets found.")
        else:
            st.session_state["deriv_symbols"] = available
            st.success(f"Found {len(available)} markets.")

    except Exception as e:
        st.error(f"Connection failed: {e}")


if st.session_state.get("deriv_symbols"):
    markets = st.session_state["deriv_symbols"]

    selected = st.selectbox(
        "Select Synthetic Market",
        list(markets.keys())
    )

    timeframe = st.selectbox(
        "Select timeframe",
        ["1 minute", "5 minutes", "15 minutes", "1 hour"]
    )

    periods = {
        "1 minute": 60,
        "5 minutes": 300,
        "15 minutes": 900,
        "1 hour": 3600
    }

    if "live_running" not in st.session_state:
        st.session_state.live_running = False

    col1, col2 = st.columns(2)

    with col1:
        if st.button("▶ Start Live", use_container_width=True):
            st.session_state.live_running = True

    with col2:
        if st.button("⏹ Stop Live", use_container_width=True):
            st.session_state.live_running = False

    @st.fragment(
        run_every="1s" if st.session_state.live_running else None
    )
    def live_market_chart():
        try:
            df = get_deriv_candles(
                markets[selected],
                periods[timeframe]
            )

            if not df.empty:
                st.metric(
                    "Latest Price",
                    f"{df['Close'].iloc[-1]:.5f}"
                )

                import plotly.graph_objects as go

                fig = go.Figure(data=[go.Candlestick(
                    x=df["Time"],
                    open=df["Open"],
                    high=df["High"],
                    low=df["Low"],
                    close=df["Close"],
                    name="Price"
                )])

                fig.update_layout(
                    title=f"{selected} - LIVE CHART",
                    xaxis_title="Time",
                    yaxis_title="Price",
                    xaxis_rangeslider_visible=False,
                    height=550
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )
            else:
                st.warning("No candle data received.")

        except Exception as e:
            st.error(f"Live market error: {e}")

    if st.session_state.live_running:
        live_market_chart()
    else:
        st.info("Press Start Live to begin market monitoring.")
