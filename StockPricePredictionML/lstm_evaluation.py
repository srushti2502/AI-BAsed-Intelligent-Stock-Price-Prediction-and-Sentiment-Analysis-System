import os
import pickle
import numpy as np
import pandas as pd

from django.conf import settings

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)

from tensorflow.keras.models import load_model


# =====================================================
# COMPANIES + DATASET MAPPING
# =====================================================

ALLOWED_COMPANIES_DataSet = {

    "RELIANCE.NS":
        "Reliance",

    "TCS.NS":
        "TCS",

    "INFY.NS":
        "Infosys",

    "HDFCBANK.NS":
        "HDFC_Bank",

    "ICICIBANK.NS":
        "ICICI_Bank",

    "SBIN.NS":
        "SBI",

    "ITC.NS":
        "ITC",

    "LT.NS":
        "Larsen_Toubro",

    "BHARTIARTL.NS":
        "Bharti_Airtel",

    "HINDUNILVR.NS":
        "Hindustan_Unilever"
}


# =====================================================
# COMPANY DISPLAY NAMES
# =====================================================

COMPANIES = {

    "RELIANCE.NS":
        "Reliance Industries",

    "TCS.NS":
        "TCS",

    "INFY.NS":
        "Infosys",

    "HDFCBANK.NS":
        "HDFC Bank",

    "ICICIBANK.NS":
        "ICICI Bank",

    "SBIN.NS":
        "State Bank of India",

    "ITC.NS":
        "ITC",

    "LT.NS":
        "Larsen & Toubro",

    "BHARTIARTL.NS":
        "Bharti Airtel",

    "HINDUNILVR.NS":
        "Hindustan Unilever"
}


# =====================================================
# DIRECTORIES
# =====================================================

def get_dataset_directory():

    return os.path.join(
        settings.BASE_DIR,
        "static",
        "dataset"
    )


def get_model_directory():

    return os.path.join(
        settings.BASE_DIR,
        "static",
        "trained_models"
    )


# =====================================================
# GET DATASET PATH
# =====================================================

def get_dataset_path(symbol):

    if symbol not in ALLOWED_COMPANIES_DataSet:
        raise ValueError(
            f"Invalid company symbol: {symbol}"
        )

    filename = (
        ALLOWED_COMPANIES_DataSet[symbol]
        + ".csv"
    )

    path = os.path.join(
        get_dataset_directory(),
        filename
    )

    return path


# =====================================================
# GET MODEL PATHS
#
# IMPORTANT:
# These names must exactly match lstm_training.py
#
# Example:
# Infosys.keras
# Infosys_scaler.pkl
# Infosys_metadata.pkl
# =====================================================

def get_model_paths(symbol):

    if symbol not in ALLOWED_COMPANIES_DataSet:
        raise ValueError(
            f"Invalid company symbol: {symbol}"
        )

    company_file_name = (
        ALLOWED_COMPANIES_DataSet[symbol]
    )

    model_directory = get_model_directory()

    model_path = os.path.join(
        model_directory,
        company_file_name + ".keras"
    )

    scaler_path = os.path.join(
        model_directory,
        company_file_name + "_scaler.pkl"
    )

    metadata_path = os.path.join(
        model_directory,
        company_file_name + "_metadata.pkl"
    )

    return (
        model_path,
        scaler_path,
        metadata_path
    )


# =====================================================
# LOAD DATASET
# =====================================================

def load_stock_data(symbol):

    dataset_path = get_dataset_path(
        symbol
    )

    if not os.path.exists(
        dataset_path
    ):

        raise FileNotFoundError(
            "Dataset not found: "
            + dataset_path
        )

    df = pd.read_csv(
        dataset_path
    )

    # -------------------------------------------------
    # FIND DATE COLUMN
    # -------------------------------------------------

    date_column = None

    for column in df.columns:

        if column.lower() == "date":

            date_column = column

            break

    # -------------------------------------------------
    # SORT BY DATE
    # -------------------------------------------------

    if date_column:

        df[date_column] = pd.to_datetime(
            df[date_column],
            errors="coerce"
        )

        df = df.sort_values(
            date_column
        )

    # -------------------------------------------------
    # FIND CLOSE COLUMN
    # -------------------------------------------------

    close_column = None

    for column in df.columns:

        if column.lower() == "close":

            close_column = column

            break

    # -------------------------------------------------
    # FALLBACK: ADJ CLOSE
    # -------------------------------------------------

    if close_column is None:

        for column in df.columns:

            if column.lower() == "adj close":

                close_column = column

                break

    if close_column is None:

        raise ValueError(
            "Close or Adj Close column not found "
            f"for {symbol}"
        )

    # -------------------------------------------------
    # CONVERT CLOSE TO NUMERIC
    # -------------------------------------------------

    df[close_column] = pd.to_numeric(
        df[close_column],
        errors="coerce"
    )

    # -------------------------------------------------
    # REMOVE INVALID ROWS
    # -------------------------------------------------

    df = df.dropna(
        subset=[
            close_column
        ]
    )

    df = df.reset_index(
        drop=True
    )

    return (
        df,
        close_column,
        date_column
    )


