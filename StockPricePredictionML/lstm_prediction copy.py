import os
import pickle
import numpy as np
import pandas as pd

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
# PATHS
# ============================================================

def get_paths(symbol):

    if symbol not in ALLOWED_COMPANIES_DataSet:

        raise ValueError(
            f"Invalid company: {symbol}"
        )

    name = ALLOWED_COMPANIES_DataSet[
        symbol
    ]

    dataset_path = os.path.join(
        DATASET_DIR,
        name + ".csv"
    )

    model_path = os.path.join(
        MODEL_DIR,
        name + ".keras"
    )

    scaler_path = os.path.join(
        MODEL_DIR,
        name + "_scaler.pkl"
    )

    metadata_path = os.path.join(
        MODEL_DIR,
        name + "_metadata.pkl"
    )

    return (
        dataset_path,
        model_path,
        scaler_path,
        metadata_path
    )


# ============================================================
# PREDICT
# ============================================================

def predict_stock_lstm(
    symbol,
    days=5
):

    (
        dataset_path,
        model_path,
        scaler_path,
        metadata_path
    ) = get_paths(symbol)

    # --------------------------------------------------------
    # Check files
    # --------------------------------------------------------

    if not os.path.exists(
        dataset_path
    ):

        raise FileNotFoundError(
            f"Dataset not found for {symbol}: "
            f"{dataset_path}"
        )

    if not os.path.exists(
        model_path
    ):

        raise FileNotFoundError(
            f"Trained model not found for {symbol}. "
            f"Please train the model from admin panel."
        )

    if not os.path.exists(
        scaler_path
    ):

        raise FileNotFoundError(
            f"Scaler not found for {symbol}."
        )

    # --------------------------------------------------------
    # Load dataset
    # --------------------------------------------------------

    df = pd.read_csv(
        dataset_path
    )

    close_column = None

    for column in df.columns:

        if column.lower() == "close":

            close_column = column

            break

    if close_column is None:

        for column in df.columns:

            if "close" in column.lower():

                close_column = column

                break

    if close_column is None:

        raise ValueError(
            "Close column not found."
        )

    df[close_column] = pd.to_numeric(
        df[close_column],
        errors="coerce"
    )

    df = df.dropna(
        subset=[close_column]
    )

    prices = df[
        close_column
    ].values.reshape(-1, 1)

    # --------------------------------------------------------
    # Load model
    # --------------------------------------------------------

    model = load_model(
        model_path
    )

    # --------------------------------------------------------
    # Load scaler
    # --------------------------------------------------------

    with open(
        scaler_path,
        "rb"
    ) as f:

        scaler = pickle.load(f)

    sequence_length = 60

    scaled = scaler.transform(
        prices
    )

    last_sequence = scaled[
        -sequence_length:
    ].reshape(
        1,
        sequence_length,
        1
    )

    # --------------------------------------------------------
    # Future predictions
    # --------------------------------------------------------

    future_predictions = []

    current_sequence = last_sequence.copy()

    for _ in range(days):

        prediction = model.predict(
            current_sequence,
            verbose=0
        )[0][0]

        future_predictions.append(
            prediction
        )

        new_sequence = np.append(
            current_sequence[0, 1:, 0],
            prediction
        )

        current_sequence = new_sequence.reshape(
            1,
            sequence_length,
            1
        )

    # --------------------------------------------------------
    # Convert back to price
    # --------------------------------------------------------

    future_predictions = scaler.inverse_transform(
        np.array(
            future_predictions
        ).reshape(-1, 1)
    ).flatten()

    current_price = float(
        prices[-1][0]
    )

    predicted_price = float(
        future_predictions[-1]
    )

    change_percent = (
        (
            predicted_price -
            current_price
        )
        /
        current_price
    ) * 100

    if change_percent > 0.5:

        trend = "Bullish"

    elif change_percent < -0.5:

        trend = "Bearish"

    else:

        trend = "Neutral"

    # --------------------------------------------------------
    # Future dates
    # --------------------------------------------------------

    last_date = pd.to_datetime(
        df.iloc[-1][
            df.columns[0]
        ]
    )

    dates = pd.bdate_range(
        start=last_date +
        pd.Timedelta(days=1),
        periods=days
    )

    chart_labels = [
        d.strftime("%Y-%m-%d")
        for d in dates
    ]

    chart_predictions = [
        round(float(x), 2)
        for x in future_predictions
    ]

    forecast = []

    for date, price in zip(
        chart_labels,
        chart_predictions
    ):

        forecast.append({

            "date": date,

            "price": price
        })

    # --------------------------------------------------------
    # Load metadata
    # --------------------------------------------------------

    metadata = {}

    if os.path.exists(
        metadata_path
    ):

        with open(
            metadata_path,
            "rb"
        ) as f:

            metadata = pickle.load(f)

    # --------------------------------------------------------
    # Result
    # --------------------------------------------------------

    return {

        "company_name":
            COMPANIES[symbol],

        "symbol":
            symbol,

        "actual_price":
            current_price,

        "predicted_price":
            predicted_price,

        "change_percent":
            round(
                change_percent,
                2
            ),

        "trend":
            trend,

        "data_points":
            len(df),

        "prediction_days":
            days,

        "analysis":
            f"The LSTM model predicts a "
            f"{trend.lower()} trend.",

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