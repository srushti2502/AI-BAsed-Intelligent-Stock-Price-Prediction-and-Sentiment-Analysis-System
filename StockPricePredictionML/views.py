from django.http import HttpResponse
from  django.shortcuts import render
from . import models
from django.conf import settings
from django.http import JsonResponse 
import os
import random
import mysql.connector as mycon
from datetime import date
from datetime import datetime
from django.utils.timezone import now
from .lstm_prediction import COMPANIES
from .recommendation import (
    get_recommendation
)
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import (
    add_holding,
    get_user_holdings,
    get_holding_by_id,
    delete_holding
)
from .news_sentiment import (
    analyze_news
)
from django import template
 
def index(request):
    data= models.getStates()
    models.create_tables()
    return render(request, "index.html",{"list":data})
def news_analysis1(request):
    return render(request, "news_analysis.html")
def sendotp1(request):
    if request.method == 'POST':
        userid=request.POST.get("userid")  
        email=request.POST.get("email")  
        val=models.login1(userid,email) 
        if val=='success':
            otp=str(random.randint(1111,9999))
            print("otp="+otp)
            request.session['otp']=otp
            sendMail.sendotp(otp,email)
            return render(request, "otpverification2.html",{"userid":userid,"email":email})
        else:
            return render(request, "Success.html",{"mess":"Authentication Failed!!"})
def forgot(request): 
    return render(request, "passwordRecovery.html")
    
 
def user(request):
    userid= request.session['userid']  
    #data= models.getPredictionsHistory(userid)
    #dash=models.getUserDash(userid)
    return render(request, "user.html" )
 
def getusers_report(request):
    data= models.getUsers() 
    return render(request, "users_report.html",{"list":data}) 
def admin(request): 
    data= models.getUsers()
    #dash=models.getAdminDash() 
    return render(request, "admin.html",{"list":data,"dash":dash}) 
 
    return render(request, "Companies.html",{"list":data}) 
def changePassReg(request):
    return render(request, "ChangePass.html")
def changePass(request):
    if request.method == 'POST':
        userid=request.POST.get("userid")  
        pass1=request.POST.get("pass").strip()  
        oldpass=request.POST.get("oldpass").strip()  
        val=models.checkpass(userid,oldpass)
        if(len(val)>0):
            models.updatePass(userid,pass1) 
            return render(request, "Success1.html",{"mess":"Password Changed Successfully..!!","link":"/user"})
        else:        
            return render(request, "Success1.html",{"mess":"Authentication Failed!! Try again!!","link":"/user"})
 
def logout(request):
    data= models.getStates()
    try:
        del request.session["user"]          
    except:
        print("")
    return render(request, "index.html",{"list":data})
    
 
def otpverification1(request):
    if request.method == 'POST':
        userid=request.POST.get("userid")  
        email=request.POST.get("email")  
        seckey=request.POST.get("seckey")  
        otp=request.POST.get("otp")  
        otp1=request.session['otp']
        pass1=str(random.randint(1111,9999))
        if otp==otp1:
            models.updatePass(userid,pass1)
            sendMail.sendotp1(pass1,email)
            return render(request, "Success.html",{"mess":"Password Sent on Email Successully..."}) 
        else:
            return render(request, "Success.html",{"mess":"OTP Authentication Failed!!"})
             
                
        
def sendotp(request):
    if request.method == 'POST':
        docid=request.POST.get("docid")  
        docpath=request.POST.get("docpath")  
        seckey=request.POST.get("seckey")  
        emailid= request.session['emailid']
        otp=str(random.randint(1111,9999))
        request.session['otp']=otp
        sendMail.sendotp(otp,emailid)
        today = date.today()
        dt= today.strftime("%d/%m/%Y")
        models.insertUsageLog(request.session["userid"],'email',dt)
        return render(request, "otpauth.html",{"docid":docid,"docpath":docpath,"seckey":seckey})
 
    
def Cities(request):
    data= models.getCities(request.GET.get("state"))    
    return render(request, "cities.html",{"list":data})
 


def login(request):

    if request.method != "POST":
        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request method."
            },
            status=405
        )

    # Get login details
    userid = request.POST.get("userid", "").strip()
    pass1 = request.POST.get("pass", "")

    # Validate User ID
    if not userid:
        return JsonResponse(
            {
                "success": False,
                "message": "Please enter your User ID."
            },
            status=400
        )

    # Validate Password
    if not pass1:
        return JsonResponse(
            {
                "success": False,
                "message": "Please enter your password."
            },
            status=400
        )

    # Check login details
    try:
        val = models.login(userid, pass1)

    except Exception as e:
        print("Login error:", e)

        return JsonResponse(
            {
                "success": False,
                "message": "Unable to process login. Please try again."
            },
            status=500
        )

    # Authentication failed
    if not val or len(val) == 0:
        return JsonResponse(
            {
                "success": False,
                "message": "Invalid User ID or Password."
            },
            status=401
        )

    # Get logged-in user's record
    user = val[0]

    # Create session
    request.session["user"] = {
        "userid": user[0],
        "utype": user[4],
        "username": user[2]
    }

    request.session["userid"] = user[0]
    request.session["username"] = user[2]
    request.session["emailid"] = user[5]
    request.session["utype"] = user[4]
    # Admin
    if user[4] == "admin":

        return JsonResponse(
            {
                "success": True,
                "message": "Admin login successful!",
                "redirect_url": "/admin/"
            }
        )

    # Normal user
    elif user[4] == "user":

        try:
            details = models.getUserDetails(userid)

            if details and len(details) > 0:
                request.session["photo"] = details[0][10]
            else:
                request.session["photo"] = ""

        except Exception as e:
            print("User details error:", e)
            request.session["photo"] = ""

        return JsonResponse(
            {
                "success": True,
                "message": "Login successful!",
                "redirect_url": "/user/"
            }
        )

    # Unknown user type
    else:

        request.session.flush()

        return JsonResponse(
            {
                "success": False,
                "message": "Invalid user type. Please contact the administrator."
            },
            status=403
        )
 

def login12(request):
    if request.method == 'POST':
        userid=request.POST.get("userid") 
        pass1=request.POST.get("pass") 
        val=models.login(userid,pass1)
        if(len(val)>0): 
            request.session["user"]={"userid":val[0][0],"utype":val[0][4],"username":val[0][2]}    
            request.session["userid"]=val[0][0] 
            request.session["username"]=val[0][1]
            request.session["emailid"]=val[0][5]  
            if val[0][4]=="admin":
                data= models.getUsers()
                #dash=models.getAdminDash() 
                return render(request, "admin.html",{"list":data})              
            elif val[0][4]=="user":
                details=models.getUserDetails(userid)
                request.session["photo"]=details[0][10] 
                 
               # data= models.getPredictionsHistory(userid)
                return render(request, "user.html" )
                       
            
            else:
                return render(request, "Success.html",{"mess":"Authentication Failed!!"}) 
        else:
            return render(request, "Success.html",{"mess":"Authentication Failed!!"}) 