# =====================================================
# CHECK SAVED MODEL
# =====================================================

def model_exists(symbol):

    (
        model_path,
        scaler_path,
        metadata_path
    ) = get_model_paths(
        symbol
    )

    return (
        os.path.exists(model_path)
        and
        os.path.exists(scaler_path)
        and
        os.path.exists(metadata_path)
    )


# =====================================================
# EVALUATE SAVED LSTM MODEL
# =====================================================

def evaluate_model(
    symbol,
    max_points=250
):

    # -------------------------------------------------
    # VALIDATE COMPANY
    # -------------------------------------------------

    if symbol not in COMPANIES:

        raise ValueError(
            "Invalid company."
        )

    # -------------------------------------------------
    # MODEL PATHS
    # -------------------------------------------------

    (
        model_path,
        scaler_path,
        metadata_path
    ) = get_model_paths(
        symbol
    )

    # -------------------------------------------------
    # CHECK FILES
    # -------------------------------------------------

    missing_files = []

    if not os.path.exists(
        model_path
    ):
        missing_files.append(
            os.path.basename(model_path)
        )

    if not os.path.exists(
        scaler_path
    ):
        missing_files.append(
            os.path.basename(scaler_path)
        )

    if not os.path.exists(
        metadata_path
    ):
        missing_files.append(
            os.path.basename(metadata_path)
        )

    if missing_files:

        return {

            "success": False,

            "message":
                "Saved model files are missing.",

            "missing_files":
                missing_files
        }

    # -------------------------------------------------
    # LOAD DATASET
    # -------------------------------------------------

    (
        df,
        close_column,
        date_column
    ) = load_stock_data(
        symbol
    )

    # -------------------------------------------------
    # GET CLOSE PRICES
    # -------------------------------------------------

    prices = df[
        close_column
    ].values.astype(
        "float32"
    )

    # -------------------------------------------------
    # LOAD SCALER
    # -------------------------------------------------

    with open(
        scaler_path,
        "rb"
    ) as file:

        scaler = pickle.load(
            file
        )

    # -------------------------------------------------
    # LOAD METADATA
    # -------------------------------------------------

    with open(
        metadata_path,
        "rb"
    ) as file:

        metadata = pickle.load(
            file
        )

    # -------------------------------------------------
    # SEQUENCE LENGTH
    # -------------------------------------------------

    sequence_length = int(
        metadata.get(
            "sequence_length",
            60
        )
    )

    # -------------------------------------------------
    # CHECK DATA
    # -------------------------------------------------

    if len(prices) <= sequence_length:

        raise ValueError(
            "Not enough historical data "
            "for evaluation."
        )

    # -------------------------------------------------
    # LOAD SAVED .KERAS MODEL
    # -------------------------------------------------

    model = load_model(
        model_path
    )

    # -------------------------------------------------
    # SCALE PRICES
    # -------------------------------------------------

    scaled_prices = scaler.transform(
        prices.reshape(
            -1,
            1
        )
    )

    # -------------------------------------------------
    # CREATE SEQUENCES
    # -------------------------------------------------

    X = []

    actual_scaled = []

    for i in range(
        sequence_length,
        len(scaled_prices)
    ):

        sequence = scaled_prices[
            i - sequence_length:i,
            0
        ]

        X.append(
            sequence
        )

        actual_scaled.append(
            scaled_prices[
                i,
                0
            ]
        )

    X = np.array(
        X,
        dtype="float32"
    )

    actual_scaled = np.array(
        actual_scaled,
        dtype="float32"
    )

    # -------------------------------------------------
    # LSTM INPUT SHAPE
    # -------------------------------------------------

    X = X.reshape(
        X.shape[0],
        X.shape[1],
        1
    )

    # -------------------------------------------------
    # PREDICT
    # -------------------------------------------------

    predicted_scaled = model.predict(
        X,
        verbose=0
    ).flatten()

    # -------------------------------------------------
    # CONVERT BACK TO REAL PRICE
    # -------------------------------------------------

    actual = scaler.inverse_transform(
        actual_scaled.reshape(
            -1,
            1
        )
    ).flatten()

    predicted = scaler.inverse_transform(
        predicted_scaled.reshape(
            -1,
            1
        )
    ).flatten()

    # -------------------------------------------------
    # ERROR
    # -------------------------------------------------

    errors = (
        actual - predicted
    )

    absolute_errors = np.abs(
        errors
    )

    # -------------------------------------------------
    # MAE
    # -------------------------------------------------

    mae = mean_absolute_error(
        actual,
        predicted
    )

    # -------------------------------------------------
    # RMSE
    # -------------------------------------------------

    rmse = np.sqrt(
        mean_squared_error(
            actual,
            predicted
        )
    )

    # -------------------------------------------------
    # MAPE
    # -------------------------------------------------

    safe_actual = np.where(
        np.abs(actual) < 0.000001,
        0.000001,
        actual
    )

    mape = np.mean(
        np.abs(
            (actual - predicted)
            / safe_actual
        )
    ) * 100

    # -------------------------------------------------
    # ACCURACY
    #
    # Dashboard display only.
    # -------------------------------------------------

    accuracy = max(
        0,
        100 - mape
    )

    # -------------------------------------------------
    # LIMIT GRAPH POINTS
    # -------------------------------------------------

    total_points = len(
        actual
    )

    start_index = max(
        0,
        total_points - int(
            max_points
        )
    )

    actual_display = actual[
        start_index:
    ]

    predicted_display = predicted[
        start_index:
    ]

    errors_display = errors[
        start_index:
    ]

    # -------------------------------------------------
    # DATES
    # -------------------------------------------------

    if date_column:

        dates = pd.to_datetime(
            df[date_column],
            errors="coerce"
        ).iloc[
            sequence_length:
        ].reset_index(
            drop=True
        )

        dates = dates.iloc[
            start_index:
        ]

        chart_labels = []

        for value in dates:

            if pd.isna(value):

                chart_labels.append(
                    "-"
                )

            else:

                chart_labels.append(
                    value.strftime(
                        "%Y-%m-%d"
                    )
                )

    else:

        chart_labels = [

            str(index + 1)

            for index in range(
                len(actual_display)
            )
        ]

    # -------------------------------------------------
    # LAST TRAINING TIME
    # -------------------------------------------------

    model_modified = os.path.getmtime(
        model_path
    )

    model_date = pd.to_datetime(
        model_modified,
        unit="s"
    )

    # -------------------------------------------------
    # LAST DATA DATE
    # -------------------------------------------------

    latest_data_date = None

    if date_column:

        valid_dates = df[
            date_column
        ].dropna()

        if len(valid_dates) > 0:

            latest_data_date = pd.to_datetime(
                valid_dates.iloc[-1]
            ).strftime(
                "%d %b %Y"
            )

    # -------------------------------------------------
    # RETURN RESULT
    # -------------------------------------------------

    return {

        "success":
            True,

        "symbol":
            symbol,

        "company_name":
            COMPANIES[symbol],

        "model":
            "LSTM",

        "model_file":
            os.path.basename(
                model_path
            ),

        "data_points":
            int(
                len(prices)
            ),

        "evaluation_points":
            int(
                len(actual)
            ),

        "sequence_length":
            sequence_length,

        "mae":
            round(
                float(mae),
                4
            ),

        "rmse":
            round(
                float(rmse),
                4
            ),

        "mape":
            round(
                float(mape),
                2
            ),

        "display_accuracy":
            round(
                float(accuracy),
                2
            ),

        "latest_data_date":
            latest_data_date,

        "last_training":
            model_date.strftime(
                "%d %b %Y, %I:%M %p"
            ),

        "model_status":
            "Trained",

        "chart": {

            "labels":
                chart_labels,

            "actual":
                [
                    round(
                        float(value),
                        2
                    )
                    for value
                    in actual_display
                ],

            "predicted":
                [
                    round(
                        float(value),
                        2
                    )
                    for value
                    in predicted_display
                ],

            "error":
                [
                    round(
                        float(value),
                        2
                    )
                    for value
                    in errors_display
                ]
        }
    }


