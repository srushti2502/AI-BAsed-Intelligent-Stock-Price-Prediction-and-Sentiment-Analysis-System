import os
import requests

from datetime import datetime, timedelta, timezone

from transformers import pipeline

from .models import (
    insert_news,
    get_news
)


# =========================================================
# ALPHA VANTAGE
# =========================================================

ALPHA_VANTAGE_API_KEY = "1EVALI7Z50BXR2YW"

ALPHA_VANTAGE_URL = (
    "https://www.alphavantage.co/query"
)


# =========================================================
# COMPANY MAPPING
# =========================================================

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


# =========================================================
# ALPHA VANTAGE TICKER MAPPING
# =========================================================
#
# IMPORTANT:
# Keep .NS for yfinance/LSTM.
# Alpha Vantage NEWS_SENTIMENT uses bare ticker names.
#
# =========================================================

ALPHA_TICKERS = {

    "RELIANCE.NS":
        "RELIANCE",

    "TCS.NS":
        "TCS",

    "INFY.NS":
        "INFY",

    "HDFCBANK.NS":
        "HDFCBANK",

    "ICICIBANK.NS":
        "ICICIBANK",

    "SBIN.NS":
        "SBIN",

    "ITC.NS":
        "ITC",

    "LT.NS":
        "LT",

    "BHARTIARTL.NS":
        "BHARTIARTL",

    "HINDUNILVR.NS":
        "HINDUNILVR"
}


# =========================================================
# LOAD FINBERT ONLY ONCE
# =========================================================

print("Loading FinBERT model...")

finbert = pipeline(
    "sentiment-analysis",
    model="ProsusAI/finbert"
)

print("FinBERT loaded successfully.")


# =========================================================
# PARSE ALPHA VANTAGE DATE
# =========================================================

def parse_published_date(value):

    if not value:
        return None

    formats = [
        "%Y%m%dT%H%M%S",
        "%Y%m%dT%H%M"
    ]

    for date_format in formats:

        try:

            return datetime.strptime(
                value,
                date_format
            )

        except ValueError:
            continue

    return None


# =========================================================
# CONVERT FINBERT RESULT
# =========================================================

def get_finbert_sentiment(result):

    label = str(
        result.get("label", "neutral")
    ).lower()

    confidence = float(
        result.get("score", 0)
    )

    if label == "positive":

        return (
            "Positive",
            confidence
        )

    if label == "negative":

        return (
            "Negative",
            -confidence
        )

    return (
        "Neutral",
        0.0
    )


# =========================================================
# FETCH NEWS FROM ALPHA VANTAGE
# =========================================================

