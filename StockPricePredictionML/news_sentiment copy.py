# news_sentiment.py

import os
import requests
from datetime import datetime, timedelta, timezone

from transformers import pipeline

from .models import insert_news, get_news


# =========================================================
# COMPANY LIST
# =========================================================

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


# =========================================================
# ALPHA VANTAGE TICKERS
# IMPORTANT:
# Do NOT use .NS or .BSE here.
# =========================================================

ALPHA_TICKERS = {
    "RELIANCE.NS": "RELIANCE",
    "TCS.NS": "TCS",
    "INFY.NS": "INFY",
    "HDFCBANK.NS": "HDFCBANK",
    "ICICIBANK.NS": "ICICIBANK",
    "SBIN.NS": "SBIN",
    "ITC.NS": "ITC",
    "LT.NS": "LT",
    "BHARTIARTL.NS": "BHARTIARTL",
    "HINDUNILVR.NS": "HINDUNILVR"
}


# =========================================================
# API KEY
# =========================================================

ALPHA_VANTAGE_API_KEY = "1EVALI7Z50BXR2YW"


# =========================================================
# FINBERT
# =========================================================

print("Loading FinBERT model...")

finbert = pipeline(
    "sentiment-analysis",
    model="ProsusAI/finbert"
)

print("FinBERT loaded successfully.")


# =========================================================
# FINBERT SENTIMENT
# =========================================================

def get_finbert_sentiment(result):

    if not result:
        return "Neutral", 0.0

    label = str(
        result.get("label", "")
    ).lower()

    confidence = float(
        result.get("score", 0.0)
    )

    if label == "positive":
        return "Positive", confidence

    if label == "negative":
        return "Negative", -confidence

    return "Neutral", 0.0


# =========================================================
# DATE PARSER
# =========================================================

def parse_alpha_date(value):

    if not value:
        return None

    try:
        return datetime.strptime(
            value,
            "%Y%m%dT%H%M%S"
        )
    except Exception:

        try:
            return datetime.strptime(
                value[:19],
                "%Y-%m-%d %H:%M:%S"
            )

        except Exception:
            return None


# =========================================================
# FETCH NEWS FROM ALPHA VANTAGE
# =========================================================

def fetch_alpha_vantage_news(
    symbol,
    days=8
):

    if symbol not in ALPHA_TICKERS:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": "Invalid company symbol."
        }


    if not ALPHA_VANTAGE_API_KEY:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": "Alpha Vantage API key is not configured."
        }


    alpha_symbol = ALPHA_TICKERS[symbol]


    # -----------------------------------------------------
    # DATE RANGE
    # -----------------------------------------------------

    now = datetime.now(timezone.utc)

    start_date = (
        now - timedelta(days=days)
    )

    time_from = start_date.strftime(
        "%Y%m%dT%H%M"
    )


    # -----------------------------------------------------
    # ALPHA VANTAGE REQUEST
    # -----------------------------------------------------

    url = "https://www.alphavantage.co/query"

    params = {
        "function": "NEWS_SENTIMENT",
        "tickers": alpha_symbol,
        "time_from": time_from,
        "sort": "LATEST",
        "limit": 1000,
        "apikey": ALPHA_VANTAGE_API_KEY
    }


    try:

        response = requests.get(
            url,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

    except Exception as e:

        print(
            "Alpha Vantage error:",
            e
        )

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": str(e)
        }


    # -----------------------------------------------------
    # API ERROR
    # -----------------------------------------------------

    if "Error Message" in data:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": data["Error Message"]
        }


    if "Information" in data:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": data["Information"]
        }


    """
    feed = data.get(
        "feed",
        []
    )
    """
    print("\n====================================")
    print("ALPHA VANTAGE DEBUG")
    print("Django symbol :", symbol)
    print("Alpha ticker  :", alpha_symbol)
    print("HTTP status   :", response.status_code)
    print("Response keys :", list(data.keys()))

    if "feed" in data:
        print("News articles :", len(data["feed"]))
    else:
        print("NO FEED RETURNED")
        print("API RESPONSE  :", data)

    print("====================================\n")

    feed = data.get("feed", [])

    if not feed:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": "No financial news found for the selected company."
        }


    # -----------------------------------------------------
    # PREPARE ARTICLES
    # -----------------------------------------------------

    articles = []

    for item in feed:

        title = (
            item.get("title")
            or ""
        ).strip()

        summary = (
            item.get("summary")
            or ""
        ).strip()

        url_value = (
            item.get("url")
            or ""
        ).strip()

        source = (
            item.get("source")
            or ""
        ).strip()

        published_raw = (
            item.get("time_published")
            or ""
        )


        if not title:
            continue

        if not url_value:
            continue


        published_at = parse_alpha_date(
            published_raw
        )


        if published_at is None:

            published_at = (
                datetime.now()
            )


        # -------------------------------------------------
        # IMPORTANT
        #
        # FinBERT gets the headline first.
        # Summary is added only when available.
        # -------------------------------------------------

        if summary:

            text = (
                title
                + ". "
                + summary
            )

        else:

            text = title


        articles.append({

            "title": title,

            "summary": summary,

            "url": url_value,

            "source": source,

            "published_at": published_at,

            "text": text

        })


    if not articles:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": "No valid news articles found."
        }


    # -----------------------------------------------------
    # FINBERT - RUN ONLY ONCE
    # -----------------------------------------------------

    texts = [
        article["text"]
        for article in articles
    ]


    try:

        predictions = finbert(
            texts,
            truncation=True,
            max_length=512,
            batch_size=8
        )

    except Exception as e:

        print(
            "FinBERT error:",
            e
        )

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "inserted": 0,
            "skipped": 0,
            "graph": [],
            "news": [],
            "error": "FinBERT analysis failed: " + str(e)
        }


    # -----------------------------------------------------
    # INSERT RESULTS INTO DATABASE
    # -----------------------------------------------------

    inserted = 0
    skipped = 0


    for article, prediction in zip(
        articles,
        predictions
    ):

        sentiment, sentiment_score = (
            get_finbert_sentiment(
                prediction
            )
        )


        # -------------------------------------------------
        # DEBUG
        # -------------------------------------------------

        print(
            "\n--------------------------------"
        )

        print(
            "HEADLINE:",
            article["title"]
        )

        print(
            "RAW FINBERT:",
            prediction
        )

        print(
            "FINAL:",
            sentiment,
            sentiment_score
        )


        try:

            result = insert_news(

                symbol=symbol,

                title=article["title"],

                description=article["summary"],

                url=article["url"],

                source=article["source"],

                published_at=article["published_at"],

                sentiment=sentiment,

                sentiment_score=sentiment_score

            )


            if result:
                inserted += 1

            else:
                skipped += 1


        except Exception as e:

            print(
                "Insert news error:",
                e
            )

            skipped += 1


    # -----------------------------------------------------
    # GET STORED NEWS
    # -----------------------------------------------------

    stored_news = get_news(
        symbol,
        days
    )


    # -----------------------------------------------------
    # CALCULATE FINAL SENTIMENT
    # -----------------------------------------------------

    result = calculate_news_sentiment(
        stored_news
    )


    result["inserted"] = inserted
    result["skipped"] = skipped


    return result