def registeruser(request):
    if request.method == 'POST':
        userid = request.POST.get("userid")
        usernm = request.POST.get("name")
        pswd = request.POST.get("pass")
        emailid = request.POST.get("email")
        mobileno = request.POST.get("mobile")
        gender = request.POST.get("gender")
        addr = request.POST.get("address")
        state = request.POST.get("state")
        cities = request.POST.get("cities")  # may be dynamically loaded
        dob = request.POST.get("dob")
        prof = request.POST.get("prof")  # profession field

        print("UserID:", userid)
        print("Username:", usernm)
        print("Password:", pswd)
        print("Email:", emailid)
        print("Mobile:", mobileno)
        print("Gender:", gender)
        print("Address:", addr)
        print("State:", state)
        print("City:", cities)
        print("DOB:", dob)
        print("Profession:", prof)

        try:
            # Call your custom insert function (adapt parameters as needed)
            models.insertUser(
                userid=userid,
                password=pswd,
                username=usernm,
                address=addr,
                mobile=mobileno,
                email=emailid,
                gender=gender,
                dob=dob,
                state=state,
                city=cities,
                profession=prof
            )

            return JsonResponse({ "success": True, "message": "Your registration was successful!" })

        except Exception as e:
            print("Registration error:", e)
            return JsonResponse({ "success": False, "message": "Registration failed! Try with another User ID." })

    # If not POST, just reload the page (or you could redirect to home)
    return render(request, "/home/")            
def registeruser1(request):
    if request.method == 'POST':
        userid=request.POST.get("userid")   
        usernm=request.POST.get("usernm")
        pswd=request.POST.get("pswd")
        emailid=request.POST.get("emailid")
        mobileno=request.POST.get("mobileno")
        gender=request.POST.get("gender")
        pincode=request.POST.get("pincode")
        addr=request.POST.get("addr")
        state=request.POST.get("state")
        cities=request.POST.get("cities")
        dob=request.POST.get("dob")
        bloodGroup=request.POST.get("bloodGroup")
        print(userid)
        print(usernm)
        print(pswd)
        print(emailid)
        try:
            #photo=models.handle_uploaded_file2(request.FILES['file'],userid)
            models.insertUser(userid,pswd,usernm,addr,pincode,mobileno,emailid,gender,dob,state,cities,photo,bloodGroup)
            return render(request, "Success.html",{"mess":"Your Registration Done Successfully..."})
        except:
            return render(request, "Success.html",{"mess":"Registration Failed!!Try With another userid"})
def admin(request): 
    data= models.getUsers()
    #dash=models.getAdminDash() 
    return render(request, "admin.html",{"list":data}) 
def logout(request):
    data= models.getStates()
    try:
        del request.session["user"]          
    except:
        print("")
    today_minus_10 = date.today().replace(year=date.today().year - 10).isoformat() 
    return render(request, "index.html",{"list":data,"today_minus_10":today_minus_10})
def changePass(request):
    if request.method == 'POST':
        userid=request.POST.get("userid")  
        pass1=request.POST.get("pass").strip()  
        oldpass=request.POST.get("oldpass").strip()  
        val=models.checkpass(userid,oldpass)
        if(len(val)>0):
            models.updatePass(userid,pass1) 
            return render(request, "Success1.html",{"mess":"Password Changed Successfully..!!","link":"/user"})
        else:        
            return render(request, "Success1.html",{"mess":"Authentication Failed!! Try again!!","link":"/user"})

import json

from django.http import JsonResponse
from django.shortcuts import render


def prediction3(request):

    if request.method == "GET":

        return render(
            request,
            "prediction.html"
        )


    if request.method != "POST":

        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request method."
            },
            status=405
        )


    try:

        data = json.loads(
            request.body
        )

        company = data.get(
            "company",
            ""
        ).strip()

        days = int(
            data.get(
                "days",
                5
            )
        )


        if not company:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Please select a company."
                },
                status=400
            )


        allowed_companies = {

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


        if company not in allowed_companies:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid company selected."
                },
                status=400
            )


        if days not in [1, 3, 5, 7, 10]:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid prediction period."
                },
                status=400
            )


        # ====================================
        # CALL YOUR LSTM FUNCTION HERE
        # ====================================

        result = predict_stock_lstm(
            company,
            days
        )


        return JsonResponse({

            "success": True,

            "company_name":
                allowed_companies[company],

            "symbol":
                company,

            "actual_price":
                result["actual_price"],

            "predicted_price":
                result["predicted_price"],

            "change_percent":
                result["change_percent"],

            "trend":
                result["trend"],

            "model":
                "LSTM",

            "data_points":
                result.get(
                    "data_points",
                    "-"
                ),

            "prediction_days":
                days,

            "analysis":
                result["analysis"],

            "forecast":
                result["forecast"]

        })


    except Exception as e:

        print(
            "Prediction Error:",
            str(e)
        )

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Prediction failed: " +
                    str(e)
            },
            status=500
        )
 
import json

from django.http import JsonResponse
from django.shortcuts import render

from .lstm_prediction import predict_stock_lstm


