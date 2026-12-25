 
# news_sentiment.py

import os
import requests

from datetime import datetime, timedelta, timezone

from transformers import pipeline

from .models import insert_news, get_news


# =========================================================
# COMPANY LIST
# KEEP THIS FORMAT
# views.py CAN CONTINUE USING COMPANIES[symbol]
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
# COMPANY SEARCH TERMS
#
# Used to remove generic market news.
#
# IMPORTANT:
# We do NOT send these directly as Marketaux symbols.
# They are used for company relevance checking.
# =========================================================

COMPANY_SEARCH_TERMS = {

    "RELIANCE.NS": [
        "reliance industries",
        "reliance industries limited",
        "reliance",
        "ril"
    ],

    "TCS.NS": [
        "tata consultancy services",
        "tcs"
    ],

    "INFY.NS": [
        "infosys",
        "infosys limited",
        "infy"
    ],

    "HDFCBANK.NS": [
        "hdfc bank",
        "hdfc bank limited",
        "hdfcbank"
    ],

    "ICICIBANK.NS": [
        "icici bank",
        "icici bank limited",
        "icicibank"
    ],

    "SBIN.NS": [
        "state bank of india",
        "sbi",
        "state bank"
    ],

    "ITC.NS": [
        "itc limited",
        "itc ltd",
        "itc"
    ],

    "LT.NS": [
        "larsen & toubro",
        "larsen and toubro",
        "l&t",
        "larsen",
        "toubro"
    ],

    "BHARTIARTL.NS": [
        "bharti airtel",
        "airtel",
        "bharti airtel limited"
    ],

    "HINDUNILVR.NS": [
        "hindustan unilever",
        "hindustan unilever limited",
        "hul"
    ]
}


# =========================================================
# MARKETAUX API
# =========================================================

MARKETAUX_API_TOKEN = "0rSYsuwgYNJdZeh0eHoVSa8mlgOpr7IFbtVFJ5cT"


MARKETAUX_BASE_URL = (
    "https://api.marketaux.com/v1"
)


# =========================================================
# FINBERT
#
# Lazy loading prevents FinBERT from being loaded until
# news analysis is actually requested.
# =========================================================

finbert = None


def get_finbert():

    global finbert

    if finbert is None:

        print(
            "\nLoading FinBERT model..."
        )

        finbert = pipeline(
            "sentiment-analysis",
            model="ProsusAI/finbert"
        )

        print(
            "FinBERT loaded successfully.\n"
        )

    return finbert


# =========================================================
# FINBERT SENTIMENT
# =========================================================

