
import pandas as pd


# ==========================================
# ADVANCED MARKET STRUCTURE ENGINE V2
# ==========================================

DEFAULT_LEFT = 3
DEFAULT_RIGHT = 3


# ==========================================
# 1. VALIDATE MARKET DATA
# ==========================================

def validate_data(df):

    required = ["Open", "High", "Low", "Close"]

    if df is None or df.empty:
        raise ValueError("Market data is empty")

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    data = df.copy().reset_index(drop=True)

    for col in required:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data.dropna(subset=required).reset_index(drop=True)

    if data.empty:
        raise ValueError("No valid OHLC candles found")

    if (data["High"] < data["Low"]).any():
        raise ValueError("Invalid candle: High is below Low")

    return data


# ==========================================
# 2. DETECT CONFIRMED SWINGS
# ==========================================

def detect_swings(df, left=DEFAULT_LEFT, right=DEFAULT_RIGHT):

    if left < 1 or right < 1:
        raise ValueError("left and right must be at least 1")

    data = validate_data(df)

    data["Swing_High"] = False
    data["Swing_Low"] = False
    data["Swing_Type"] = None
    data["Swing_Confirmed_At"] = None

    for i in range(left, len(data) - right):

        high_range = data["High"].iloc[i-left:i+right+1]
        low_range = data["Low"].iloc[i-left:i+right+1]

        current_high = data["High"].iloc[i]
        current_low = data["Low"].iloc[i]

        # Unique extreme avoids ambiguous equal-price pivots
        if current_high == high_range.max() and (
            high_range == current_high
        ).sum() == 1:

            data.at[i, "Swing_High"] = True
            data.at[i, "Swing_Type"] = "High"
            data.at[i, "Swing_Confirmed_At"] = i + right

        if current_low == low_range.min() and (
            low_range == current_low
        ).sum() == 1:

            data.at[i, "Swing_Low"] = True
            data.at[i, "Swing_Type"] = "Low"
            data.at[i, "Swing_Confirmed_At"] = i + right

    return data


# ==========================================
# 3. CLASSIFY MARKET STRUCTURE
# HH / HL / LH / LL
# ==========================================

def classify_swings(data):

    data = data.copy()

    data["Structure_Label"] = None

    previous_high = None
    previous_low = None

    for i in range(len(data)):

        if data.at[i, "Swing_High"]:

            price = data.at[i, "High"]

            if previous_high is not None:
                label = "HH" if price > previous_high else "LH"
                data.at[i, "Structure_Label"] = label

            previous_high = price

        if data.at[i, "Swing_Low"]:

            price = data.at[i, "Low"]

            if previous_low is not None:
                label = "HL" if price > previous_low else "LL"
                data.at[i, "Structure_Label"] = label

            previous_low = price

    return data


# ==========================================
# 4. MARKET STRUCTURE ANALYSIS
# BOS / CHoCH / SWEEP
# ==========================================

