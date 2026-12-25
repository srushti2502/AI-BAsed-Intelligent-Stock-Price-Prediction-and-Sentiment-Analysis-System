# UPDATED LSTM PREDICTION MODULE
# Copy this entire file over your existing lstm_prediction.py

import os
import pickle
import hashlib
import numpy as np
import pandas as pd

from django.conf import settings

from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Input
from tensorflow.keras.callbacks import EarlyStopping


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


def get_model_directory():
    directory = os.path.join(
        settings.BASE_DIR,
        "static",
        "trained_models"
    )
    os.makedirs(directory, exist_ok=True)
    return directory


def get_model_paths(symbol):
    safe_symbol = symbol.replace(".", "_")
    directory = get_model_directory()

    return (
        os.path.join(directory, safe_symbol + ".keras"),
        os.path.join(directory, safe_symbol + "_scaler.pkl"),
        os.path.join(directory, safe_symbol + "_metadata.pkl")
    )


def find_dataset(symbol):
    dataset_dir = os.path.join(
        settings.BASE_DIR,
        "static",
        "dataset"
    )

    if not os.path.exists(dataset_dir):
        raise FileNotFoundError(
            "static/dataset folder was not found."
        )

    possible_files = [
        f"{symbol}.csv",
        f"{symbol.lower()}.csv",
        f"{symbol.replace('.NS', '')}.csv",
        f"{symbol.replace('.NS', '').lower()}.csv"
    ]

    for filename in possible_files:
        path = os.path.join(dataset_dir, filename)
        if os.path.exists(path):
            return path

    symbol_without_ns = symbol.replace(".NS", "").lower()

    for filename in os.listdir(dataset_dir):
        if not filename.lower().endswith(".csv"):
            continue

        name = filename.lower()

        if (
            symbol.lower() in name
            or symbol_without_ns in name
        ):
            return os.path.join(dataset_dir, filename)

    raise FileNotFoundError(
        f"Dataset not found for {symbol}"
    )


def load_stock_data(symbol):
    path = find_dataset(symbol)
    df = pd.read_csv(path)

    date_column = None

    for column in df.columns:
        if column.lower() == "date":
            date_column = column
            break

    if date_column:
        df[date_column] = pd.to_datetime(
            df[date_column],
            errors="coerce"
        )
        df = df.sort_values(date_column)

    close_column = None

    for column in df.columns:
        if column.lower() == "close":
            close_column = column
            break

    if close_column is None:
        for column in df.columns:
            if column.lower() == "adj close":
                close_column = column
                break

    if close_column is None:
        raise ValueError(
            "Close or Adj Close column not found."
        )

    df[close_column] = pd.to_numeric(
        df[close_column],
        errors="coerce"
    )

    df = df.dropna(
        subset=[close_column]
    ).reset_index(drop=True)

    return df, close_column, date_column


def get_dataset_signature(path):
    stat = os.stat(path)

    value = (
        str(stat.st_size)
        + "_"
        + str(stat.st_mtime_ns)
    )

    return hashlib.md5(
        value.encode()
    ).hexdigest()


def saved_model_is_current(symbol, dataset_path):
    model_path, scaler_path, metadata_path = get_model_paths(symbol)

    if not os.path.exists(model_path):
        return False

    if not os.path.exists(scaler_path):
        return False

    if not os.path.exists(metadata_path):
        return False

    try:
        with open(metadata_path, "rb") as file:
            metadata = pickle.load(file)

        return (
            metadata.get("dataset_signature")
            == get_dataset_signature(dataset_path)
        )

    except Exception:
        return False


def train_and_save_model(symbol):
    print(f"Training LSTM model for {symbol}...")

    df, close_column, date_column = load_stock_data(symbol)

    prices = df[close_column].values.astype("float32")

    if len(prices) < 100:
        raise ValueError(
            f"At least 100 records are required. "
            f"Only {len(prices)} records found."
        )

    sequence_length = 60

    scaler = MinMaxScaler(
        feature_range=(0, 1)
    )

    scaled_prices = scaler.fit_transform(
        prices.reshape(-1, 1)
    )

    X = []
    y = []

    for i in range(sequence_length, len(scaled_prices)):
        X.append(
            scaled_prices[
                i - sequence_length:i,
                0
            ]
        )
        y.append(scaled_prices[i, 0])

    X = np.array(X)
    y = np.array(y)

    X = X.reshape(
        X.shape[0],
        X.shape[1],
        1
    )

    model = Sequential([
        Input(shape=(sequence_length, 1)),
        LSTM(64, return_sequences=True),
        Dropout(0.2),
        LSTM(64, return_sequences=False),
        Dropout(0.2),
        Dense(32),
        Dense(1)
    ])

    model.compile(
        optimizer="adam",
        loss="mean_squared_error"
    )

    early_stop = EarlyStopping(
        monitor="loss",
        patience=5,
        restore_best_weights=True
    )

    model.fit(
        X,
        y,
        epochs=30,
        batch_size=32,
        verbose=1,
        callbacks=[early_stop]
    )

    predictions_scaled = model.predict(
        X,
        verbose=0
    )

    predictions = scaler.inverse_transform(
        predictions_scaled
    ).flatten()

    actual_values = scaler.inverse_transform(
        y.reshape(-1, 1)
    ).flatten()

    mae = mean_absolute_error(
        actual_values,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual_values,
            predictions
        )
    )

    model_path, scaler_path, metadata_path = get_model_paths(symbol)

    dataset_path = find_dataset(symbol)

    model.save(model_path)

    with open(scaler_path, "wb") as file:
        pickle.dump(scaler, file)

    metadata = {
        "dataset_signature":
            get_dataset_signature(dataset_path),
        "data_points":
            int(len(df)),
        "sequence_length":
            sequence_length,
        "mae":
            float(mae),
        "rmse":
            float(rmse)
    }

    with open(metadata_path, "wb") as file:
        pickle.dump(metadata, file)

    print(f"LSTM model saved for {symbol}")

    return model, scaler, metadata


