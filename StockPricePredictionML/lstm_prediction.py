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

MODEL_DIR = os.path.join(
    BASE_DIR,
    "static",
    "trained_models"
)


# ============================================================
# COMPANY MAPPING
# SAME MAPPING USED DURING TRAINING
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


# ============================================================
# COMPANY DISPLAY NAMES
# ============================================================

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

    if symbol not in ALLOWED_COMPANIES_DataSet:

        raise ValueError(
            f"Invalid company symbol: {symbol}"
        )

    dataset_name = ALLOWED_COMPANIES_DataSet[
        symbol
    ]

    model_path = os.path.join(
        MODEL_DIR,
        dataset_name + ".keras"
    )

    scaler_path = os.path.join(
        MODEL_DIR,
        dataset_name + "_scaler.pkl"
    )

    metadata_path = os.path.join(
        MODEL_DIR,
        dataset_name + "_metadata.pkl"
    )

    return (
        model_path,
        scaler_path,
        metadata_path
    )


# ============================================================
# GET LATEST MARKET DATA
# ============================================================

def get_latest_market_data(symbol):

    print()
    print("Fetching latest market data...")
    print("Symbol:", symbol)

    try:

        data = yf.download(
            symbol,
            period="6mo",
            interval="1d",
            auto_adjust=False,
            progress=False
        )

    except Exception as e:

        raise RuntimeError(
            f"Unable to fetch latest market data: {e}"
        )


    if data is None or data.empty:

        raise ValueError(
            f"No latest market data available for {symbol}."
        )


    # --------------------------------------------------------
    # Handle MultiIndex columns
    # --------------------------------------------------------

    if isinstance(
        data.columns,
        pd.MultiIndex
    ):

        try:

            close_data = data[
                ("Close", symbol)
            ]

        except Exception:

            close_data = data["Close"]

            if isinstance(
                close_data,
                pd.DataFrame
            ):

                close_data = close_data.iloc[:, 0]

    else:

        if "Close" not in data.columns:

            raise ValueError(
                f"Close price not available for {symbol}."
            )

        close_data = data["Close"]


    # --------------------------------------------------------
    # Clean data
    # --------------------------------------------------------

    close_data = pd.to_numeric(
        close_data,
        errors="coerce"
    )

    close_data = close_data.dropna()


    if len(close_data) < 60:

        raise ValueError(
            f"Only {len(close_data)} price records "
            f"available for {symbol}. "
            f"At least 60 records are required."
        )


    # --------------------------------------------------------
    # Latest price
    # --------------------------------------------------------

    latest_price = float(
        close_data.iloc[-1]
    )


    latest_date = close_data.index[-1]

    if hasattr(
        latest_date,
        "date"
    ):

        latest_date = latest_date.date()


    print(
        "Latest market date:",
        latest_date
    )

    print(
        "Latest market price:",
        latest_price
    )


    return (
        close_data,
        latest_date,
        latest_price
    )


# ============================================================
# PREDICT STOCK
# ============================================================