ALLOWED_COMPANIES = {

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

def prediction_old(request):

    # -------------------------------------------------
    # OPEN PREDICTION PAGE
    # -------------------------------------------------

    if request.method == "GET":

        return render(
            request,
            "users.html"
        )

    # -------------------------------------------------
    # ONLY POST ALLOWED FOR PREDICTION
    # -------------------------------------------------

    if request.method != "POST":

        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request method."
            },
            status=405
        )

    try:

        # ---------------------------------------------
        # READ JSON FROM JAVASCRIPT
        # ---------------------------------------------

        data = json.loads(
            request.body
        )

        company = data.get(
            "company",
            ""
        ).strip()

        days = data.get(
            "days",
            5
        )

        # ---------------------------------------------
        # VALIDATE COMPANY
        # ---------------------------------------------

        if not company:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Please select a company."
                },
                status=400
            )

        if company not in ALLOWED_COMPANIES:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid company selected."
                },
                status=400
            )

        # ---------------------------------------------
        # VALIDATE DAYS
        # ---------------------------------------------

        try:

            days = int(days)

        except (
            TypeError,
            ValueError
        ):

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid prediction period."
                },
                status=400
            )

        if days not in [
            1,
            3,
            5,
            7,
            10
        ]:

            return JsonResponse(
                {
                    "success": False,
                    "message":
                        "Prediction period must be "
                        "1, 3, 5, 7 or 10 days."
                },
                status=400
            )

        company_name = ALLOWED_COMPANIES[
            company
        ]
        dataset=ALLOWED_COMPANIES_DataSet[
            company
        ]

        print()
        print("------------------------------------")
        print("STOCK PREDICTION")
        print("Company :", company_name)
        print("Symbol  :", company)
        print("Days    :", days)
        print("dataset  :",dataset)
        print("------------------------------------")
        
        # ---------------------------------------------
        # CALL REAL LSTM MODEL
        # ---------------------------------------------
        print("******************company*****************")
        print(company)
        result = predict_stock_lstm(
            company,
            days
        )

        # ---------------------------------------------
        # CHECK RESULT
        # ---------------------------------------------

        if not result:

            return JsonResponse(
                {
                    "success": False,
                    "message":
                        "LSTM model did not return "
                        "a prediction."
                },
                status=500
            )

        # ---------------------------------------------
        # SEND RESULT TO JAVASCRIPT
        # ---------------------------------------------

        return JsonResponse(
            {
                "success": True,

                "company_name":
                    company_name,

                "symbol":
                    company,

                "actual_price":
                    result["actual_price"],

                "predicted_price":
                    result["predicted_price"],

                "change_percent":
                    result["change_percent"],

                "trend":
                    result["trend"],

                "model":
                    "LSTM Deep Learning",

                "data_points":
                    result["data_points"],

                "prediction_days":
                    days,

                "analysis":
                    result["analysis"],

                "forecast":
                    result["forecast"],

                "mae":
                    result.get(
                        "mae",
                        0
                    ),

                "rmse":
                    result.get(
                        "rmse",
                        0
                    ),

                "chart":
                    result["chart"]
            }
        )

    except json.JSONDecodeError:

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Invalid JSON request."
            },
            status=400
        )

    except FileNotFoundError as e:

        print(
            "Dataset Error:",
            str(e)
        )

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Dataset for the selected "
                    "company was not found."
            },
            status=404
        )

    except Exception as e:

        print(
            "Prediction Error:",
            str(e)
        )

        return JsonResponse(
            {
                "success": False,
                "message":
                    "Prediction failed: " +
                    str(e)
            },
            status=500
        )


 
import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

 

from .lstm_prediction import (
    predict_stock_lstm,
    COMPANIES
)

from .news_sentiment import (
    analyze_news
)

from .recommendation import (
    get_recommendation
)


@require_POST
def prediction111(request):

    try:

        # =========================================
        # USER ID
        # =========================================

        userid = request.session.get(
            "userid"
        )

        if not userid:

            return JsonResponse({

                "success": False,

                "message":
                    "Please login first."

            }, status=401)

        # =========================================
        # GET DATA
        # =========================================

        data = json.loads(
            request.body
        )

        symbol = data.get(
            "company"
        )

        days = int(
            data.get(
                "days",
                5
            )
        )

        # =========================================
        # CHECK COMPANY
        # =========================================

        if symbol not in COMPANIES:

            return JsonResponse({

                "success": False,

                "message":
                    "Invalid company."

            }, status=400)

        # =========================================
        # LSTM
        # =========================================

        result = predict_stock_lstm(
            symbol,
            days
        )

        current_price = float(
            result["actual_price"]
        )

        predicted_price = float(
            result["predicted_price"]
        )

        # =========================================
        # NEWS
        # =========================================

        news = analyze_news(
            symbol
        )

        sentiment = news[
            "sentiment"
        ]

        # =========================================
        # USER HOLDING
        # =========================================

        holding = models.get_user_holding(
            userid,
            symbol
        )

        quantity = 0

        investment = 0

        if holding:

            quantity = (
                holding["quantity"]
                or 0
            )

            investment = (
                holding["investment"]
                or 0
            )

        quantity = int(
            quantity
        )

        investment = float(
            investment
        )

        # =========================================
        # AVERAGE PURCHASE PRICE
        # =========================================

        average_price = (
            models.get_average_purchase_price(
                userid,
                symbol
            )
        )

        # =========================================
        # CURRENT VALUE
        # =========================================

        current_value = (
            quantity
            * current_price
        )

        profit_loss = (
            current_value
            - investment
        )

        if investment > 0:

            profit_loss_percent = (
                profit_loss
                / investment
            ) * 100

        else:

            profit_loss_percent = 0

        # =========================================
        # RECOMMENDATION
        # =========================================
        """
        recommendation = (
            get_recommendation(

                current_price,

                predicted_price,

                sentiment,

                quantity

            )
        )
        """

        # =========================================
        # FINAL RESPONSE
        # =========================================

        return JsonResponse({

            "success":
                True,

            "company_name":
                result[
                    "company_name"
                ],

            "symbol":
                symbol,

            "actual_price":
                current_price,

            "predicted_price":
                predicted_price,

            "change_percent":
                result[
                    "change_percent"
                ],

            "trend":
                result[
                    "trend"
                ],

            "model":
                "LSTM",

            "data_points":
                result[
                    "data_points"
                ],

            "prediction_days":
                days,

            "analysis":
                result[
                    "analysis"
                ],

            "forecast":
                result[
                    "forecast"
                ],

            "chart":
                result[
                    "chart"
                ],

            # =============================
            # NEWS
            # =============================
            
            "news": {
            """            
                "sentiment":
                    news[
                        "sentiment"
                    ],

                "score":
                    news[
                        "score"
                    ],

                "positive":
                    news[
                        "positive"
                    ],

                "negative":
                    news[
                        "negative"
                    ],

                "neutral":
                    news[
                        "neutral"
                    ],

                "count":
                    news[
                        "news_count"
                    ]
            """
            },
            
            # =============================
            # HOLDING
            # =============================
             
            "holding": {
            """
                "quantity":
                    quantity,

                "average_price":
                    round(
                        average_price,
                        2
                    ),

                "investment":
                    round(
                        investment,
                        2
                    ),

                "current_value":
                    round(
                        current_value,
                        2
                    ),

                "profit_loss":
                    round(
                        profit_loss,
                        2
                    ),

                "profit_loss_percent":
                    round(
                        profit_loss_percent,
                        2
                    )
            """
            },

            # =============================
            # RECOMMENDATION
            # =============================

            "recommendation":
            """
                recommendation[
                    "recommendation"
                ],

            "recommendation_score":

                recommendation[
                    "score"
                ],

            "recommendation_reason":

                recommendation[
                    "reason"
                ]
            """
        })

    except Exception as e:

        print(
            "Prediction error:",
            e
        )

        return JsonResponse({

            "success":
                False,

            "message":
                str(e)

        }, status=500)
 
 
