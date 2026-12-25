# recommendation.py


# =========================================================
# STOCK RECOMMENDATION
# =========================================================
def get_recommendation(current_price, predicted_price, sentiment, has_holding):

    if current_price <= 0:
        return {
            "recommendation": "DON'T PURCHASE" if not has_holding else "HOLD",
            "reason": "Current stock price is not available."
        }

    price_change = ((predicted_price - current_price) / current_price) * 100

    # Determine price outlook
    if price_change >= 0.5:
        price_positive = True
    elif price_change <= -0.5:
        price_positive = False
    else:
        price_positive = None

    # User does not own the stock
    if not has_holding:

        if price_positive is True and sentiment == "Positive":
            recommendation = "PURCHASE"
            reason = "The predicted price is positive and financial news sentiment is positive."

        else:
            recommendation = "DON'T PURCHASE"
            reason = "The prediction and/or financial news does not provide enough positive signals for purchase."

    # User already owns the stock
    else:

        if price_positive is False and sentiment == "Negative":
            recommendation = "SELL"
            reason = "The predicted price is declining and financial news sentiment is negative."

        else:
            recommendation = "HOLD"
            reason = "The stock is already in your holdings and the signals do not strongly indicate selling."

    return {
        "recommendation": recommendation,
        "price_change": round(price_change, 2),
        "sentiment": sentiment,
        "has_holding": has_holding,
        "reason": reason
    }
def get_recommendation1(
    current_price,
    predicted_price,
    sentiment,
    quantity
):

    # -----------------------------------------------------
    # PRICE CHANGE
    # -----------------------------------------------------

    if current_price <= 0:

        return {
            "recommendation": "HOLD",
            "score": 0,
            "price_change": 0,
            "sentiment": sentiment,
            "reason":
                "Current stock price is not available."
        }


    price_change = (
        (
            predicted_price
            - current_price
        )
        / current_price
    ) * 100


    # -----------------------------------------------------
    # SCORE
    # -----------------------------------------------------

    score = 0


    # =====================================================
    # LSTM PRICE PREDICTION
    # =====================================================

    if price_change >= 2:

        score += 2

    elif price_change >= 0.5:

        score += 1

    elif price_change <= -2:

        score -= 2

    elif price_change <= -0.5:

        score -= 1


    # =====================================================
    # FINBERT NEWS SENTIMENT
    # =====================================================

    if sentiment == "Positive":

        score += 2

    elif sentiment == "Negative":

        score -= 2


    # =====================================================
    # RECOMMENDATION
    # =====================================================

    # -----------------------------------------------------
    # USER ALREADY OWNS STOCK
    # -----------------------------------------------------

    if quantity > 0:

        if score <= -2:

            recommendation = "SELL"

        elif score >= 2:

            recommendation = "HOLD"

        else:

            recommendation = "HOLD"


    # -----------------------------------------------------
    # USER DOES NOT OWN STOCK
    # -----------------------------------------------------

    else:

        if score >= 3:

            recommendation = "BUY"

        else:

            recommendation = "HOLD"


    # =====================================================
    # PRICE REASON
    # =====================================================

    if price_change > 0:

        price_reason = (
            "LSTM predicts an increase of "
            f"{price_change:.2f}%."
        )

    elif price_change < 0:

        price_reason = (
            "LSTM predicts a decrease of "
            f"{abs(price_change):.2f}%."
        )

    else:

        price_reason = (
            "LSTM predicts almost no price change."
        )


    # =====================================================
    # SENTIMENT REASON
    # =====================================================

    sentiment_reason = (
        "Financial news sentiment is "
        + sentiment
        + "."
    )


    # =====================================================
    # HOLDING REASON
    # =====================================================

    if quantity > 0:

        holding_reason = (
            f"You currently hold {quantity} share(s)."
        )

    else:

        holding_reason = (
            "You currently do not hold this stock."
        )


    # =====================================================
    # FINAL REASON
    # =====================================================

    reason = (
        price_reason
        + " "
        + sentiment_reason
        + " "
        + holding_reason
    )


    return {

        "recommendation":
            recommendation,

        "score":
            score,

        "price_change":
            round(
                price_change,
                2
            ),

        "sentiment":
            sentiment,

        "reason":
            reason
    }