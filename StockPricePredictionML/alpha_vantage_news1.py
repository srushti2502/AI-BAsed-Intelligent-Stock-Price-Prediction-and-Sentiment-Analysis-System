import requests

from datetime import datetime, timedelta, timezone

 

from .models import (
    insert_news,
    get_news
)


# =========================================================
# ALPHA VANTAGE API KEY
# =========================================================

ALPHA_VANTAGE_API_KEY = "1EVALI7Z50BXR2YW"


# =========================================================
# ALPHA VANTAGE URL
# =========================================================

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
'''
ALPHA_TICKERS = {

    "RELIANCE.NS":
        "RELIANCE.BSE",

    "TCS.NS":
        "TCS.BSE",

    "INFY.NS":
        "INFY.BSE",

    "HDFCBANK.NS":
        "HDFCBANK.BSE",

    "ICICIBANK.NS":
        "ICICIBANK.BSE",

    "SBIN.NS":
        "SBIN.BSE",

    "ITC.NS":
        "ITC.BSE",

    "LT.NS":
        "LT.BSE",

    "BHARTIARTL.NS":
        "BHARTIARTL.BSE",

    "HINDUNILVR.NS":
        "HINDUNILVR.BSE"
}

'''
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
# VADER
# =========================================================

 


# =========================================================
# SENTIMENT LABEL
# =========================================================

 
# =========================================================
# PARSE ALPHA VANTAGE DATE
# =========================================================

def parse_published_date(
    value
):

    if not value:

        return None

    try:

        # Example:
        # 20260929T143000

        return datetime.strptime(
            value,
            "%Y%m%dT%H%M%S"
        )

    except ValueError:

        try:

            return datetime.strptime(
                value,
                "%Y%m%dT%H%M"
            )

        except ValueError:

            return None


# =========================================================
# FETCH NEWS FROM ALPHA VANTAGE
# =========================================================