@require_POST
def add_holding(request):

    try:

        userid = request.session.get(
            "userid"
        )

        if not userid:

            return JsonResponse({

                "success":
                    False,

                "message":
                    "Please login first."

            }, status=401)

        data = json.loads(
            request.body
        )

        symbol = data.get(
            "symbol"
        )

        quantity = int(
            data.get(
                "quantity",
                0
            )
        )

        purchase_price = float(
            data.get(
                "purchase_price",
                0
            )
        )

        purchase_date = data.get(
            "purchase_date"
        )

        if symbol not in COMPANIES:

            return JsonResponse({

                "success":
                    False,

                "message":
                    "Invalid company."

            })

        if quantity <= 0:

            return JsonResponse({

                "success":
                    False,

                "message":
                    "Enter valid quantity."

            })

        if purchase_price <= 0:

            return JsonResponse({

                "success":
                    False,

                "message":
                    "Enter valid purchase price."

            })

        success = models.add_holding(

            userid,

            COMPANIES[symbol],

            symbol,

            quantity,

            purchase_price,

            purchase_date

        )

        if success:

            return JsonResponse({

                "success":
                    True,

                "message":
                    "Stock added successfully."

            })

        return JsonResponse({

            "success":
                False,

            "message":
                "Could not save stock."

        })

    except Exception as e:

        return JsonResponse({

            "success":
                False,

            "message":
                str(e)

        }, status=500)
 
 

def reports(request):

    userid = request.session.get("userid")

    if not userid:

        return render(
            request,
            "login.html"
        )

    return render(
        request,
        "reports.html"
    )
 




# =========================================================
# NEWS ANALYSIS
# =========================================================

from .news_sentiment import (
    analyze_news,
    COMPANIES
) 
def news_analysis(request):

    try:

        # -------------------------------------------------
        # LOGIN CHECK
        # -------------------------------------------------

        userid = request.session.get(
            "userid"
        )


        if not userid:

            return JsonResponse({

                "success": False,

                "message":
                    "Please login first."

            }, status=401)


        # -------------------------------------------------
        # COMPANY
        # -------------------------------------------------

        symbol = request.GET.get(
            "company"
        )


        if symbol not in COMPANIES:

            return JsonResponse({

                "success": False,

                "message":
                    "Invalid company."

            }, status=400)


        # -------------------------------------------------
        # NEWS ANALYSIS
        # -------------------------------------------------

        result = analyze_news(
            symbol
        )
        print("________________Result________")
        print(result)

        if "error" in result:

            return JsonResponse({

                "success": False,

                "message":
                    result["error"]

            }, status=500)


        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------

        return JsonResponse({

            "success": True,

            "company":
                symbol,

            "company_name":
                COMPANIES[symbol],

            "days":
                8,

            "sentiment":
                result["sentiment"],

            "score":
                result["score"],

            "positive":
                result["positive"],

            "negative":
                result["negative"],

            "neutral":
                result["neutral"],

            "news_count":
                result["news_count"],

            "inserted":
                result["inserted"],

            "skipped":
                result["skipped"],

            "graph":
                result["graph"],

            "news":
                result["news"]

        })


    except Exception as e:

        print(
            "News analysis error:",
            e
        )


        return JsonResponse({

            "success": False,

            "message":
                str(e)

        }, status=500)

from .lstm_training import (
    ALLOWED_COMPANIES_DataSet,
    train_lstm
)


def admin_training(request):

    companies = []

    for symbol, dataset_name in ALLOWED_COMPANIES_DataSet.items():

        companies.append({

            "symbol": symbol,

            "dataset": dataset_name,

            "file": dataset_name + ".csv"
        })

    return render(
        request,
        "admin_training.html",
        {
            "companies": companies
        }
    )


@require_POST
def train_company(request):

    try:

        symbol = request.POST.get(
            "company"
        )

        if not symbol:

            return JsonResponse({

                "success": False,

                "message":
                    "Company is required."

            }, status=400)

        if symbol not in ALLOWED_COMPANIES_DataSet:

            return JsonResponse({

                "success": False,

                "message":
                    "Invalid company."

            }, status=400)

        result = train_lstm(
            symbol
        )

        return JsonResponse(
            result
        )

    except Exception as e:

        print(
            "Training error:",
            e
        )

        return JsonResponse({

            "success": False,

            "message": str(e)

        }, status=500)


from .market_prediction import (
    get_market_prediction
)


def market_prediction(request):

    try:

        data = get_market_prediction()

        return render(
            request,
            "market_prediction.html",
            {
                "market": data,

                "chart_json":
                    json.dumps(
                        data["chart"]
                    )
            }
        )

    except Exception as e:

        print(
            "Market prediction error:",
            e
        )

        return render(
            request,
            "market_prediction.html",
            {
                "market": {
                    "results": [],
                    "errors": [],
                    "summary": {
                        "total": 0,
                        "bullish": 0,
                        "bearish": 0,
                        "neutral": 0,
                        "average_today": 0,
                        "average_tomorrow": 0,
                        "market_trend":
                            "Unavailable"
                    }
                },

                "chart_json":
                    "{}",

                "error":
                    str(e)
            }
        )

# ============================================================
# STOCK PREDICTION
# ============================================================