def get_finbert_sentiment(result):

    if not result:

        return "Neutral", 0.0


    label = str(
        result.get(
            "label",
            ""
        )
    ).lower()


    confidence = float(
        result.get(
            "score",
            0.0
        )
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
# EMPTY RESULT
# =========================================================

def empty_result(error=None):

    result = {

        "sentiment":
            "Neutral",

        "score":
            0.0,

        "positive":
            0,

        "negative":
            0,

        "neutral":
            0,

        "news_count":
            0,

        "inserted":
            0,

        "skipped":
            0,

        "graph":
            [],

        "news":
            []
    }


    if error:

        result["error"] = error


    return result


# =========================================================
# NORMALIZE TEXT
# =========================================================

def normalize_text(value):

    if not value:

        return ""


    return (
        str(value)
        .lower()
        .replace("’", "'")
        .replace("–", "-")
        .replace("—", "-")
    )


# =========================================================
# CHECK COMPANY RELEVANCE
#
# This is the IMPORTANT additional filter.
#
# A generic article such as:
#
# "Sensex falls 500 points"
#
# will be rejected if the selected company is not actually
# mentioned in the article.
# =========================================================

def is_company_relevant(
    article,
    symbol
):

    terms = COMPANY_SEARCH_TERMS.get(
        symbol,
        []
    )


    if not terms:

        return False


    title = normalize_text(
        article.get(
            "title",
            ""
        )
    )


    description = normalize_text(
        article.get(
            "description",
            ""
        )
    )


    snippet = normalize_text(
        article.get(
            "snippet",
            ""
        )
    )


    main_text = normalize_text(
        article.get(
            "main_text",
            ""
        )
    )


    combined_text = (
        title
        + " "
        + description
        + " "
        + snippet
        + " "
        + main_text
    )


    # -----------------------------------------------------
    # 1. Check Marketaux identified entities
    # -----------------------------------------------------

    entities = article.get(
        "entities",
        []
    )


    if isinstance(
        entities,
        list
    ):

        for entity in entities:

            entity_symbol = normalize_text(
                entity.get(
                    "symbol",
                    ""
                )
            )


            entity_name = normalize_text(
                entity.get(
                    "name",
                    ""
                )
            )


            # If the article's entity symbol/name matches
            # one of our company terms, accept it.

            for term in terms:

                normalized_term = normalize_text(
                    term
                )


                if (
                    entity_name
                    and (
                        normalized_term
                        in entity_name
                        or entity_name
                        in normalized_term
                    )
                ):

                    return True


                if (
                    entity_symbol
                    and normalized_term
                    == entity_symbol
                ):

                    return True


    # -----------------------------------------------------
    # 2. Check title
    # -----------------------------------------------------

    for term in terms:

        normalized_term = normalize_text(
            term
        )


        if (
            normalized_term
            in title
        ):

            return True


    # -----------------------------------------------------
    # 3. Check description / snippet / body
    # -----------------------------------------------------

    for term in terms:

        normalized_term = normalize_text(
            term
        )


        # For short/common terms such as "ITC", "SBI",
        # "TCS", avoid accepting a random substring.
        #
        # Word-boundary checking is handled separately.

        if len(
            normalized_term
        ) <= 4:

            words = combined_text.replace(
                ",",
                " "
            ).replace(
                ".",
                " "
            ).replace(
                "(",
                " "
            ).replace(
                ")",
                " "
            ).split()


            if normalized_term in words:

                return True

        else:

            if (
                normalized_term
                in combined_text
            ):

                return True


    return False


# =========================================================
# FIND COMPANY ENTITY IN MARKETAUX
# =========================================================

def find_marketaux_entity(
    symbol
):

    company_name = COMPANIES.get(
        symbol
    )


    if not company_name:

        return None


    url = (
        MARKETAUX_BASE_URL
        + "/entity/search"
    )


    params = {

        "search":
            company_name,

        "countries":
            "in",

        "types":
            "equity",

        "limit":
            50,

        "api_token":
            MARKETAUX_API_TOKEN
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
            "Marketaux entity search error:",
            e
        )

        return None


    if "error" in data:

        print(
            "Marketaux entity error:",
            data["error"]
        )

        return None


    entities = data.get(
        "data",
        []
    )


    if not entities:

        print(
            "No Marketaux entity found:",
            company_name
        )

        return None


    company_lower = normalize_text(
        company_name
    )


    # -----------------------------------------------------
    # EXACT NAME MATCH
    # -----------------------------------------------------

    for entity in entities:

        entity_name = normalize_text(
            entity.get(
                "name",
                ""
            )
        )


        entity_country = normalize_text(
            entity.get(
                "country",
                ""
            )
        )


        entity_type = normalize_text(
            entity.get(
                "type",
                ""
            )
        )


        if (
            entity_name
            == company_lower
            and (
                entity_country == "in"
                or not entity_country
            )
            and (
                entity_type == "equity"
                or not entity_type
            )
        ):

            return entity


    # -----------------------------------------------------
    # PARTIAL NAME MATCH
    # -----------------------------------------------------

    for entity in entities:

        entity_name = normalize_text(
            entity.get(
                "name",
                ""
            )
        )


        if (
            company_lower
            in entity_name
            or entity_name
            in company_lower
        ):

            return entity


    # -----------------------------------------------------
    # FIRST INDIAN EQUITY
    # -----------------------------------------------------

    for entity in entities:

        entity_country = normalize_text(
            entity.get(
                "country",
                ""
            )
        )


        entity_type = normalize_text(
            entity.get(
                "type",
                ""
            )
        )


        if (
            entity_country == "in"
            and entity_type == "equity"
        ):

            return entity


    return entities[0]


# =========================================================
# FETCH NEWS FROM MARKETAUX
# =========================================================

def fetch_marketaux_news(
    symbol,
    days=8
):

    # -----------------------------------------------------
    # VALIDATE SYMBOL
    # -----------------------------------------------------

    if symbol not in COMPANIES:

        return empty_result(
            "Invalid company symbol."
        )


    # -----------------------------------------------------
    # API TOKEN
    # -----------------------------------------------------

    if not MARKETAUX_API_TOKEN:

        return empty_result(
            "Marketaux API token is not configured."
        )


    company_name = COMPANIES[
        symbol
    ]


    # -----------------------------------------------------
    # FIND MARKET AUX ENTITY
    # -----------------------------------------------------

    entity = find_marketaux_entity(
        symbol
    )


    if not entity:

        return empty_result(
            "Company was not found in Marketaux."
        )


    marketaux_symbol = entity.get(
        "symbol"
    )


    marketaux_name = entity.get(
        "name",
        company_name
    )


    marketaux_exchange = entity.get(
        "exchange",
        ""
    )


    marketaux_country = entity.get(
        "country",
        ""
    )


    print(
        "\n===================================="
    )

    print(
        "MARKETAUX ENTITY"
    )

    print(
        "Django symbol      :",
        symbol
    )

    print(
        "Company             :",
        company_name
    )

    print(
        "Marketaux name      :",
        marketaux_name
    )

    print(
        "Marketaux symbol    :",
        marketaux_symbol
    )

    print(
        "Exchange            :",
        marketaux_exchange
    )

    print(
        "Country             :",
        marketaux_country
    )

    print(
        "====================================\n"
    )


    if not marketaux_symbol:

        return empty_result(
            "Marketaux entity has no symbol."
        )


    # -----------------------------------------------------
    # DATE RANGE
    # -----------------------------------------------------

    now = datetime.now(
        timezone.utc
    )


    start_date = (
        now
        - timedelta(
            days=days
        )
    )


    published_after = (
        start_date.strftime(
            "%Y-%m-%dT%H:%M:%S"
        )
    )


    # -----------------------------------------------------
    # MARKETAUX NEWS REQUEST
    #
    # symbols:
    #   Only articles where this entity was identified.
    #
    # countries=in:
    #   Indian exchange entities.
    #
    # must_have_entities=true:
    #   Article must contain an identified entity.
    #
    # filter_entities=true:
    #   Return relevant entity information.
    # -----------------------------------------------------

    url = (
        MARKETAUX_BASE_URL
        + "/news/all"
    )


    params = {

        "symbols":
            marketaux_symbol,

        "countries":
            "in",

        "entity_types":
            "equity",

        "filter_entities":
            "true",

        "must_have_entities":
            "true",

        "language":
            "en",

        "published_after":
            published_after,

        "sort":
            "entity_match_score",

        "sort_order":
            "desc",

        "limit":
            50,

        "api_token":
            MARKETAUX_API_TOKEN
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
            "Marketaux news error:",
            e
        )

        return empty_result(
            str(e)
        )


    # -----------------------------------------------------
    # DEBUG
    # -----------------------------------------------------

    print(
        "\n===================================="
    )

    print(
        "MARKETAUX NEWS DEBUG"
    )

    print(
        "Django symbol   :",
        symbol
    )

    print(
        "Company         :",
        company_name
    )

    print(
        "Marketaux symbol:",
        marketaux_symbol
    )

    print(
        "HTTP status     :",
        response.status_code
    )

    print(
        "Response keys   :",
        list(data.keys())
    )


    meta = data.get(
        "meta",
        {}
    )


    print(
        "Articles found  :",
        meta.get(
            "found",
            0
        )
    )


    print(
        "Articles returned:",
        meta.get(
            "returned",
            0
        )
    )


    print(
        "====================================\n"
    )


    # -----------------------------------------------------
    # API ERROR
    # -----------------------------------------------------

    if "error" in data:

        return empty_result(
            str(
                data["error"]
            )
        )


    # -----------------------------------------------------
    # GET NEWS
    # -----------------------------------------------------

    feed = data.get(
        "data",
        []
    )


    if not feed:

        return empty_result(

            "No financial news found for "
            + company_name
            + " in the last "
            + str(days)
            + " days."
        )


    # -----------------------------------------------------
    # COMPANY RELEVANCE FILTER
    # -----------------------------------------------------

    relevant_feed = []


    rejected_count = 0


    for item in feed:

        if is_company_relevant(
            item,
            symbol
        ):

            relevant_feed.append(
                item
            )

        else:

            rejected_count += 1


    print(
        "Company-relevant articles:",
        len(relevant_feed)
    )


    print(
        "Generic articles rejected:",
        rejected_count
    )


    # -----------------------------------------------------
    # NO COMPANY-SPECIFIC NEWS
    # -----------------------------------------------------

    if not relevant_feed:

        return empty_result(

            "Marketaux returned market news, "
            "but no sufficiently company-specific "
            "news was found for "
            + company_name
            + " in the last "
            + str(days)
            + " days."
        )


    # -----------------------------------------------------
    # PREPARE ARTICLES
    # -----------------------------------------------------

    articles = []


    for item in relevant_feed:

        title = (
            item.get(
                "title"
            )
            or ""
        ).strip()


        description = (
            item.get(
                "description"
            )
            or ""
        ).strip()


        snippet = (
            item.get(
                "snippet"
            )
            or ""
        ).strip()


        main_text = (
            item.get(
                "main_text"
            )
            or ""
        ).strip()


        url_value = (
            item.get(
                "url"
            )
            or ""
        ).strip()


        source = (
            item.get(
                "source"
            )
            or ""
        ).strip()


        published_raw = (
            item.get(
                "published_at"
            )
            or ""
        )


        if not title:

            continue


        if not url_value:

            continue


        # -------------------------------------------------
        # DATE
        # -------------------------------------------------

        published_at = None


        if published_raw:

            try:

                published_at = (
                    datetime.fromisoformat(
                        published_raw
                        .replace(
                            "Z",
                            "+00:00"
                        )
                    )
                )

            except Exception:

                published_at = None


        if published_at is None:

            published_at = (
                datetime.now()
            )


        # -------------------------------------------------
        # SUMMARY
        # -------------------------------------------------

        summary = description


        if not summary:

            summary = snippet


        # -------------------------------------------------
        # FINBERT INPUT
        #
        # Title + description.
        # Main body is added only if description is empty.
        # -------------------------------------------------

        if summary:

            text = (
                title
                + ". "
                + summary
            )

        elif main_text:

            text = (
                title
                + ". "
                + main_text
            )

        else:

            text = title


        articles.append({

            "title":
                title,

            "summary":
                summary,

            "url":
                url_value,

            "source":
                source,

            "published_at":
                published_at,

            "text":
                text
        })


    # -----------------------------------------------------
    # NO VALID ARTICLES
    # -----------------------------------------------------

    if not articles:

        return empty_result(
            "No valid company news articles found."
        )


    # -----------------------------------------------------
    # REMOVE DUPLICATE URLs
    # -----------------------------------------------------

    unique_articles = []

    seen_urls = set()


    for article in articles:

        article_url = article[
            "url"
        ]


        if article_url in seen_urls:

            continue


        seen_urls.add(
            article_url
        )


        unique_articles.append(
            article
        )


    articles = unique_articles


    # -----------------------------------------------------
    # FINBERT
    # RUN ONLY ONCE
    # -----------------------------------------------------

    model = get_finbert()


    texts = [

        article["text"]

        for article in articles

    ]


    try:

        predictions = model(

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

        return empty_result(

            "FinBERT analysis failed: "
            + str(e)
        )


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
            "SOURCE:",
            article["source"]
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


        # -------------------------------------------------
        # INSERT / UPDATE MYSQL
        # -------------------------------------------------

        try:

            result = insert_news(

                symbol=symbol,

                title=article[
                    "title"
                ],

                description=article[
                    "summary"
                ],

                url=article[
                    "url"
                ],

                source=article[
                    "source"
                ],

                published_at=article[
                    "published_at"
                ],

                sentiment=sentiment,

                sentiment_score=(
                    sentiment_score
                )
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

    result = (
        calculate_news_sentiment(
            stored_news
        )
    )


    result[
        "inserted"
    ] = inserted


    result[
        "skipped"
    ] = skipped


    return result


# =========================================================
# CALCULATE OVERALL NEWS SENTIMENT
# =========================================================

def calculate_news_sentiment(
    news
):

    if not news:

        return {

            "sentiment":
                "Neutral",

            "score":
                0.0,

            "positive":
                0,

            "negative":
                0,

            "neutral":
                0,

            "news_count":
                0,

            "graph":
                [],

            "news":
                []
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
    # PROCESS STORED NEWS
    #
    # FinBERT is NOT run again here.
    # -----------------------------------------------------

    for item in news:

        sentiment = (
            item.get(
                "sentiment"
            )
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


        total_score += (
            sentiment_score
        )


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

            daily_data[
                date_key
            ] = {

                "score":
                    0.0,

                "count":
                    0
            }


        daily_data[
            date_key
        ][
            "score"
        ] += sentiment_score


        daily_data[
            date_key
        ][
            "count"
        ] += 1


    # -----------------------------------------------------
    # OVERALL SCORE
    # -----------------------------------------------------

    news_count = len(
        news
    )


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


        if data["count"] == 0:

            continue


        daily_average = (

            data["score"]

            / data["count"]

        )


        graph.append({

            "date":
                date_key,

            "sentiment":
                round(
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

            "id":
                item.get(
                    "id"
                ),

            "title":
                item.get(
                    "title",
                    ""
                ),

            "description":
                item.get(
                    "description",
                    ""
                ),

            "url":
                item.get(
                    "url",
                    ""
                ),

            "source":
                item.get(
                    "source",
                    ""
                ),

            "published_at":
                str(
                    item.get(
                        "published_at",
                        ""
                    )
                ),

            "sentiment":
                item.get(
                    "sentiment",
                    "Neutral"
                ),

            "sentiment_score":
                round(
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

    return fetch_marketaux_news(

        symbol,

        days=8
    )
 