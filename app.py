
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

# ==================================
# DERIV LIVE MARKET DATA
# TRADINGVIEW LIGHTWEIGHT CHARTS
# ==================================

import json
import websocket
import pandas as pd
import streamlit.components.v1 as components

DERIV_WS = "wss://api.derivws.com/trading/v1/options/ws/public"


# 1. GET DERIV MARKETS
@st.cache_data(ttl=300)
def get_deriv_symbols():

    ws = websocket.create_connection(
        DERIV_WS,
        timeout=15
    )

    try:
        ws.send(json.dumps({
            "active_symbols": "brief"
        }))

        response = json.loads(ws.recv())

        if "error" in response:
            raise ValueError(response["error"])

        symbols = response.get("active_symbols", [])
        result = {}

        for item in symbols:
            symbol = (
                item.get("underlying_symbol")
                or item.get("symbol")
            )

            name = (
                item.get("underlying_symbol_name")
                or item.get("display_name")
                or symbol
            )

            if symbol and any(
                word in str(name).lower()
                for word in ["volatility", "boom", "crash"]
            ):
                result[str(name)] = symbol

        return result

    finally:
        ws.close()


# 2. GET HISTORICAL CANDLES
def get_deriv_candles(symbol, granularity):

    ws = websocket.create_connection(
        DERIV_WS,
        timeout=15
    )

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
            raise ValueError(
                response["error"].get("message", "API error")
            )

        candles = response.get("candles", [])

        return pd.DataFrame([
            {
                "Time": pd.to_datetime(
                    c["epoch"], unit="s"
                ),
                "Open": float(c["open"]),
                "High": float(c["high"]),
                "Low": float(c["low"]),
                "Close": float(c["close"])
            }
            for c in candles
        ])

    finally:
        ws.close()


