import os
import pickle
from datetime import date, timedelta

import numpy as np
import pandas as pd
import yfinance as yf

from tensorflow.keras.models import load_model


# ============================================================
# PATHS
# ============================================================

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATASET_DIR = os.path.join(
    BASE_DIR,
    "static",
    "dataset"
)

MODEL_DIR = os.path.join(
    BASE_DIR,
    "static",
    "trained_models"
)


# ============================================================
# COMPANY MAPPING
# ============================================================

ALLOWED_COMPANIES_DataSet = {

    "RELIANCE.NS": "Reliance",

    "TCS.NS": "TCS",

    "INFY.NS": "Infosys",

    "HDFCBANK.NS": "HDFC_Bank",

    "ICICIBANK.NS": "ICICI_Bank",

    "SBIN.NS": "SBI",

    "ITC.NS": "ITC",

    "LT.NS": "Larsen_Toubro",

    "BHARTIARTL.NS": "Bharti_Airtel",

    "HINDUNILVR.NS": "Hindustan_Unilever"
}


COMPANIES = {

    "RELIANCE.NS": "Reliance Industries",

    "TCS.NS": "TCS",

    "INFY.NS": "Infosys",

    "HDFCBANK.NS": "HDFC Bank",

    "ICICIBANK.NS": "ICICI Bank",

    "SBIN.NS": "State Bank of India",

    "ITC.NS": "ITC",

    "LT.NS": "Larsen & Toubro",

    "BHARTIARTL.NS": "Bharti Airtel",

    "HINDUNILVR.NS": "Hindustan Unilever"
}


# ============================================================
# GET MODEL PATHS
# ============================================================

def get_model_paths(symbol):

    dataset_name = ALLOWED_COMPANIES_DataSet[symbol]

    model_path = os.path.join(
        MODEL_DIR,
        dataset_name + ".keras"
    )

    scaler_path = os.path.join(
        MODEL_DIR,
        dataset_name + "_scaler.pkl"
    )

    return model_path, scaler_path


# ============================================================
# GET LATEST MARKET DATA
# ============================================================

def get_latest_market_data(symbol):

    print(
        f"Getting latest market data for {symbol}"
    )

    data = yf.download(
        symbol,
        period="6mo",
        interval="1d",
        auto_adjust=False,
        progress=False
    )

    if data is None or data.empty:

        raise ValueError(
            f"No live market data available for {symbol}"
        )

    # Handle MultiIndex columns
    if isinstance(
        data.columns,
        pd.MultiIndex
    ):

        close = data[
            ("Close", symbol)
        ]

    else:

        close = data["Close"]

    close = pd.to_numeric(
        close,
        errors="coerce"
    ).dropna()

    if len(close) < 60:

        raise ValueError(
            f"Not enough recent data for {symbol}"
        )

    return close


# ============================================================
# PREDICT TODAY + TOMORROW
# ============================================================

