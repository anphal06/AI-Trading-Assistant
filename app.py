
import streamlit as st
from datetime import datetime
import pandas as pd

from analysis.market_structure import (
    analyze_multiple_timeframes,
    analyze_market_structure as analyze_advanced_market_structure
)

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



# ==============================================
# ADVANCED DERIV MARKET DATA ENGINE V2
# HISTORICAL DATA + MULTI TIMEFRAME + LIVE CHART
# ==============================================

import json
import websocket
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


DERIV_WS = "wss://api.derivws.com/trading/v1/options/ws/public"

HISTORY_COUNT = 2000

TIMEFRAMES = {
    "M1": 60,
    "M5": 300,
    "M15": 900,
    "H1": 3600,
    "H4": 14400
}


# ==============================================
# 1. GET DERIV MARKETS
# ==============================================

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
                for word in [
                    "volatility",
                    "boom",
                    "crash"
                ]
            ):
                result[str(name)] = symbol

        return result

    finally:
        ws.close()


# ==============================================
# 2. HISTORICAL CANDLE ENGINE
# 2000 CANDLES PER TIMEFRAME
# ==============================================

def get_deriv_candles(
    symbol,
    granularity,
    count=HISTORY_COUNT
):

    ws = websocket.create_connection(
        DERIV_WS,
        timeout=30
    )

    try:

        ws.send(json.dumps({
            "ticks_history": symbol,
            "count": count,
            "end": "latest",
            "style": "candles",
            "granularity": granularity
        }))

        response = json.loads(ws.recv())

        if "error" in response:

            raise ValueError(
                response["error"].get(
                    "message",
                    "Deriv API error"
                )
            )

        candles = response.get("candles", [])

        if not candles:

            return pd.DataFrame(
                columns=[
                    "Time",
                    "Open",
                    "High",
                    "Low",
                    "Close"
                ]
            )

        df = pd.DataFrame([

            {
                "Time": pd.to_datetime(
                    candle["epoch"],
                    unit="s",
                    utc=True
                ),

                "Open": float(candle["open"]),
                "High": float(candle["high"]),
                "Low": float(candle["low"]),
                "Close": float(candle["close"])

            }

            for candle in candles

        ])

        df = (
            df.drop_duplicates(subset=["Time"])
              .sort_values("Time")
              .reset_index(drop=True)
        )

        return df

    finally:
        ws.close()


# ==============================================
# 3. ADVANCED MULTI TIMEFRAME ENGINE
# ==============================================

def get_multi_timeframe_data(symbol):

    market_data = {}

    for timeframe, granularity in TIMEFRAMES.items():

        try:

            df = get_deriv_candles(
                symbol,
                granularity,
                count=2000
            )

            market_data[timeframe] = df

        except Exception as error:

            market_data[timeframe] = pd.DataFrame()

            st.warning(
                f"{timeframe} data error: {error}"
            )

    return market_data


# ==============================================
# 4. MARKET STRUCTURE + LIQUIDITY SCANNER
# ==============================================

def analyze_market_structure(df):

    if df.empty or len(df) < 25:

        return {
            "trend": "INSUFFICIENT DATA",
            "structure": "N/A",
            "liquidity": "N/A",
            "bsl": None,
            "ssl": None
        }

    data = df.copy()

    previous = data.iloc[:-1]
    latest = data.iloc[-1]

    # Previous 20-candle liquidity levels
    recent = previous.tail(20)

    bsl = float(recent["High"].max())
    ssl = float(recent["Low"].min())

    # Previous market direction
    old_close = float(previous.iloc[-1]["Close"])

    # Breakout detection
    if latest["Close"] > bsl:

        structure = "BULLISH BOS"
        trend = "BULLISH"

    elif latest["Close"] < ssl:

        structure = "BEARISH BOS"
        trend = "BEARISH"

    else:

        structure = "NO CONFIRMED BOS"

        trend = (
            "BULLISH"
            if old_close > float(
                previous.tail(10)["Close"].mean()
            )
            else "BEARISH"
        )

    # Liquidity sweep detection
    if (
        latest["High"] > bsl
        and latest["Close"] < bsl
    ):

        liquidity = "BSL SWEEP"

    elif (
        latest["Low"] < ssl
        and latest["Close"] > ssl
    ):

        liquidity = "SSL SWEEP"

    else:

        liquidity = "NO CONFIRMED SWEEP"

    return {

        "trend": trend,

        "structure": structure,

        "liquidity": liquidity,

        "bsl": round(bsl, 5),

        "ssl": round(ssl, 5)

    }


# ==============================================
# 5. TRADINGVIEW LIVE CHART
# ==============================================

