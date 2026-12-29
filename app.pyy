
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
