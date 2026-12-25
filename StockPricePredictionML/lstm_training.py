import os
import pickle
import numpy as np
import pandas as pd

from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping


# ============================================================
# BASE PATHS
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

os.makedirs(MODEL_DIR, exist_ok=True)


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


# ============================================================
# GET DATASET PATH
# ============================================================

def get_dataset_path(symbol):

    if symbol not in ALLOWED_COMPANIES_DataSet:
        raise ValueError(
            f"Invalid company symbol: {symbol}"
        )

    dataset_name = ALLOWED_COMPANIES_DataSet[symbol]

    filename = dataset_name + ".csv"

    filepath = os.path.join(
        DATASET_DIR,
        filename
    )

    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Dataset not found: {filepath}"
        )

    return filepath


# ============================================================
# GET MODEL PATHS
# ============================================================

def get_model_paths(symbol):

    if symbol not in ALLOWED_COMPANIES_DataSet:
        raise ValueError(
            f"Invalid company symbol: {symbol}"
        )

    dataset_name = ALLOWED_COMPANIES_DataSet[symbol]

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
# LOAD DATASET
# ============================================================

def load_dataset(symbol):

    filepath = get_dataset_path(symbol)

    df = pd.read_csv(filepath)

    print("Dataset:", filepath)
    print("Rows:", len(df))
    print("Columns:", list(df.columns))

    # Find Close column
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
            "Close column not found in dataset."
        )

    df[close_column] = pd.to_numeric(
        df[close_column],
        errors="coerce"
    )

    df = df.dropna(
        subset=[close_column]
    )

    if len(df) < 100:

        raise ValueError(
            f"Dataset contains only {len(df)} rows. "
            f"At least 100 rows are required."
        )

    return df, close_column


# ============================================================
# TRAIN LSTM
# ============================================================

def train_lstm(symbol):

    print("\n====================================")
    print("TRAINING:", symbol)
    print("====================================")

    # --------------------------------------------------------
    # Load dataset
    # --------------------------------------------------------

    df, close_column = load_dataset(symbol)

    prices = df[close_column].values.reshape(-1, 1)

    # --------------------------------------------------------
    # Scaling
    # --------------------------------------------------------

    scaler = MinMaxScaler()

    scaled_data = scaler.fit_transform(
        prices
    )

    # --------------------------------------------------------
    # Sequence
    # --------------------------------------------------------

    sequence_length = 60

    X = []
    y = []

    for i in range(
        sequence_length,
        len(scaled_data)
    ):

        X.append(
            scaled_data[
                i-sequence_length:i,
                0
            ]
        )

        y.append(
            scaled_data[i, 0]
        )

    X = np.array(X)
    y = np.array(y)

    X = X.reshape(
        X.shape[0],
        X.shape[1],
        1
    )

    # --------------------------------------------------------
    # Train/Test split
    # --------------------------------------------------------

    split = int(
        len(X) * 0.80
    )

    X_train = X[:split]
    X_test = X[split:]

    y_train = y[:split]
    y_test = y[split:]

    print(
        "Training samples:",
        len(X_train)
    )

    print(
        "Testing samples:",
        len(X_test)
    )

    # --------------------------------------------------------
    # LSTM Model
    # --------------------------------------------------------

    model = Sequential()

    model.add(
        LSTM(
            64,
            return_sequences=True,
            input_shape=(
                sequence_length,
                1
            )
        )
    )

    model.add(
        Dropout(0.2)
    )

    model.add(
        LSTM(64)
    )

    model.add(
        Dropout(0.2)
    )

    model.add(
        Dense(32)
    )

    model.add(
        Dense(1)
    )

    model.compile(
        optimizer="adam",
        loss="mean_squared_error"
    )

    # --------------------------------------------------------
    # Early stopping
    # --------------------------------------------------------

    early_stop = EarlyStopping(
        monitor="val_loss",
        patience=5,
        restore_best_weights=True
    )

    # --------------------------------------------------------
    # Training
    # --------------------------------------------------------

    history = model.fit(

        X_train,
        y_train,

        validation_data=(
            X_test,
            y_test
        ),

        epochs=30,

        batch_size=32,

        callbacks=[
            early_stop
        ],

        verbose=1
    )

    # --------------------------------------------------------
    # Evaluation
    # --------------------------------------------------------

    predictions_scaled = model.predict(
        X_test,
        verbose=0
    )

    predictions = scaler.inverse_transform(
        predictions_scaled
    )

    actual = scaler.inverse_transform(
        y_test.reshape(-1, 1)
    )

    mae = mean_absolute_error(
        actual,
        predictions
    )

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predictions
        )
    )

    # --------------------------------------------------------
    # Save model
    # --------------------------------------------------------

    (
        model_path,
        scaler_path,
        metadata_path
    ) = get_model_paths(symbol)

    model.save(
        model_path
    )

    # --------------------------------------------------------
    # Save scaler
    # --------------------------------------------------------

    with open(
        scaler_path,
        "wb"
    ) as f:

        pickle.dump(
            scaler,
            f
        )

    # --------------------------------------------------------
    # Save metadata
    # --------------------------------------------------------

    dataset_name = ALLOWED_COMPANIES_DataSet[
        symbol
    ]

    metadata = {

        "symbol": symbol,

        "company_name": dataset_name,

        "dataset": dataset_name + ".csv",

        "data_points": len(df),

        "sequence_length": sequence_length,

        "epochs": len(
            history.history["loss"]
        ),

        "mae": float(mae),

        "rmse": float(rmse),

        "last_price": float(
            prices[-1][0]
        )
    }

    with open(
        metadata_path,
        "wb"
    ) as f:

        pickle.dump(
            metadata,
            f
        )

    print("\n====================================")
    print("TRAINING COMPLETED")
    print("====================================")

    print(
        "Company:",
        dataset_name
    )

    print(
        "MAE:",
        round(mae, 4)
    )

    print(
        "RMSE:",
        round(rmse, 4)
    )

    print(
        "Model:",
        model_path
    )

    return {

        "success": True,

        "symbol": symbol,

        "company": dataset_name,

        "dataset": dataset_name + ".csv",

        "data_points": len(df),

        "mae": round(
            float(mae),
            4
        ),

        "rmse": round(
            float(rmse),
            4
        ),

        "model_path": model_path
    }


# ============================================================
# TRAIN ALL COMPANIES
# ============================================================

def train_all_companies():

    results = []

    for symbol in ALLOWED_COMPANIES_DataSet:

        try:

            result = train_lstm(
                symbol
            )

            results.append(
                result
            )

        except Exception as e:

            print(
                f"Training failed for {symbol}:",
                e
            )

            results.append({

                "success": False,

                "symbol": symbol,

                "error": str(e)
            })

    return results