def show_live_chart(
    symbol,
    market_name,
    granularity
):

    history = get_deriv_candles(
        symbol,
        granularity,
        count=2000
    )

    if history.empty:

        st.warning(
            "No historical candles received."
        )

        return

    initial_data = []

    for _, row in history.iterrows():

        initial_data.append({

            "time": int(
                row["Time"].timestamp()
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

        <div id="status">
            Connecting to Deriv...
        </div>

        <div id="price">
            Waiting for live price...
        </div>

        <div id="chart"></div>

        <script>

            const symbol = __SYMBOL__;

            const marketName = __NAME__;

            const granularity = __GRANULARITY__;

            const initialData = __INITIAL_DATA__;

            const chartElement =
                document.getElementById("chart");

            const chart =
                LightweightCharts.createChart(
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

                            secondsVisible:
                                granularity === 60,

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

            // DERIV LIVE WEBSOCKET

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

                const response =
                    JSON.parse(event.data);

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

                } else if (
                    bucket === lastCandle.time
                ) {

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

            window.addEventListener(
                "pagehide",
                function() {
                    ws.close();
                }
            );

        </script>

    </body>

    </html>
    """

    html = html.replace(
        "__SYMBOL__",
        symbol_json
    )

    html = html.replace(
        "__NAME__",
        name_json
    )

    html = html.replace(
        "__GRANULARITY__",
        str(int(granularity))
    )

    html = html.replace(
        "__INITIAL_DATA__",
        initial_json
    )

    components.html(
        html,
        height=570,
        scrolling=False
    )


# ==============================================
# 6. ADVANCED DERIV DASHBOARD
# ==============================================

st.divider()

st.header(
    "📡 ADVANCED DERIV MARKET DATA"
)

st.caption(
    "Historical Data | Multi-Timeframe | Live TradingView"
)


# CONNECT TO DERIV

if st.button(
    "Connect to Deriv",
    use_container_width=True
):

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

    except Exception as error:

        st.error(
            f"Connection failed: {error}"
        )


# MARKET SELECTION

if st.session_state.get("deriv_symbols"):

    markets = st.session_state["deriv_symbols"]

    selected = st.selectbox(
        "Select Synthetic Market",
        list(markets.keys())
    )

    # CHART TIMEFRAME

    timeframe = st.selectbox(
        "Select Chart Timeframe",
        list(TIMEFRAMES.keys()),
        index=1
    )

    periods = TIMEFRAMES

    st.caption(
        "Historical chart target: 2,000 candles"
    )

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

    # LIVE CHART

    if st.session_state.get(
        "live_running",
        False
    ):

        show_live_chart(
            markets[selected],
            selected,
            periods[timeframe]
        )

    else:

        st.info(
            "Press Start Live to begin streaming."
        )

    st.divider()

    # ==========================================
    # 7. MULTI-TIMEFRAME ANALYSIS DASHBOARD
    # ==========================================

    st.subheader(
        "🧠 Advanced Multi-Timeframe Analysis"
    )

    st.write(
        "Analyze five timeframes using historical market data."
    )

    if st.button(
        "🔍 Run Multi-Timeframe Analysis",
        use_container_width=True
    ):

        with st.spinner(
            "Downloading historical market data..."
        ):

            try:

                multi_data = get_multi_timeframe_data(
                    markets[selected]
                )

                st.session_state["multi_data"] = multi_data

                st.session_state["analysis_symbol"] = selected

                st.success(
                    "Historical data analysis completed."
                )

            except Exception as error:

                st.error(
                    f"Analysis failed: {error}"
                )


    # DISPLAY ANALYSIS

    if (
        st.session_state.get("multi_data")
        and st.session_state.get("analysis_symbol") == selected
    ):

        multi_data = st.session_state["multi_data"]

        st.markdown(
            "### Historical Data Overview"
        )

        for tf, df in multi_data.items():

            if df.empty:

                st.warning(
                    f"{tf}: No data available"
                )

            else:

                st.write(
                    f"**{tf}:** {len(df)} candles received"
                )

        st.divider()

        st.markdown(
            "### Market Structure & Liquidity"
        )

        for tf, df in multi_data.items():

            result = analyze_market_structure(df)

            with st.expander(
                f"{tf} Market Analysis",
                expanded=True
            ):

                st.write(
                    f"**Trend:** {result['trend']}"
                )

                st.write(
                    f"**Structure:** {result['structure']}"
                )

                st.write(
                    f"**Liquidity:** {result['liquidity']}"
                )

                st.write(
                    f"**BSL:** {result['bsl']}"
                )

                st.write(
                    f"**SSL:** {result['ssl']}"
                )

        st.info(
            "This is preliminary rule-based analysis. "
            "AI confirmation, OB, FVG, IMB and trade signals "
            "will be integrated in the next development stage."
        )

else:

    st.info(
        "Connect to Deriv to access Synthetic Markets."
    )