def analyze_market_structure(
    df,
    left=DEFAULT_LEFT,
    right=DEFAULT_RIGHT,
    displacement_atr=1.0
):

    data = detect_swings(df, left, right)
    data = classify_swings(data)

    data["ATR"] = calculate_atr(data)

    events = []

    last_high = None
    last_low = None

    trend = "Unknown"

    for i in range(len(data)):

        # Only use swings after confirmation
        confirmed = i - right

        if confirmed >= 0:

            if data.at[confirmed, "Swing_High"]:
                last_high = {
                    "price": data.at[confirmed, "High"],
                    "index": confirmed
                }

            if data.at[confirmed, "Swing_Low"]:
                last_low = {
                    "price": data.at[confirmed, "Low"],
                    "index": confirmed
                }

        close = data.at[i, "Close"]
        high = data.at[i, "High"]
        low = data.at[i, "Low"]

        atr = data.at[i, "ATR"]

        if pd.isna(atr) or atr <= 0:
            continue

        bullish_break = (
            last_high is not None
            and close > last_high["price"]
            and i > last_high["index"] + right
        )

        bearish_break = (
            last_low is not None
            and close < last_low["price"]
            and i > last_low["index"] + right
        )

        # Bullish structure break
        if bullish_break:

            event_type = (
                "CHoCH Bullish"
                if trend == "Bearish"
                else "BOS Bullish"
            )

            displacement = (
                close - data.at[i, "Open"]
            ) / atr

            events.append({
                "Index": i,
                "Event": event_type,
                "Direction": "Bullish",
                "Price": close,
                "Broken_Level": last_high["price"],
                "Displacement_ATR": displacement,
                "MSS_Confirmed": displacement >= displacement_atr
            })

            trend = "Bullish"
            last_high = None

        # Bearish structure break
        elif bearish_break:

            event_type = (
                "CHoCH Bearish"
                if trend == "Bullish"
                else "BOS Bearish"
            )

            displacement = (
                data.at[i, "Open"] - close
            ) / atr

            events.append({
                "Index": i,
                "Event": event_type,
                "Direction": "Bearish",
                "Price": close,
                "Broken_Level": last_low["price"],
                "Displacement_ATR": displacement,
                "MSS_Confirmed": displacement >= displacement_atr
            })

            trend = "Bearish"
            last_low = None

        # Wick sweeps are not BOS
        if last_high is not None and (
            high > last_high["price"] and close <= last_high["price"]
        ):

            events.append({
                "Index": i,
                "Event": "Buy-Side Liquidity Sweep",
                "Direction": "Bearish",
                "Price": close,
                "Broken_Level": last_high["price"],
                "Displacement_ATR": 0,
                "MSS_Confirmed": False
            })

        if last_low is not None and (
            low < last_low["price"] and close >= last_low["price"]
        ):

            events.append({
                "Index": i,
                "Event": "Sell-Side Liquidity Sweep",
                "Direction": "Bullish",
                "Price": close,
                "Broken_Level": last_low["price"],
                "Displacement_ATR": 0,
                "MSS_Confirmed": False
            })

    event_df = pd.DataFrame(events)

    swings = data[
        data["Swing_High"] | data["Swing_Low"]
    ].copy()

    # Simple current structure state
    recent_labels = data["Structure_Label"].dropna().tail(6).tolist()

    if len(recent_labels) >= 2:
        if recent_labels[-2:] == ["HH", "HL"]:
            structure_state = "Bullish"
        elif recent_labels[-2:] == ["LH", "LL"]:
            structure_state = "Bearish"
        else:
            structure_state = "Mixed"
    else:
        structure_state = "Insufficient data"

    latest_event = (
        event_df.iloc[-1]["Event"]
        if not event_df.empty
        else "No confirmed event"
    )

    return {
        "trend": trend,
        "structure_state": structure_state,
        "latest_event": latest_event,
        "events": event_df,
        "swings": swings,
        "data": data
    }


# ==========================================
# 5. ATR CALCULATION
# ==========================================

def calculate_atr(df, period=14):

    previous_close = df["Close"].shift(1)

    tr1 = df["High"] - df["Low"]
    tr2 = (df["High"] - previous_close).abs()
    tr3 = (df["Low"] - previous_close).abs()

    true_range = pd.concat(
        [tr1, tr2, tr3],
        axis=1
    ).max(axis=1)

    return true_range.ewm(
        alpha=1 / period,
        adjust=False,
        min_periods=period
    ).mean()


# ==========================================
# 6. MULTI-TIMEFRAME STRUCTURE
# ==========================================

def analyze_multiple_timeframes(
    timeframe_data,
    left=DEFAULT_LEFT,
    right=DEFAULT_RIGHT
):

    results = {}

    for timeframe, df in timeframe_data.items():

        try:

            results[timeframe] = analyze_market_structure(
                df,
                left=left,
                right=right
            )

        except (ValueError, KeyError) as error:

            results[timeframe] = {
                "trend": "Unavailable",
                "structure_state": "Unavailable",
                "latest_event": str(error),
                "events": pd.DataFrame(),
                "swings": pd.DataFrame(),
                "data": pd.DataFrame()
            }

    return results
