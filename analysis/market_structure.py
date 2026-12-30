
import pandas as pd


def detect_swings(df, left=3, right=3):
    """
    Detect confirmed Swing High and Swing Low.
    A swing is confirmed only after 'right' candles.
    """

    data = df.copy().reset_index(drop=True)

    data["Swing_High"] = False
    data["Swing_Low"] = False

    required = {"High", "Low"}

    if not required.issubset(data.columns):
        raise ValueError("DataFrame must contain High and Low columns")

    for i in range(left, len(data) - right):

        high_range = data["High"].iloc[i-left:i+right+1]
        low_range = data["Low"].iloc[i-left:i+right+1]

        current_high = data["High"].iloc[i]
        current_low = data["Low"].iloc[i]

        if current_high == high_range.max():
            data.loc[i, "Swing_High"] = True

        if current_low == low_range.min():
            data.loc[i, "Swing_Low"] = True

    return data


def analyze_market_structure(df, left=3, right=3):
    """
    Basic market structure analysis:
    Swing High, Swing Low, BOS and CHoCH.
    """

    if df is None or df.empty:
        return {
            "trend": "Unknown",
            "latest_event": "No data",
            "swings": pd.DataFrame()
        }

    data = detect_swings(df, left, right)

    last_high = None
    last_low = None
    trend = "Unknown"
    events = []

    for i in range(len(data)):

        if data.loc[i, "Swing_High"]:
            last_high = data.loc[i, "High"]

        if data.loc[i, "Swing_Low"]:
            last_low = data.loc[i, "Low"]

        close = data.loc[i, "Close"]

        # Bullish break
        if last_high is not None and close > last_high:

            event = (
                "CHoCH Bullish"
                if trend == "Bearish"
                else "BOS Bullish"
            )

            events.append({
                "Index": i,
                "Event": event,
                "Price": close
            })

            trend = "Bullish"
            last_high = None

        # Bearish break
        elif last_low is not None and close < last_low:

            event = (
                "CHoCH Bearish"
                if trend == "Bullish"
                else "BOS Bearish"
            )

            events.append({
                "Index": i,
                "Event": event,
                "Price": close
            })

            trend = "Bearish"
            last_low = None

    event_df = pd.DataFrame(events)

    latest_event = (
        event_df.iloc[-1]["Event"]
        if not event_df.empty
        else "No confirmed break"
    )

    swings = data[
        (data["Swing_High"]) | (data["Swing_Low"])
    ].copy()

    return {
        "trend": trend,
        "latest_event": latest_event,
        "events": event_df,
        "swings": swings,
        "data": data
    }