def prediction_correct(request):

    # ========================================================
    # OPEN PAGE
    # ========================================================

    if request.method == "GET":

        return render(
            request,
            "user.html"
        )


    # ========================================================
    # ONLY POST
    # ========================================================

    if request.method != "POST":

        return JsonResponse(

            {
                "success": False,

                "message":
                    "Invalid request method."
            },

            status=405
        )


    try:

        # ====================================================
        # READ JSON
        # ====================================================

        data = json.loads(
            request.body
        )


        company = data.get(
            "company",
            ""
        ).strip()


        days = data.get(
            "days",
            5
        )


        # ====================================================
        # VALIDATE COMPANY
        # ====================================================

        if not company:

            return JsonResponse(

                {
                    "success": False,

                    "message":
                        "Please select a company."
                },

                status=400
            )


        if company not in COMPANIES:

            return JsonResponse(

                {
                    "success": False,

                    "message":
                        "Invalid company selected."
                },

                status=400
            )


        # ====================================================
        # VALIDATE DAYS
        # ====================================================

        try:

            days = int(days)

        except (
            TypeError,
            ValueError
        ):

            return JsonResponse(

                {
                    "success": False,

                    "message":
                        "Invalid prediction period."
                },

                status=400
            )


        if days not in [
            1,
            3,
            5,
            7,
            10
        ]:

            return JsonResponse(

                {
                    "success": False,

                    "message":
                        "Prediction period must be "
                        "1, 3, 5, 7 or 10 days."
                },

                status=400
            )


        # ====================================================
        # DISPLAY
        # ====================================================

        company_name = COMPANIES[
            company
        ]


        print()
        print(
            "===================================="
        )

        print(
            "STOCK PRICE PREDICTION"
        )

        print(
            "Company :",
            company_name
        )

        print(
            "Symbol  :",
            company
        )

        print(
            "Days    :",
            days
        )

        print(
            "===================================="
        )


        # ====================================================
        # CALL SAVED LSTM MODEL
        # ====================================================

        result = predict_stock_lstm(

            company,

            days
        )


        if not result:

            return JsonResponse(

                {
                    "success": False,

                    "message":
                        "LSTM model did not return "
                        "a prediction."
                },

                status=500
            )


        # ====================================================
        # RESPONSE
        # ====================================================

        return JsonResponse(

            {

                "success": True,


                "company_name":
                    result["company_name"],


                "symbol":
                    result["symbol"],


                "actual_price":
                    result["actual_price"],


                "predicted_price":
                    result["predicted_price"],


                "change_percent":
                    result["change_percent"],


                "trend":
                    result["trend"],


                "model":
                    "LSTM Deep Learning",


                "data_points":
                    result["data_points"],


                "prediction_days":
                    result["prediction_days"],


                "latest_market_date":
                    result[
                        "latest_market_date"
                    ],


                "prediction_start_date":
                    result[
                        "prediction_start_date"
                    ],


                "analysis":
                    result["analysis"],


                "forecast":
                    result["forecast"],


                "mae":
                    result.get(
                        "mae",
                        0
                    ),


                "rmse":
                    result.get(
                        "rmse",
                        0
                    ),


                "chart":
                    result["chart"]
            }
        )


    # ========================================================
    # INVALID JSON
    # ========================================================

    except json.JSONDecodeError:

        return JsonResponse(

            {
                "success": False,

                "message":
                    "Invalid JSON request."
            },

            status=400
        )


    # ========================================================
    # MODEL / DATA ERROR
    # ========================================================

    except FileNotFoundError as e:

        print(
            "Model Error:",
            str(e)
        )


        return JsonResponse(

            {
                "success": False,

                "message":
                    str(e)
            },

            status=404
        )


    # ========================================================
    # OTHER ERROR
    # ========================================================

    except Exception as e:

        print(
            "Prediction Error:",
            str(e)
        )


        return JsonResponse(

            {
                "success": False,

                "message":
                    "Prediction failed: " +
                    str(e)
            },

            status=500
        )