def predict_today_tomorrow(symbol):

    model_path, scaler_path = (
        get_model_paths(symbol)
    )

    # --------------------------------------------------------
    # Check saved model
    # --------------------------------------------------------

    if not os.path.exists(
        model_path
    ):

        raise FileNotFoundError(
            f"Model not trained for {symbol}"
        )

    if not os.path.exists(
        scaler_path
    ):

        raise FileNotFoundError(
            f"Scaler not found for {symbol}"
        )

    # --------------------------------------------------------
    # Get latest market prices
    # --------------------------------------------------------

    close_prices = get_latest_market_data(
        symbol
    )

    current_market_price = float(
        close_prices.iloc[-1]
    )

    latest_market_date = (
        close_prices.index[-1]
    )

    # --------------------------------------------------------
    # Load scaler
    # --------------------------------------------------------

    with open(
        scaler_path,
        "rb"
    ) as f:

        scaler = pickle.load(f)

    # --------------------------------------------------------
    # Load LSTM
    # --------------------------------------------------------

    model = load_model(
        model_path
    )

    # --------------------------------------------------------
    # Scale data
    # --------------------------------------------------------

    prices = close_prices.values.reshape(
        -1,
        1
    )

    scaled_prices = scaler.transform(
        prices
    )

    sequence_length = 60

    sequence = scaled_prices[
        -sequence_length:
    ].reshape(
        1,
        sequence_length,
        1
    )

    # ========================================================
    # PREDICTION 1
    # ========================================================

    today_scaled = model.predict(
        sequence,
        verbose=0
    )[0][0]

    today_price = scaler.inverse_transform(
        np.array([
            [today_scaled]
        ])
    )[0][0]

    today_price = float(
        today_price
    )

    # ========================================================
    # PREDICTION 2
    # ========================================================

    new_sequence = np.append(
        sequence[0, 1:, 0],
        today_scaled
    )

    new_sequence = new_sequence.reshape(
        1,
        sequence_length,
        1
    )

    tomorrow_scaled = model.predict(
        new_sequence,
        verbose=0
    )[0][0]

    tomorrow_price = scaler.inverse_transform(
        np.array([
            [tomorrow_scaled]
        ])
    )[0][0]

    tomorrow_price = float(
        tomorrow_price
    )

    # ========================================================
    # CALENDAR DATES
    # ========================================================

    today = date.today()

    tomorrow = today + timedelta(
        days=1
    )

    # ========================================================
    # CHANGES
    # ========================================================

    today_change = (
        (
            today_price -
            current_market_price
        )
        /
        current_market_price
    ) * 100

    tomorrow_change = (
        (
            tomorrow_price -
            today_price
        )
        /
        today_price
    ) * 100

    # ========================================================
    # TREND
    # ========================================================

    if tomorrow_change > 0.5:

        trend = "Bullish"

    elif tomorrow_change < -0.5:

        trend = "Bearish"

    else:

        trend = "Neutral"

    return {

        "symbol":
            symbol,

        "company":
            COMPANIES[symbol],

        "today_date":
            today.strftime(
                "%Y-%m-%d"
            ),

        "tomorrow_date":
            tomorrow.strftime(
                "%Y-%m-%d"
            ),

        "latest_market_date":
            pd.to_datetime(
                latest_market_date
            ).strftime(
                "%Y-%m-%d"
            ),

        "latest_market_price":
            round(
                current_market_price,
                2
            ),

        "today_prediction":
            round(
                today_price,
                2
            ),

        "tomorrow_prediction":
            round(
                tomorrow_price,
                2
            ),

        "today_change":
            round(
                today_change,
                2
            ),

        "tomorrow_change":
            round(
                tomorrow_change,
                2
            ),

        "trend":
            trend
    }


# ============================================================
# ALL COMPANIES
# ============================================================

def get_market_prediction():

    results = []

    for symbol in ALLOWED_COMPANIES_DataSet:

        try:

            result = predict_today_tomorrow(
                symbol
            )

            results.append(
                result
            )

        except Exception as e:

            print(
                f"Prediction failed "
                f"for {symbol}: {e}"
            )

            results.append({

                "symbol":
                    symbol,

                "company":
                    COMPANIES[symbol],

                "error":
                    str(e)
            })

    # --------------------------------------------------------
    # Valid results
    # --------------------------------------------------------

    valid_results = [

        item

        for item in results

        if "error" not in item

    ]

    # --------------------------------------------------------
    # Sort by tomorrow change
    # --------------------------------------------------------

    valid_results.sort(
        key=lambda x:
            x["tomorrow_change"],
        reverse=True
    )

    # --------------------------------------------------------
    # Market summary
    # --------------------------------------------------------

    bullish = sum(

        1

        for item in valid_results

        if item["trend"] == "Bullish"

    )

    bearish = sum(

        1

        for item in valid_results

        if item["trend"] == "Bearish"

    )

    neutral = sum(

        1

        for item in valid_results

        if item["trend"] == "Neutral"

    )

    if valid_results:

        average_today = sum(
            item["today_change"]
            for item in valid_results
        ) / len(valid_results)

        average_tomorrow = sum(
            item["tomorrow_change"]
            for item in valid_results
        ) / len(valid_results)

    else:

        average_today = 0

        average_tomorrow = 0

    if average_tomorrow > 0.5:

        market_trend = "Bullish"

    elif average_tomorrow < -0.5:

        market_trend = "Bearish"

    else:

        market_trend = "Neutral"

    # --------------------------------------------------------
    # Chart data
    # --------------------------------------------------------

    chart = {

        "companies": [
            item["company"]
            for item in valid_results
        ],

        "market_prices": [
            item["latest_market_price"]
            for item in valid_results
        ],

        "today_predictions": [
            item["today_prediction"]
            for item in valid_results
        ],

        "tomorrow_predictions": [
            item["tomorrow_prediction"]
            for item in valid_results
        ],

        "today_changes": [
            item["today_change"]
            for item in valid_results
        ],

        "tomorrow_changes": [
            item["tomorrow_change"]
            for item in valid_results
        ]
    }

    return {

        "results":
            valid_results,

        "errors":
            [
                item
                for item in results
                if "error" in item
            ],

        "summary": {

            "total":
                len(valid_results),

            "bullish":
                bullish,

            "bearish":
                bearish,

            "neutral":
                neutral,

            "average_today":
                round(
                    average_today,
                    2
                ),

            "average_tomorrow":
                round(
                    average_tomorrow,
                    2
                ),

            "market_trend":
                market_trend
        },

        "chart":
            chart
    }