def get_model(symbol):
    dataset_path = find_dataset(symbol)

    model_path, scaler_path, metadata_path = get_model_paths(symbol)

    if saved_model_is_current(
        symbol,
        dataset_path
    ):
        print(
            f"Loading saved LSTM model for {symbol}..."
        )

        model = load_model(model_path)

        with open(scaler_path, "rb") as file:
            scaler = pickle.load(file)

        with open(metadata_path, "rb") as file:
            metadata = pickle.load(file)

        return model, scaler, metadata

    print(
        f"No current saved model found for {symbol}. "
        f"Training new model..."
    )

    return train_and_save_model(symbol)


def predict_stock_lstm(symbol, prediction_days=5,dataset="RELIANCE"):
    prediction_days = int(prediction_days)

    if prediction_days < 1:
        prediction_days = 1

    if prediction_days > 30:
        prediction_days = 30

    df, close_column, date_column = load_stock_data(dataset)

    prices = df[close_column].values.astype("float32")

    if len(prices) < 100:
        raise ValueError(
            f"At least 100 records are required. "
            f"Only {len(prices)} records found."
        )

    model, scaler, metadata = get_model(symbol)

    sequence_length = metadata.get(
        "sequence_length",
        60
    )

    scaled_prices = scaler.transform(
        prices.reshape(-1, 1)
    )

    current_price = float(prices[-1])

    last_sequence = scaled_prices[
        -sequence_length:
    ].copy()

    future_predictions = []

    for _ in range(prediction_days):
        input_sequence = last_sequence.reshape(
            1,
            sequence_length,
            1
        )

        next_scaled = model.predict(
            input_sequence,
            verbose=0
        )[0][0]

        next_price = scaler.inverse_transform(
            np.array([[next_scaled]])
        )[0][0]

        future_predictions.append(
            float(next_price)
        )

        last_sequence = np.concatenate(
            [
                last_sequence[1:],
                np.array([[next_scaled]])
            ],
            axis=0
        )

    final_predicted_price = float(
        future_predictions[-1]
    )

    change_percent = (
        (
            final_predicted_price
            - current_price
        )
        / current_price
    ) * 100

    if change_percent >= 2:
        trend = "BULLISH"
    elif change_percent <= -2:
        trend = "BEARISH"
    else:
        trend = "SIDEWAYS"

    forecast = []

    if date_column:
        last_date = pd.to_datetime(
            df[date_column].iloc[-1]
        )
    else:
        last_date = pd.Timestamp.today()

    for index, price in enumerate(
        future_predictions,
        start=1
    ):
        future_date = (
            last_date
            + pd.tseries.offsets.BDay(index)
        )

        forecast.append({
            "day": index,
            "date": future_date.strftime(
                "%Y-%m-%d"
            ),
            "price": round(
                float(price),
                2
            )
        })

    if trend == "BULLISH":
        analysis = (
            "The LSTM model predicts an "
            "upward movement over the selected "
            "forecast period."
        )
    elif trend == "BEARISH":
        analysis = (
            "The LSTM model predicts a "
            "downward movement over the selected "
            "forecast period."
        )
    else:
        analysis = (
            "The LSTM model predicts a relatively "
            "stable movement over the selected "
            "forecast period."
        )

    chart_labels = [
        item["date"]
        for item in forecast
    ]

    chart_predictions = [
        item["price"]
        for item in forecast
    ]

    return {
        "success": True,

        "company_name":
            COMPANIES.get(
                symbol,
                symbol
            ),

        "symbol":
            symbol,

        "actual_price":
            round(
                current_price,
                2
            ),

        "predicted_price":
            round(
                final_predicted_price,
                2
            ),

        "change_percent":
            round(
                float(change_percent),
                2
            ),

        "trend":
            trend,

        "model":
            "LSTM",

        "data_points":
            int(len(df)),

        "prediction_days":
            prediction_days,

        "analysis":
            analysis,

        "mae":
            round(
                float(
                    metadata.get(
                        "mae",
                        0
                    )
                ),
                4
            ),

        "rmse":
            round(
                float(
                    metadata.get(
                        "rmse",
                        0
                    )
                ),
                4
            ),

        "forecast":
            forecast,

        "chart": {
            "labels":
                chart_labels,
            "predicted":
                chart_predictions
        }
    }