def prediction(request):

    # =========================================================
    # GET REQUEST
    # =========================================================

    if request.method == "GET":

        return render(
            request,
            "user.html"
        )


    # =========================================================
    # ONLY POST ALLOWED
    # =========================================================

    if request.method != "POST":

        return JsonResponse(
            {
                "success": False,
                "message": "Invalid request method."
            },
            status=405
        )


    try:

        # =====================================================
        # 1. READ JSON REQUEST
        # =====================================================

        data = json.loads(
            request.body
        )

        company = data.get(
            "company",
            ""
        ).strip()

        days = data.get(
            "days",
            5
        )


        # =====================================================
        # 2. VALIDATE COMPANY
        # =====================================================

        if not company:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Please select a company."
                },
                status=400
            )


        if company not in COMPANIES:

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid company selected."
                },
                status=400
            )


        # =====================================================
        # 3. VALIDATE PREDICTION DAYS
        # =====================================================

        try:

            days = int(days)

        except (TypeError, ValueError):

            return JsonResponse(
                {
                    "success": False,
                    "message": "Invalid prediction period."
                },
                status=400
            )


        if days not in [1, 3, 5, 7, 10]:

            return JsonResponse(
                {
                    "success": False,
                    "message": (
                        "Prediction period must be "
                        "1, 3, 5, 7 or 10 days."
                    )
                },
                status=400
            )


        # =====================================================
        # 4. COMPANY INFORMATION
        # =====================================================

        company_name = COMPANIES[
            company
        ]


        print("----------------------------------------")
        print("Prediction Request")
        print("Company:", company_name)
        print("Symbol:", company)
        print("Days:", days)
        print("----------------------------------------")


        # =====================================================
        # 5. LSTM STOCK PREDICTION
        # =====================================================

        result = predict_stock_lstm(
            company,
            days
        )


        if not result:

            return JsonResponse(
                {
                    "success": False,
                    "message": (
                        "Unable to generate "
                        "stock prediction."
                    )
                },
                status=500
            )


        # =====================================================
        # 6. FINANCIAL NEWS SENTIMENT
        # =====================================================

        sentiment = "Neutral"
        sentiment_score = 0
        news_count = 0


        try:

            sentiment_result = analyze_news(
                company
            )


            if sentiment_result:

                sentiment = sentiment_result.get(
                    "sentiment",
                    "Neutral"
                )


                sentiment_score = float(
                    sentiment_result.get(
                        "score",
                        0
                    )
                )


                # If analyze_news() returns news_count
                news_count = int(
                    sentiment_result.get(
                        "news_count",
                        0
                    )
                )


        except Exception as news_error:

            print(
                "News Sentiment Error:",
                news_error
            )

            sentiment = "Neutral"
            sentiment_score = 0
            news_count = 0


        # =====================================================
        # 7. USER LOGIN / HOLDING CHECK
        # =====================================================

        userid = request.session.get(
            "userid"
        )


        has_holding = False
        holding = None


        if userid:

            try:

                holding = models.get_user_holding_comp(
                    userid,
                    company
                )


                if holding:

                    has_holding = True

                else:

                    has_holding = False


            except Exception as holding_error:

                print(
                    "Holding Check Error:",
                    holding_error
                )

                has_holding = False
                holding = None


        # =====================================================
        # 8. HOLDING INFORMATION
        # =====================================================

        holding_quantity = 0
        average_purchase_price = 0
        total_investment = 0
        current_holding_value = 0
        profit_loss = 0
        profit_loss_percent = 0


        if userid and has_holding:

            try:

                holding_summary = (
                    models.get_holding_summary(
                        userid,
                        company
                    )
                )


                holding_quantity = float(
                    holding_summary.get(
                        "quantity",
                        0
                    )
                )


                average_purchase_price = float(
                    holding_summary.get(
                        "average_purchase_price",
                        0
                    )
                )


                total_investment = float(
                    holding_summary.get(
                        "total_investment",
                        0
                    )
                )


            except Exception as holding_summary_error:

                print(
                    "Holding Summary Error:",
                    holding_summary_error
                )

                holding_quantity = 0
                average_purchase_price = 0
                total_investment = 0


        # =====================================================
        # 9. CURRENT PRICE
        # =====================================================

        actual_price = float(
            result.get(
                "actual_price",
                0
            )
        )


        predicted_price = float(
            result.get(
                "predicted_price",
                0
            )
        )


        # =====================================================
        # 10. PRICE CHANGE
        # =====================================================

        if actual_price > 0:

            price_change = (
                (
                    predicted_price -
                    actual_price
                )
                / actual_price
            ) * 100

        else:

            price_change = 0


        # =====================================================
        # 11. HOLDING VALUE
        # =====================================================

        if holding_quantity > 0:

            current_holding_value = (
                holding_quantity *
                actual_price
            )


            profit_loss = (
                current_holding_value -
                total_investment
            )


            if total_investment > 0:

                profit_loss_percent = (
                    profit_loss /
                    total_investment
                ) * 100

            else:

                profit_loss_percent = 0

        else:

            current_holding_value = 0
            profit_loss = 0
            profit_loss_percent = 0


        # =====================================================
        # 12. RECOMMENDATION SCORE
        #
        # 60% LSTM price movement
        # 40% FinBERT sentiment
        # =====================================================

        price_signal = max(
            -100,
            min(
                100,
                price_change
            )
        )


        sentiment_signal = (
            sentiment_score * 100
        )


        recommendation_score = (
            (price_signal * 0.60) +
            (sentiment_signal * 0.40)
        )


        recommendation_score = round(
            recommendation_score,
            2
        )


        # =====================================================
        # 13. INVESTMENT RECOMMENDATION
        #
        # NO HOLDING
        # Positive signals -> PURCHASE
        # Otherwise -> DON'T PURCHASE
        #
        # HAS HOLDING
        # Negative signals -> SELL
        # Otherwise -> HOLD
        # =====================================================

        recommendation = "HOLD"
        print("+++++++++++++++")
        print(has_holding)    
        if not has_holding:

            # -----------------------------------------------
            # USER DOES NOT OWN STOCK
            # -----------------------------------------------

            if (
                price_change >= 0.5
                and sentiment == "Positive"
            ):

                recommendation = "PURCHASE"

                recommendation_reason = (
                    "The predicted price shows an "
                    "upward movement and financial "
                    "news sentiment is positive."
                )


            elif (
                price_change >= 2
                and sentiment != "Negative"
            ):

                recommendation = "PURCHASE"

                recommendation_reason = (
                    "The LSTM model predicts a "
                    "significant increase in price."
                )


            else:

                recommendation = "DON'T PURCHASE"

                recommendation_reason = (
                    "The prediction and financial "
                    "news do not provide strong "
                    "enough positive signals for "
                    "purchasing this stock."
                )


        else:

            # -----------------------------------------------
            # USER ALREADY OWNS STOCK
            # -----------------------------------------------

            if (
                price_change <= -0.5
                and sentiment == "Negative"
            ):

                recommendation = "SELL"

                recommendation_reason = (
                    "The predicted price shows a "
                    "downward movement and financial "
                    "news sentiment is negative."
                )


            elif (
                price_change <= -2
                and sentiment != "Positive"
            ):

                recommendation = "SELL"

                recommendation_reason = (
                    "The LSTM model predicts a "
                    "significant decline in price."
                )


            else:

                recommendation = "HOLD"

                recommendation_reason = (
                    "The stock is already in your "
                    "holdings and the current prediction "
                    "does not provide a strong reason "
                    "to sell."
                )


        # =====================================================
        # 14. DEBUG INFORMATION
        # =====================================================

        print("----------------------------------------")
        print("Recommendation Analysis")
        print("User ID:", userid)
        print("Company:", company_name)
        print("Current Price:", actual_price)
        print("Predicted Price:", predicted_price)
        print("recommendation============")
        print(recommendation)
        print(
            "Price Change:",
            round(price_change, 2),
            "%"
        )
        print(
            "News Sentiment:",
            sentiment
        )
        print(
            "Sentiment Score:",
            sentiment_score
        )
        print(
            "News Count:",
            news_count
        )
        print(
            "Already Holding:",
            has_holding
        )
        print(
            "Holding Quantity:",
            holding_quantity
        )
        print(
            "Average Purchase Price:",
            average_purchase_price
        )
        print(
            "Current Holding Value:",
            current_holding_value
        )
        print(
            "Profit/Loss:",
            profit_loss
        )
        print(
            "Profit/Loss %:",
            profit_loss_percent
        )
        print(
            "Recommendation Score:",
            recommendation_score
        )
        print(
            "Recommendation:",
            recommendation
        )
        print("----------------------------------------")


        # =====================================================
        # 15. FINAL JSON RESPONSE
        # =====================================================

        return JsonResponse({

            "success": True,


            # -------------------------------------------------
            # COMPANY
            # -------------------------------------------------

            "company_name": result[
                "company_name"
            ],

            "symbol": result[
                "symbol"
            ],


            # -------------------------------------------------
            # PRICE
            # -------------------------------------------------

            "actual_price": result[
                "actual_price"
            ],

            "predicted_price": result[
                "predicted_price"
            ],

            "change_percent": result[
                "change_percent"
            ],


            # -------------------------------------------------
            # LSTM
            # -------------------------------------------------

            "trend": result[
                "trend"
            ],

            "model": (
                "LSTM Deep Learning"
            ),

            "data_points": result[
                "data_points"
            ],

            "prediction_days": result[
                "prediction_days"
            ],


            # -------------------------------------------------
            # DATES
            # -------------------------------------------------

            "latest_market_date": result[
                "latest_market_date"
            ],

            "prediction_start_date": result[
                "prediction_start_date"
            ],


            # -------------------------------------------------
            # ANALYSIS
            # -------------------------------------------------

            "analysis": result[
                "analysis"
            ],


            # -------------------------------------------------
            # FORECAST
            # -------------------------------------------------

            "forecast": result[
                "forecast"
            ],


            # -------------------------------------------------
            # MODEL EVALUATION
            # -------------------------------------------------

            "mae": result.get(
                "mae",
                0
            ),

            "rmse": result.get(
                "rmse",
                0
            ),


            # -------------------------------------------------
            # CHART
            # -------------------------------------------------

            "chart": result[
                "chart"
            ],


            # =================================================
            # NEWS SENTIMENT
            # =================================================

            # Existing names
            "sentiment": sentiment,

            "sentiment_score": (
                sentiment_score
            ),

            # Names expected by user.html
            "news_sentiment": (
                sentiment
            ),

            "news_sentiment_score": (
                sentiment_score
            ),

            "news_count": (
                news_count
            ),


            # =================================================
            # HOLDING INFORMATION
            # =================================================

            "has_holding": (
                has_holding
            ),

            "holding_status": (
                "Already Owned"
                if has_holding
                else "Not Owned"
            ),

            "holding_quantity": round(
                holding_quantity,
                2
            ),

            "average_purchase_price": round(
                average_purchase_price,
                2
            ),

            "total_investment": round(
                total_investment,
                2
            ),

            "current_holding_value": round(
                current_holding_value,
                2
            ),

            "profit_loss": round(
                profit_loss,
                2
            ),

            "profit_loss_percent": round(
                profit_loss_percent,
                2
            ),


            # =================================================
            # RECOMMENDATION
            # =================================================

            "recommendation": (
                recommendation
            ),

            "recommendation_reason": (
                recommendation_reason
            ),

            "recommendation_price_change": round(
                price_change,
                2
            ),

            "recommendation_change": round(
                price_change,
                2
            ),

            "recommendation_score": (
                recommendation_score
            )

        })


    # =========================================================
    # INVALID JSON
    # =========================================================

    except json.JSONDecodeError:

        return JsonResponse(
            {
                "success": False,
                "message": (
                    "Invalid JSON request."
                )
            },
            status=400
        )


    # =========================================================
    # MODEL / SCALER MISSING
    # =========================================================

    except FileNotFoundError as e:

        print(
            "Prediction File Error:",
            e
        )

        return JsonResponse(
            {
                "success": False,
                "message": (
                    "Trained model is not "
                    "available for this company."
                )
            },
            status=500
        )


    # =========================================================
    # GENERAL ERROR
    # =========================================================

    except Exception as e:

        print(
            "Prediction Error:",
            e
        )

        return JsonResponse(
            {
                "success": False,
                "message": (
                    "An error occurred while "
                    "generating the prediction."
                )
            },
            status=500
        )