def predict_stock_lstm(
    symbol,
    days=5
):

    # --------------------------------------------------------
    # Validate symbol
    # --------------------------------------------------------

    if symbol not in COMPANIES:

        raise ValueError(
            f"Invalid company: {symbol}"
        )


    # --------------------------------------------------------
    # Validate days
    # --------------------------------------------------------

    days = int(days)

    if days <= 0:

        raise ValueError(
            "Prediction days must be greater than zero."
        )


    # --------------------------------------------------------
    # Get model paths
    # --------------------------------------------------------

    (
        model_path,
        scaler_path,
        metadata_path
    ) = get_model_paths(symbol)


    # --------------------------------------------------------
    # Check trained model
    # --------------------------------------------------------

    if not os.path.exists(
        model_path
    ):

        raise FileNotFoundError(
            f"Trained model not found for "
            f"{COMPANIES[symbol]}. "
            f"Please train this company from admin panel."
        )


    if not os.path.exists(
        scaler_path
    ):

        raise FileNotFoundError(
            f"Scaler not found for "
            f"{COMPANIES[symbol]}."
        )


    # --------------------------------------------------------
    # Fetch latest market data
    #
    # IMPORTANT:
    # We are NOT reading the old CSV here.
    # The CSV was used for training.
    # Latest yfinance data is used for prediction.
    # --------------------------------------------------------

    (
        close_prices,
        latest_market_date,
        current_price
    ) = get_latest_market_data(
        symbol
    )


    # --------------------------------------------------------
    # Convert prices
    # --------------------------------------------------------

    prices = close_prices.values.reshape(
        -1,
        1
    )


    # --------------------------------------------------------
    # Load trained model
    # --------------------------------------------------------

    print(
        "Loading model:",
        model_path
    )

    model = load_model(
        model_path
    )


    # --------------------------------------------------------
    # Load scaler
    # --------------------------------------------------------

    print(
        "Loading scaler:",
        scaler_path
    )

    with open(
        scaler_path,
        "rb"
    ) as f:

        scaler = pickle.load(f)


    # --------------------------------------------------------
    # Sequence length
    #
    # SAME AS TRAINING
    # --------------------------------------------------------

    sequence_length = 60


    # --------------------------------------------------------
    # Scale latest prices
    # --------------------------------------------------------

    scaled = scaler.transform(
        prices
    )


    # --------------------------------------------------------
    # Last 60 latest prices
    # --------------------------------------------------------

    current_sequence = scaled[
        -sequence_length:
    ].reshape(
        1,
        sequence_length,
        1
    )


    # --------------------------------------------------------
    # FUTURE PREDICTIONS
    # --------------------------------------------------------

    future_scaled = []


    for day_number in range(days):

        prediction = model.predict(
            current_sequence,
            verbose=0
        )[0][0]


        future_scaled.append(
            float(prediction)
        )


        # ---------------------------------------------
        # Add predicted value to next sequence
        # ---------------------------------------------

        new_sequence = np.append(
            current_sequence[
                0,
                1:,
                0
            ],
            prediction
        )


        current_sequence = new_sequence.reshape(
            1,
            sequence_length,
            1
        )


    # --------------------------------------------------------
    # Convert normalized predictions
    # back to actual ₹ price
    # --------------------------------------------------------

    future_predictions = scaler.inverse_transform(

        np.array(
            future_scaled
        ).reshape(
            -1,
            1
        )

    ).flatten()


    future_predictions = [

        float(x)

        for x in future_predictions

    ]


    # ========================================================
    # CURRENT DATE
    # ========================================================

    today = date.today()


    # ========================================================
    # FORECAST
    #
    # IMPORTANT:
    # Dates start from TODAY.
    # They are NOT based on CSV date.
    # ========================================================

    forecast = []


    for index, price in enumerate(
        future_predictions
    ):

        forecast_date = (
            today +
            timedelta(days=index)
        )


        # ---------------------------------------------
        # Change from current/latest market price
        # ---------------------------------------------

        change = (

            (
                price -
                current_price
            )
            /
            current_price

        ) * 100


        # ---------------------------------------------
        # Trend
        # ---------------------------------------------

        if change > 0.5:

            trend = "Bullish"

        elif change < -0.5:

            trend = "Bearish"

        else:

            trend = "Neutral"


        forecast.append({

            "day": index + 1,

            "date":
                forecast_date.strftime(
                    "%Y-%m-%d"
                ),

            "price":
                round(price, 2),

            "change":
                round(change, 2),

            "trend":
                trend
        })


    # ========================================================
    # FINAL PREDICTED PRICE
    # ========================================================

    predicted_price = float(
        future_predictions[-1]
    )


    # ========================================================
    # FINAL CHANGE
    # ========================================================

    change_percent = (

        (
            predicted_price -
            current_price
        )
        /
        current_price

    ) * 100


    # ========================================================
    # FINAL TREND
    # ========================================================

    if change_percent > 0.5:

        trend = "Bullish"

    elif change_percent < -0.5:

        trend = "Bearish"

    else:

        trend = "Neutral"


    # ========================================================
    # METADATA
    # ========================================================

    metadata = {}


    if os.path.exists(
        metadata_path
    ):

        try:

            with open(
                metadata_path,
                "rb"
            ) as f:

                metadata = pickle.load(f)

        except Exception:

            metadata = {}


    # ========================================================
    # CHART
    #
    # Only future predicted prices.
    # ========================================================

    chart_labels = []

    chart_predictions = []


    for item in forecast:

        chart_labels.append(
            item["date"]
        )

        chart_predictions.append(
            item["price"]
        )


    # ========================================================
    # ANALYSIS
    # ========================================================

    if change_percent > 0:

        analysis = (

            f"The LSTM model predicts that "
            f"{COMPANIES[symbol]} may show an "
            f"upward movement over the selected "
            f"forecast period. The predicted change "
            f"from the latest available market price "
            f"is {change_percent:.2f}%."

        )

    elif change_percent < 0:

        analysis = (

            f"The LSTM model predicts that "
            f"{COMPANIES[symbol]} may show a "
            f"downward movement over the selected "
            f"forecast period. The predicted change "
            f"from the latest available market price "
            f"is {abs(change_percent):.2f}%."

        )

    else:

        analysis = (

            f"The LSTM model predicts relatively "
            f"limited movement for "
            f"{COMPANIES[symbol]} over the selected "
            f"forecast period."

        )


    # ========================================================
    # RESULT
    # ========================================================

    return {

        "company_name":
            COMPANIES[symbol],

        "symbol":
            symbol,

        "actual_price":
            round(
                current_price,
                2
            ),

        "predicted_price":
            round(
                predicted_price,
                2
            ),

        "change_percent":
            round(
                change_percent,
                2
            ),

        "trend":
            trend,

        "data_points":
            len(close_prices),

        "prediction_days":
            days,

        "latest_market_date":
            latest_market_date.strftime(
                "%Y-%m-%d"
            ),

        "prediction_start_date":
            today.strftime(
                "%Y-%m-%d"
            ),

        "analysis":
            analysis,

        "forecast":
            forecast,

        "chart": {

            "labels":
                chart_labels,

            "predicted":
                chart_predictions
        },

        "mae":
            metadata.get(
                "mae",
                0
            ),

        "rmse":
            metadata.get(
                "rmse",
                0
            )
    }