# =========================================================
# CALCULATE OVERALL NEWS SENTIMENT
# =========================================================

def calculate_news_sentiment(
    news
):

    if not news:

        return {
            "sentiment": "Neutral",
            "score": 0.0,
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "news_count": 0,
            "graph": [],
            "news": []
        }


    positive = 0
    negative = 0
    neutral = 0

    total_score = 0.0


    # -----------------------------------------------------
    # DAILY DATA
    # -----------------------------------------------------

    daily_data = {}


    # -----------------------------------------------------
    # PROCESS STORED RESULTS
    #
    # IMPORTANT:
    # Do NOT run FinBERT again here.
    # -----------------------------------------------------

    for item in news:

        sentiment = (
            item.get("sentiment")
            or "Neutral"
        )

        sentiment_score = float(
            item.get(
                "sentiment_score",
                0
            )
            or 0
        )


        if sentiment == "Positive":

            positive += 1

        elif sentiment == "Negative":

            negative += 1

        else:

            neutral += 1


        total_score += sentiment_score


        # -------------------------------------------------
        # DATE
        # -------------------------------------------------

        published_at = item.get(
            "published_at"
        )


        if published_at:

            try:

                date_key = (
                    published_at.strftime(
                        "%Y-%m-%d"
                    )
                )

            except Exception:

                date_key = str(
                    published_at
                )[:10]

        else:

            date_key = "Unknown"


        if date_key not in daily_data:

            daily_data[date_key] = {
                "score": 0.0,
                "count": 0
            }


        daily_data[date_key]["score"] += (
            sentiment_score
        )

        daily_data[date_key]["count"] += 1


    # -----------------------------------------------------
    # OVERALL SCORE
    # -----------------------------------------------------

    news_count = len(news)


    if news_count > 0:

        average_score = (
            total_score
            / news_count
        )

    else:

        average_score = 0.0


    # -----------------------------------------------------
    # FINAL SENTIMENT
    # -----------------------------------------------------

    if average_score >= 0.05:

        final_sentiment = "Positive"

    elif average_score <= -0.05:

        final_sentiment = "Negative"

    else:

        final_sentiment = "Neutral"


    # -----------------------------------------------------
    # GRAPH
    # -----------------------------------------------------

    graph = []


    for date_key in sorted(
        daily_data.keys()
    ):

        data = daily_data[
            date_key
        ]


        daily_average = (
            data["score"]
            / data["count"]
        )


        graph.append({

            "date": date_key,

            "sentiment": round(
                daily_average,
                4
            )

        })


    # -----------------------------------------------------
    # FORMAT NEWS FOR HTML
    # -----------------------------------------------------

    formatted_news = []


    for item in news:

        score = float(
            item.get(
                "sentiment_score",
                0
            )
            or 0
        )


        formatted_news.append({

            "id": item.get(
                "id"
            ),

            "title": item.get(
                "title",
                ""
            ),

            "description": item.get(
                "description",
                ""
            ),

            "url": item.get(
                "url",
                ""
            ),

            "source": item.get(
                "source",
                ""
            ),

            "published_at": (
                str(
                    item.get(
                        "published_at",
                        ""
                    )
                )
            ),

            "sentiment": item.get(
                "sentiment",
                "Neutral"
            ),

            "sentiment_score": round(
                score,
                4
            )

        })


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
            news_count,

        "graph":
            graph,

        "news":
            formatted_news

    }


# =========================================================
# MAIN FUNCTION USED BY VIEWS
# =========================================================

def analyze_news(
    symbol
):

    return fetch_alpha_vantage_news(
        symbol,
        days=8
    )