def prediction_curprev(request):
    if request.method == "GET":
        return render(request, "user.html")

    if request.method != "POST":
        return JsonResponse({
            "success": False,
            "message": "Invalid request method."
        }, status=405)

    try:
        # ---------------------------------------------------------
        # 1. Read JSON request
        # ---------------------------------------------------------
        data = json.loads(request.body)

        company = data.get("company", "").strip()
        days = data.get("days", 5)

        if not company:
            return JsonResponse({
                "success": False,
                "message": "Please select a company."
            }, status=400)

        # ---------------------------------------------------------
        # 2. Validate company
        # ---------------------------------------------------------
        if company not in COMPANIES:
            return JsonResponse({
                "success": False,
                "message": "Invalid company selected."
            }, status=400)

        # ---------------------------------------------------------
        # 3. Validate prediction days
        # ---------------------------------------------------------
        try:
            days = int(days)
        except (TypeError, ValueError):
            return JsonResponse({
                "success": False,
                "message": "Invalid prediction period."
            }, status=400)

        if days not in [1, 3, 5, 7, 10]:
            return JsonResponse({
                "success": False,
                "message": "Prediction period must be 1, 3, 5, 7 or 10 days."
            }, status=400)

        # ---------------------------------------------------------
        # 4. Get company name
        # ---------------------------------------------------------
        company_name = COMPANIES[company]

        print("----------------------------------------")
        print("Prediction Request")
        print("Company:", company_name)
        print("Symbol:", company)
        print("Days:", days)
        print("----------------------------------------")

        # ---------------------------------------------------------
        # 5. Run LSTM prediction
        # ---------------------------------------------------------
        result = predict_stock_lstm(company, days)

        if not result:
            return JsonResponse({
                "success": False,
                "message": "Unable to generate stock prediction."
            }, status=500)

        # ---------------------------------------------------------
        # 6. Get financial news sentiment
        # ---------------------------------------------------------
        try:
            sentiment_result = analyze_news(company)

            if not sentiment_result:
                sentiment = "Neutral"
                sentiment_score = 0

            else:
                sentiment = sentiment_result.get(
                    "sentiment",
                    "Neutral"
                )

                sentiment_score = sentiment_result.get(
                    "score",
                    0
                )

        except Exception as news_error:

            print("News Sentiment Error:", news_error)

            sentiment = "Neutral"
            sentiment_score = 0

        # ---------------------------------------------------------
        # 7. Check whether user already owns this stock
        # ---------------------------------------------------------

        # Change this according to your login session variable
        userid = request.session.get("userid")

        has_holding = False
        holding = None

        if userid:

            try:
                holding = models.get_user_holding(
                    userid,
                    company
                )

                # If a record exists, user already owns stock
                if holding:
                    has_holding = True
                else:
                    has_holding = False

            except Exception as holding_error:

                print(
                    "Holding Check Error:",
                    holding_error
                )

                has_holding = False
                holding = None

        # ---------------------------------------------------------
        # 8. Calculate predicted price change
        # ---------------------------------------------------------
        actual_price = float(
            result.get("actual_price", 0)
        )

        predicted_price = float(
            result.get("predicted_price", 0)
        )

        if actual_price > 0:

            price_change = (
                (predicted_price - actual_price)
                / actual_price
            ) * 100

        else:
            price_change = 0

        # ---------------------------------------------------------
        # 9. Recommendation Logic
        #
        # New user / no holding:
        # Positive signals -> PURCHASE
        # Otherwise -> DON'T PURCHASE
        #
        # Existing holding:
        # Negative signals -> SELL
        # Otherwise -> HOLD
        # ---------------------------------------------------------

        recommendation = "HOLD"
        print("has holding---")
        print(has_holding)
        if not has_holding:

            # User does NOT own this stock

            if (
                price_change >= 0.5
                and sentiment == "Positive"
            ):

                recommendation = "PURCHASE"

                recommendation_reason = (
                    "The predicted price shows an upward "
                    "movement and financial news sentiment "
                    "is positive."
                )

            elif (
                price_change >= 2
                and sentiment != "Negative"
            ):

                recommendation = "PURCHASE"

                recommendation_reason = (
                    "The LSTM model predicts a significant "
                    "increase in price."
                )

            else:

                recommendation = "DON'T PURCHASE"

                recommendation_reason = (
                    "The prediction and financial news "
                    "do not provide strong enough positive "
                    "signals for purchasing this stock."
                )

        else:

            # User ALREADY owns this stock

            if (
                price_change <= -0.5
                and sentiment == "Negative"
            ):

                recommendation = "SELL"

                recommendation_reason = (
                    "The predicted price shows a downward "
                    "movement and financial news sentiment "
                    "is negative."
                )

            elif (
                price_change <= -2
                and sentiment != "Positive"
            ):

                recommendation = "SELL"

                recommendation_reason = (
                    "The LSTM model predicts a significant "
                    "decline in price."
                )

            else:

                recommendation = "HOLD"

                recommendation_reason = (
                    "The stock is already in your holdings "
                    "and the current prediction does not "
                    "provide a strong reason to sell."
                )

        # ---------------------------------------------------------
        # 10. Print recommendation information
        # ---------------------------------------------------------

        print("----------------------------------------")
        print("Recommendation Analysis")
        print("User ID:", userid)
        print("Company:", company_name)
        print("Current Price:", actual_price)
        print("Predicted Price:", predicted_price)
        print("Price Change:", round(price_change, 2), "%")
        print("News Sentiment:", sentiment)
        print("Sentiment Score:", sentiment_score)
        print("Already Holding:", has_holding)
        print("Recommendation:", recommendation)
        print("----------------------------------------")

        # ---------------------------------------------------------
        # 11. Return complete response
        # ---------------------------------------------------------

        return JsonResponse({

            "success": True,

            # Company
            "company_name": result["company_name"],
            "symbol": result["symbol"],

            # Price
            "actual_price": result["actual_price"],
            "predicted_price": result["predicted_price"],
            "change_percent": result["change_percent"],

            # LSTM
            "trend": result["trend"],
            "model": "LSTM Deep Learning",
            "data_points": result["data_points"],
            "prediction_days": result["prediction_days"],

            # Dates
            "latest_market_date": result["latest_market_date"],
            "prediction_start_date": result["prediction_start_date"],

            # Analysis
            "analysis": result["analysis"],

            # Forecast
            "forecast": result["forecast"],

            # Model evaluation
            "mae": result.get("mae", 0),
            "rmse": result.get("rmse", 0),

            # Chart
            "chart": result["chart"],

            # -------------------------------------------------
            # News sentiment
            # -------------------------------------------------
            "sentiment": sentiment,
            "sentiment_score": sentiment_score,

            # -------------------------------------------------
            # User holding
            # -------------------------------------------------
            "has_holding": has_holding,

            # -------------------------------------------------
            # Recommendation
            # -------------------------------------------------
            "recommendation": recommendation,
            "recommendation_reason": recommendation_reason,
            "recommendation_price_change": round(
                price_change,
                2
            ),

            # Useful for frontend
            "holding_status": (
                "Already Owned"
                if has_holding
                else "Not Owned"
            )
        })

    # -------------------------------------------------------------
    # JSON error
    # -------------------------------------------------------------
    except json.JSONDecodeError:

        return JsonResponse({
            "success": False,
            "message": "Invalid JSON request."
        }, status=400)

    # -------------------------------------------------------------
    # Model/scaler missing
    # -------------------------------------------------------------
    except FileNotFoundError as e:

        print("Prediction File Error:", e)

        return JsonResponse({
            "success": False,
            "message": (
                "Trained model is not available "
                "for this company."
            )
        }, status=500)

    # -------------------------------------------------------------
    # General error
    # -------------------------------------------------------------
    except Exception as e:

        print("Prediction Error:", e)

        return JsonResponse({
            "success": False,
            "message": (
                "An error occurred while generating "
                "the prediction."
            )
        }, status=500)