# =====================================================
# ALL COMPANY MODEL STATUS
# =====================================================

def get_all_model_status():

    result = []

    for symbol, company in COMPANIES.items():

        (
            model_path,
            scaler_path,
            metadata_path
        ) = get_model_paths(
            symbol
        )

        trained = (
            os.path.exists(model_path)
            and
            os.path.exists(scaler_path)
            and
            os.path.exists(metadata_path)
        )

        metadata = {}

        # -------------------------------------------------
        # LOAD METADATA
        # -------------------------------------------------

        if os.path.exists(
            metadata_path
        ):

            try:

                with open(
                    metadata_path,
                    "rb"
                ) as file:

                    metadata = pickle.load(
                        file
                    )

            except Exception:

                metadata = {}

        # -------------------------------------------------
        # LAST TRAINING
        # -------------------------------------------------

        last_training = "-"

        if os.path.exists(
            model_path
        ):

            timestamp = os.path.getmtime(
                model_path
            )

            last_training = pd.to_datetime(
                timestamp,
                unit="s"
            ).strftime(
                "%d %b %Y, %I:%M %p"
            )

        # -------------------------------------------------
        # STATUS
        # -------------------------------------------------

        result.append({

            "symbol":
                symbol,

            "company":
                company,

            "dataset":
                ALLOWED_COMPANIES_DataSet[
                    symbol
                ],

            "model_file":
                os.path.basename(
                    model_path
                ),

            "status":
                "Trained"
                if trained
                else "Not Trained",

            "data_points":
                metadata.get(
                    "data_points",
                    0
                ),

            "sequence_length":
                metadata.get(
                    "sequence_length",
                    60
                ),

            "epochs":
                metadata.get(
                    "epochs",
                    0
                ),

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

            "last_training":
                last_training
        })

    return result