# 3. TRADINGVIEW LIVE CHART
def show_live_chart(symbol, market_name, granularity):

    history = get_deriv_candles(
        symbol,
        granularity
    )

    if history.empty:
        st.warning("No historical candles received.")
        return

    initial_data = []

    for _, row in history.iterrows():
        initial_data.append({
            "time": int(
                pd.Timestamp(row["Time"]).timestamp()
            ),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"])
        })

    initial_json = json.dumps(initial_data)
    symbol_json = json.dumps(str(symbol))
    name_json = json.dumps(str(market_name))

    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <script src="https://unpkg.com/lightweight-charts@4.2.2/dist/lightweight-charts.standalone.production.js"></script>

        <style>
            body {
                margin: 0;
                padding: 0;
                background: #101820;
                font-family: Arial, sans-serif;
                color: white;
            }

            #status {
                padding: 10px;
                font-size: 13px;
            }

            #price {
                padding: 5px 10px;
                font-size: 20px;
                font-weight: bold;
            }

            #chart {
                width: 100%;
                height: 510px;
            }
        </style>
    </head>

    <body>

        <div id="status">Connecting to Deriv...</div>
        <div id="price">Waiting for live price...</div>
        <div id="chart"></div>

        <script>

            const symbol = __SYMBOL__;
            const marketName = __NAME__;
            const granularity = __GRANULARITY__;
            const initialData = __INITIAL_DATA__;

            const chartElement =
                document.getElementById("chart");

            const chart = LightweightCharts.createChart(
                chartElement,
                {
                    width: chartElement.clientWidth,
                    height: 510,

                    layout: {
                        background: {
                            color: "#101820"
                        },
                        textColor: "#d1d4dc"
                    },

                    grid: {
                        vertLines: {
                            color: "#263238"
                        },
                        horzLines: {
                            color: "#263238"
                        }
                    },

                    timeScale: {
                        timeVisible: true,
                        secondsVisible: granularity === 60,
                        rightOffset: 5
                    },

                    crosshair: {
                        mode: 1
                    }
                }
            );

            const candleSeries =
                chart.addCandlestickSeries({
                    upColor: "#26a69a",
                    downColor: "#ef5350",
                    borderUpColor: "#26a69a",
                    borderDownColor: "#ef5350",
                    wickUpColor: "#26a69a",
                    wickDownColor: "#ef5350"
                });

            candleSeries.setData(initialData);

            chart.timeScale().fitContent();

            const statusElement =
                document.getElementById("status");

            const priceElement =
                document.getElementById("price");

            let lastCandle =
                initialData[initialData.length - 1];

            // DIRECT DERIV WEBSOCKET
            const ws = new WebSocket(
                "wss://api.derivws.com/trading/v1/options/ws/public"
            );

            ws.onopen = function() {

                statusElement.innerText =
                    "Connected - Waiting for live ticks";

                ws.send(JSON.stringify({
                    ticks: symbol,
                    subscribe: 1
                }));
            };

            ws.onmessage = function(event) {

                const response = JSON.parse(event.data);

                if (response.error) {
                    statusElement.innerText =
                        "API Error: " +
                        response.error.message;
                    return;
                }

                const tick = response.tick;

                if (!tick) return;

                const epoch = Number(tick.epoch);
                const price = Number(tick.quote);

                const bucket =
                    epoch - (epoch % granularity);

                priceElement.innerText =
                    "Live Price: " + price.toFixed(5);

                let updatedCandle;

                if (bucket > lastCandle.time) {

                    updatedCandle = {
                        time: bucket,
                        open: price,
                        high: price,
                        low: price,
                        close: price
                    };

                } else if (bucket === lastCandle.time) {

                    updatedCandle = {
                        time: lastCandle.time,
                        open: lastCandle.open,
                        high: Math.max(
                            lastCandle.high,
                            price
                        ),
                        low: Math.min(
                            lastCandle.low,
                            price
                        ),
                        close: price
                    };

                } else {
                    return;
                }

                candleSeries.update(updatedCandle);

                lastCandle = updatedCandle;

                statusElement.innerText =
                    marketName + " - LIVE STREAMING";
            };

            ws.onerror = function() {
                statusElement.innerText =
                    "WebSocket connection error";
            };

            ws.onclose = function() {
                statusElement.innerText =
                    "Live connection closed";
            };

            // RESPONSIVE CHART
            const resizeObserver =
                new ResizeObserver(entries => {

                    if (!entries.length) return;

                    const rect =
                        entries[0].contentRect;

                    chart.applyOptions({
                        width: rect.width
                    });
                });

            resizeObserver.observe(chartElement);

            // CLEANUP
            window.addEventListener("pagehide", function() {
                ws.close();
            });

        </script>

    </body>
    </html>
    """

    html = html.replace("__SYMBOL__", symbol_json)
    html = html.replace("__NAME__", name_json)
    html = html.replace(
        "__GRANULARITY__",
        str(int(granularity))
    )
    html = html.replace("__INITIAL_DATA__", initial_json)

    components.html(
        html,
        height=570,
        scrolling=False
    )


# ==================================
# DERIV DASHBOARD
# ==================================

st.divider()
st.header("📡 DERIV LIVE MARKET DATA")

if st.button("Connect to Deriv"):

    try:
        available = get_deriv_symbols()

        if not available:
            st.warning(
                "No matching synthetic markets found."
            )

        else:
            st.session_state["deriv_symbols"] = available

            st.success(
                f"Found {len(available)} markets."
            )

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
        [
            "1 minute",
            "5 minutes",
            "15 minutes",
            "1 hour"
        ]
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
        if st.button(
            "▶ Start Live",
            use_container_width=True
        ):
            st.session_state.live_running = True

    with col2:
        if st.button(
            "⏹ Stop Live",
            use_container_width=True
        ):
            st.session_state.live_running = False

    if st.session_state.live_running:

        show_live_chart(
            markets[selected],
            selected,
            periods[timeframe]
        )

    else:
        st.info(
            "Press Start Live to begin direct market streaming."
        )