def holdings(request):

    userid = request.session.get("userid")

    if not userid:
        return redirect("/login/")

    # ---------------------------------------------------------
    # Add Holding
    # ---------------------------------------------------------

    if request.method == "POST":

        try:

            company = request.POST.get("company").strip()
            print("++++++++++++")
            print(company)
            symbol = request.POST.get("symbol").strip()
            print(symbol)
            quantity = request.POST.get("quantity").strip()
            print(quantity)
            purchase_price = request.POST.get("purchase_price").strip()
            print(purchase_price)
            purchase_date = request.POST.get("purchase_date").strip()
            print(purchase_date)
            if not company or not symbol:
                messages.error(
                    request,
                    "Please select a company."
                )
                return redirect("/holdings/")
            print("*********")
            if not quantity:
                messages.error(
                    request,
                    "Please enter quantity."
                )
                return redirect("/holdings/")
            print("*********")
            if not purchase_price:
                messages.error(
                    request,
                    "Please enter purchase price."
                )
                return redirect("/holdings/")
            print("*********")
            if not purchase_date:
                messages.error(
                    request,
                    "Please select purchase date."
                )
                return redirect("/holdings/")
            print("*********")
            try:

                quantity = int(quantity)

                purchase_price = float(
                    purchase_price
                )
                print("*********")
            except ValueError:

                messages.error(
                    request,
                    "Invalid quantity or purchase price."
                )

                return redirect("/holdings/")

            if quantity <= 0:

                messages.error(
                    request,
                    "Quantity must be greater than zero."
                )

                return redirect("/holdings/")

            if purchase_price <= 0:

                messages.error(
                    request,
                    "Purchase price must be greater than zero."
                )

                return redirect("/holdings/")

            # -------------------------------------------------
            # Insert into database
            # -------------------------------------------------
            print("*********hhhhhhh111")
            print(userid)
            success = models.add_holding(
                userid,
                company,
                symbol,
                quantity,
                purchase_price,
                purchase_date
            )
            print("*********afterhhhhhhh")    
            if success:

                messages.success(
                    request,
                    "Holding added successfully."
                )

            else:

                messages.error(
                    request,
                    "Failed to add holding."
                )

            return redirect("/holdings/")

        except Exception as e:

            print("Add Holding Error:", e)

            messages.error(
                request,
                "Error while adding holding."
            )

            return redirect("/holdings/")

    # ---------------------------------------------------------
    # Get user's holdings
    # ---------------------------------------------------------

    holdings_data = get_user_holdings(userid)

    holdings = []

    total_investment = 0

    for row in holdings_data:

        quantity = float(row[4])

        purchase_price = float(row[5])

        investment = quantity * purchase_price

        total_investment += investment

        holdings.append({
            "id": row[0],
            "userid": row[1],
            "company": row[2],
            "symbol": row[3],
            "quantity": quantity,
            "purchase_price": purchase_price,
            "purchase_date": row[6],
            "investment": investment
        })

    # ---------------------------------------------------------
    # Render
    # ---------------------------------------------------------

    return render(
        request,
        "holdings.html",
        {
            "holdings": holdings,
            "companies": COMPANIES,
            "total_investment": total_investment
        }
    )
def delete_holding_view(request, holding_id):

    # ---------------------------------------------------------
    # Check login
    # ---------------------------------------------------------

    userid = request.session.get("userid")

    if not userid:

        return redirect("/login/")

    # ---------------------------------------------------------
    # Only POST allowed
    # ---------------------------------------------------------

    if request.method != "POST":

        return redirect("/holdings/")

    try:

        success = models.delete_holding(
            holding_id,
            userid
        )

        if success:

            messages.success(
                request,
                "Stock holding deleted successfully."
            )

        else:

            messages.error(
                request,
                "Holding not found or could not be deleted."
            )

    except Exception as e:

        print(
            "Delete Holding Error:",
            e
        )

        messages.error(
            request,
            "An error occurred while deleting the holding."
        )

    return redirect("/holdings/")