def fetch_alpha_vantage_news(
    symbol,
    days=8
):

    if symbol not in COMPANIES:

        return {
            "success": False,
            "message": "Invalid company."
        }


    alpha_symbol = (
        ALPHA_TICKERS.get(
            symbol
        )
    )


    if not alpha_symbol:

        return {
            "success": False,
            "message":
                "Alpha Vantage ticker not configured."
        }


    # -----------------------------------------------------
    # DATE RANGE
    # -----------------------------------------------------

    now = datetime.now(
        timezone.utc
    )

    start_time = (
        now
        - timedelta(
            days=days
        )
    )


    time_from = (
        start_time.strftime(
            "%Y%m%dT%H%M"
        )
    )


    time_to = (
        now.strftime(
            "%Y%m%dT%H%M"
        )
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

            "message":
                "Unable to connect to Alpha Vantage."
        }


    # -----------------------------------------------------
    # API ERROR
    # -----------------------------------------------------

    if "Error Message" in data:

        return {

            "success": False,

            "message":
                data["Error Message"]
        }


    if "Information" in data:

        return {

            "success": False,

            "message":
                data["Information"]
        }


    # -----------------------------------------------------
    # GET FEED
    # -----------------------------------------------------

    feed = data.get(
        "feed",
        []
    )


    inserted = 0
    skipped = 0


    # -----------------------------------------------------
    # STORE NEWS
    # -----------------------------------------------------

    for item in feed:

        title = (
            item.get(
                "title"
            )
            or "Untitled"
        )


        summary = (
            item.get(
                "summary"
            )
            or ""
        )


        url = (
            item.get(
                "url"
            )
            or ""
        )


        source = (
            item.get(
                "source"
            )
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


        if not url:

            continue


        if published_at is None:

            continue


        # -------------------------------------------------
        # VADER
        # -------------------------------------------------

        text = (
            title
            + " "
            + summary
        )


        vader_result = (
            analyzer.polarity_scores(
                text
            )
        )


        sentiment_score = (
            vader_result[
                "compound"
            ]
        )


        sentiment = (
            get_sentiment(
                sentiment_score
            )
        )


        # -------------------------------------------------
        # INSERT
        # -------------------------------------------------

        success = insert_news(

            symbol=symbol,

            title=title,

            description=summary,

            url=url,

            source=source,

            published_at=published_at,

            sentiment=sentiment,

            sentiment_score=
                sentiment_score
        )


        if success:

            inserted += 1

        else:

            skipped += 1


    # -----------------------------------------------------
    # GET STORED NEWS
    # -----------------------------------------------------

    stored_news = get_news(

        symbol,

        days
    )


    # -----------------------------------------------------
    # ANALYSIS
    # -----------------------------------------------------

    analysis = (
        calculate_news_sentiment(
            stored_news
        )
    )


    return {

        "success": True,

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
# CALCULATE SENTIMENT
# =========================================================
from transformers import pipeline


finbert = pipeline(
    "sentiment-analysis",
    model="ProsusAI/finbert"
)
def calculate_news_sentiment(
    news
):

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
    # PREPARE NEWS
    # =====================================================

    texts = []
    valid_items = []


    for item in news:

        title = (
            item.get(
                "title"
            )
            or ""
        )

        description = (
            item.get(
                "description"
            )
            or ""
        )


        text = (
            title
            + ". "
            + description
        ).strip()


        if not text:

            continue


        texts.append(
            text
        )

        valid_items.append(
            item
        )


    if not texts:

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


    # =====================================================
    # FINBERT SENTIMENT ANALYSIS
    # =====================================================

    try:

        results = finbert(
            texts,
            batch_size=8,
            truncation=True
        )

    except Exception as e:

        print(
            "FinBERT error:",
            e
        )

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
                len(news),

            "graph":
                []
        }


    # =====================================================
    # PROCESS FINBERT RESULTS
    # =====================================================

    for item, result in zip(
        valid_items,
        results
    ):

        label = (
            result["label"]
            .lower()
        )

        confidence = float(
            result["score"]
        )


        # =================================================
        # CONVERT FINBERT RESULT
        # =================================================

        if label == "positive":

            sentiment = "Positive"

            score = confidence

            positive += 1


        elif label == "negative":

            sentiment = "Negative"

            score = -confidence

            negative += 1


        else:

            sentiment = "Neutral"

            score = 0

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


        date_string = (
            published_at.strftime(
                "%Y-%m-%d"
            )
        )


        if date_string not in daily_data:

            daily_data[
                date_string
            ] = {

                "scores": [],

                "positive": 0,

                "negative": 0,

                "neutral": 0
            }


        daily_data[
            date_string
        ]["scores"].append(
            score
        )


        if sentiment == "Positive":

            daily_data[
                date_string
            ]["positive"] += 1


        elif sentiment == "Negative":

            daily_data[
                date_string
            ]["negative"] += 1


        else:

            daily_data[
                date_string
            ]["neutral"] += 1


    # =====================================================
    # AVERAGE SCORE
    # =====================================================

    if scores:

        average_score = (
            sum(scores)
            /
            len(scores)
        )

    else:

        average_score = 0


    # =====================================================
    # FINAL SENTIMENT
    # =====================================================

    if average_score >= 0.05:

        final_sentiment = "Positive"

    elif average_score <= -0.05:

        final_sentiment = "Negative"

    else:

        final_sentiment = "Neutral"


    # =====================================================
    # GRAPH DATA
    # =====================================================

    graph = []


    for date_string in sorted(
        daily_data.keys()
    ):

        item = daily_data[
            date_string
        ]


        if item["scores"]:

            daily_score = (
                sum(
                    item["scores"]
                )
                /
                len(
                    item["scores"]
                )
            )

        else:

            daily_score = 0


        graph.append({

            "date":
                date_string,

            "sentiment":
                round(
                    daily_score,
                    4
                ),

            "positive":
                item[
                    "positive"
                ],

            "negative":
                item[
                    "negative"
                ],

            "neutral":
                item[
                    "neutral"
                ]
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
            len(valid_items),

        "graph":
            graph
    }
def calculate_news_sentiment_Vadar(
    news
):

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
    # PROCESS ARTICLES
    # =====================================================

    for item in news:

        sentiment = (
            item.get(
                "sentiment"
            )
            or "Neutral"
        )


        score = float(
            item.get(
                "sentiment_score",
                0
            )
            or 0
        )


        published_at = (
            item.get(
                "published_at"
            )
        )


        # -------------------------------------------------
        # TOTAL COUNTS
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


        # -------------------------------------------------
        # DAILY GRAPH
        # -------------------------------------------------

        if published_at:

            date_string = (
                published_at.strftime(
                    "%Y-%m-%d"
                )
            )

        else:

            continue


        if date_string not in daily_data:

            daily_data[
                date_string
            ] = {

                "scores": [],

                "positive": 0,

                "negative": 0,

                "neutral": 0
            }


        daily_data[
            date_string
        ]["scores"].append(
            score
        )


        if sentiment == "Positive":

            daily_data[
                date_string
            ]["positive"] += 1

        elif sentiment == "Negative":

            daily_data[
                date_string
            ]["negative"] += 1

        else:

            daily_data[
                date_string
            ]["neutral"] += 1


    # =====================================================
    # AVERAGE SCORE
    # =====================================================

    if scores:

        average_score = (
            sum(scores)
            / len(scores)
        )

    else:

        average_score = 0


    final_sentiment = (
        get_sentiment(
            average_score
        )
    )


    # =====================================================
    # GRAPH DATA
    # =====================================================

    graph = []


    for date_string in sorted(
        daily_data.keys()
    ):

        item = daily_data[
            date_string
        ]


        if item["scores"]:

            daily_score = (
                sum(
                    item["scores"]
                )
                /
                len(
                    item["scores"]
                )
            )

        else:

            daily_score = 0


        graph.append({

            "date":
                date_string,

            "sentiment":
                round(
                    daily_score,
                    4
                ),

            "positive":
                item[
                    "positive"
                ],

            "negative":
                item[
                    "negative"
                ],

            "neutral":
                item[
                    "neutral"
                ]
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