def fetch_alpha_vantage_news(
    symbol,
    days=8
):

    # -----------------------------------------------------
    # VALIDATE COMPANY
    # -----------------------------------------------------

    if symbol not in COMPANIES:

        return {
            "success": False,
            "message": "Invalid company."
        }


    # -----------------------------------------------------
    # CHECK API KEY
    # -----------------------------------------------------

    if not ALPHA_VANTAGE_API_KEY:

        return {
            "success": False,
            "message": (
                "Alpha Vantage API key is not configured. "
                "Set ALPHA_VANTAGE_API_KEY environment variable."
            )
        }


    # -----------------------------------------------------
    # GET ALPHA VANTAGE SYMBOL
    # -----------------------------------------------------

    alpha_symbol = ALPHA_TICKERS.get(
        symbol
    )

    if not alpha_symbol:

        return {
            "success": False,
            "message": (
                "Alpha Vantage ticker not configured."
            )
        }


    # -----------------------------------------------------
    # DATE RANGE
    # -----------------------------------------------------

    now = datetime.now(
        timezone.utc
    )

    start_time = (
        now -
        timedelta(
            days=days
        )
    )


    time_from = start_time.strftime(
        "%Y%m%dT%H%M"
    )

    time_to = now.strftime(
        "%Y%m%dT%H%M"
    )


    # -----------------------------------------------------
    # API PARAMETERS
    # -----------------------------------------------------

    params = {

        "function":
            "NEWS_SENTIMENT",

        "tickers":
            alpha_symbol,

        "time_from":
            time_from,

        "time_to":
            time_to,

        "sort":
            "LATEST",

        "limit":
            1000,

        "apikey":
            ALPHA_VANTAGE_API_KEY
    }


    # -----------------------------------------------------
    # CALL ALPHA VANTAGE
    # -----------------------------------------------------

    try:

        response = requests.get(
            ALPHA_VANTAGE_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

    except requests.RequestException as e:

        print(
            "Alpha Vantage request error:",
            e
        )

        return {
            "success": False,
            "message": (
                "Unable to connect to Alpha Vantage."
            )
        }


    # -----------------------------------------------------
    # API ERROR
    # -----------------------------------------------------

    if "Error Message" in data:

        return {
            "success": False,
            "message": data["Error Message"]
        }


    if "Information" in data:

        return {
            "success": False,
            "message": data["Information"]
        }


    # -----------------------------------------------------
    # GET FEED
    # -----------------------------------------------------

    feed = data.get(
        "feed",
        []
    )


    # =====================================================
    # PREPARE ARTICLES
    # =====================================================

    article_items = []
    article_texts = []


    for item in feed:

        title = (
            item.get("title")
            or "Untitled"
        )

        summary = (
            item.get("summary")
            or ""
        )

        url = (
            item.get("url")
            or ""
        )

        source = (
            item.get("source")
            or ""
        )

        published_raw = (
            item.get(
                "time_published"
            )
        )

        published_at = (
            parse_published_date(
                published_raw
            )
        )


        # -------------------------------------------------
        # SKIP INVALID ARTICLES
        # -------------------------------------------------

        if not url:
            continue

        if published_at is None:
            continue


        # -------------------------------------------------
        # TEXT SENT TO FINBERT
        # -------------------------------------------------

        text = (
            title
            + ". "
            + summary
        ).strip()


        if not text:
            continue


        article_items.append({

            "title":
                title,

            "summary":
                summary,

            "url":
                url,

            "source":
                source,

            "published_at":
                published_at
        })


        article_texts.append(
            text
        )


    # =====================================================
    # FINBERT ANALYSIS
    # =====================================================
    #
    # IMPORTANT:
    # FinBERT runs ONLY ONCE here.
    #
    # =====================================================

    sentiment_results = []


    if article_texts:

        try:

            sentiment_results = finbert(
                article_texts,
                batch_size=8,
                truncation=True
            )

        except Exception as e:

            print(
                "FinBERT error:",
                e
            )

            return {
                "success": False,
                "message": (
                    "FinBERT sentiment analysis failed."
                )
            }


    # =====================================================
    # STORE NEWS
    # =====================================================

    inserted = 0
    skipped = 0


    for item, result in zip(
        article_items,
        sentiment_results
    ):

        sentiment, sentiment_score = (
            get_finbert_sentiment(
                result
            )
        )


        # -------------------------------------------------
        # SAVE INDIVIDUAL SENTIMENT
        # -------------------------------------------------

        success = insert_news(

            symbol=symbol,

            title=item[
                "title"
            ],

            description=item[
                "summary"
            ],

            url=item[
                "url"
            ],

            source=item[
                "source"
            ],

            published_at=item[
                "published_at"
            ],

            sentiment=sentiment,

            sentiment_score=sentiment_score
        )


        if success:

            inserted += 1

        else:

            skipped += 1


    # =====================================================
    # GET STORED NEWS
    # =====================================================

    stored_news = get_news(
        symbol,
        days
    )


    # =====================================================
    # CALCULATE SUMMARY
    # =====================================================

    analysis = calculate_news_sentiment(
        stored_news
    )


    # =====================================================
    # RETURN
    # =====================================================

    return {

        "success":
            True,

        "symbol":
            symbol,

        "company_name":
            COMPANIES[symbol],

        "days":
            days,

        "api_ticker":
            alpha_symbol,

        "fetched":
            len(feed),

        "inserted":
            inserted,

        "skipped":
            skipped,

        "news":
            stored_news,

        "analysis":
            analysis
    }


# =========================================================
# CALCULATE STORED NEWS SENTIMENT
# =========================================================
#
# IMPORTANT:
# This function DOES NOT run FinBERT.
#
# It uses the sentiment already stored in database.
#
# =========================================================

def calculate_news_sentiment(news):

    if not news:

        return {

            "sentiment":
                "Neutral",

            "score":
                0,

            "positive":
                0,

            "negative":
                0,

            "neutral":
                0,

            "news_count":
                0,

            "graph":
                []
        }


    positive = 0
    negative = 0
    neutral = 0

    scores = []

    daily_data = {}


    # =====================================================
    # PROCESS STORED NEWS
    # =====================================================

    for item in news:

        # -------------------------------------------------
        # GET STORED SENTIMENT
        # -------------------------------------------------

        sentiment = (
            item.get(
                "sentiment"
            )
            or "Neutral"
        )


        sentiment = (
            str(sentiment)
            .strip()
            .capitalize()
        )


        # -------------------------------------------------
        # GET STORED SCORE
        # -------------------------------------------------

        try:

            score = float(
                item.get(
                    "sentiment_score"
                )
                or 0
            )

        except (
            TypeError,
            ValueError
        ):

            score = 0.0


        # -------------------------------------------------
        # NORMALIZE SENTIMENT
        # -------------------------------------------------

        if sentiment not in (
            "Positive",
            "Negative",
            "Neutral"
        ):

            sentiment = "Neutral"


        # -------------------------------------------------
        # COUNTS
        # -------------------------------------------------

        if sentiment == "Positive":

            positive += 1

        elif sentiment == "Negative":

            negative += 1

        else:

            neutral += 1


        scores.append(
            score
        )


        # =================================================
        # DAILY GRAPH
        # =================================================

        published_at = (
            item.get(
                "published_at"
            )
        )


        if not published_at:
            continue


        # -------------------------------------------------
        # DATE CONVERSION
        # -------------------------------------------------

        if isinstance(
            published_at,
            str
        ):

            try:

                published_at = (
                    datetime.fromisoformat(
                        published_at
                    )
                )

            except ValueError:

                continue


        date_string = (
            published_at.strftime(
                "%Y-%m-%d"
            )
        )


        if date_string not in daily_data:

            daily_data[
                date_string
            ] = {

                "scores":
                    [],

                "positive":
                    0,

                "negative":
                    0,

                "neutral":
                    0
            }


        daily_data[
            date_string
        ][
            "scores"
        ].append(
            score
        )


        if sentiment == "Positive":

            daily_data[
                date_string
            ][
                "positive"
            ] += 1


        elif sentiment == "Negative":

            daily_data[
                date_string
            ][
                "negative"
            ] += 1


        else:

            daily_data[
                date_string
            ][
                "neutral"
            ] += 1


    # =====================================================
    # OVERALL SCORE
    # =====================================================

    if scores:

        average_score = (
            sum(scores)
            /
            len(scores)
        )

    else:

        average_score = 0.0


    # =====================================================
    # OVERALL SENTIMENT
    # =====================================================

    if average_score >= 0.05:

        final_sentiment = (
            "Positive"
        )

    elif average_score <= -0.05:

        final_sentiment = (
            "Negative"
        )

    else:

        final_sentiment = (
            "Neutral"
        )


    # =====================================================
    # GRAPH
    # =====================================================

    graph = []


    for date_string in sorted(
        daily_data.keys()
    ):

        daily = daily_data[
            date_string
        ]


        if daily["scores"]:

            daily_score = (
                sum(
                    daily["scores"]
                )
                /
                len(
                    daily["scores"]
                )
            )

        else:

            daily_score = 0.0


        graph.append({

            "date":
                date_string,

            "sentiment":
                round(
                    daily_score,
                    4
                ),

            "positive":
                daily["positive"],

            "negative":
                daily["negative"],

            "neutral":
                daily["neutral"]
        })


    # =====================================================
    # RETURN
    # =====================================================

    return {

        "sentiment":
            final_sentiment,

        "score":
            round(
                average_score,
                4
            ),

        "positive":
            positive,

        "negative":
            negative,

        "neutral":
            neutral,

        "news_count":
            len(news),

        "graph":
            graph
    }