from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .lstm_evaluation import (
    COMPANIES,
    evaluate_model,
    get_all_model_status
)


# =====================================================
# ADMIN LSTM DASHBOARD
# =====================================================

def admin_lstm_evaluation(request):

    # IMPORTANT:
    # Change "adminid" if your admin login
    # uses another session variable.

    admin_id = request.session.get(
        "userid"
    )


    if not admin_id:

        return render(
            request,
            "login.html"
        )


    return render(
        request,
        "admin_lstm_evaluation.html",
        {
            "companies":
                COMPANIES
        }
    )


# =====================================================
# LSTM EVALUATION API
# =====================================================

@require_GET
def admin_lstm_data(request):

    admin_id = request.session.get(
        "userid"
    )


    if not admin_id:

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Admin login required."
            },
            status=401
        )


    symbol = request.GET.get(
        "company",
        "TCS.NS"
    )


    try:

        result = evaluate_model(
            symbol
        )


        return JsonResponse(
            result
        )


    except Exception as e:

        print(
            "Admin LSTM evaluation error:",
            e
        )


        return JsonResponse(
            {
                "success": False,
                "message":
                    str(e)
            },
            status=500
        )


# =====================================================
# ALL MODEL STATUS API
# =====================================================

@require_GET
def admin_lstm_status(request):

    admin_id = request.session.get(
        "userid"
    )


    if not admin_id:

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Admin login required."
            },
            status=401
        )


    try:

        models = get_all_model_status()


        return JsonResponse(
            {
                "success": True,
                "models": models
            }
        )


    except Exception as e:

        print(
            "Admin LSTM status error:",
            e
        )


        return JsonResponse(
            {
                "success": False,
                "message":
                    str(e)
            },
            status=500
        )