"""
URL configuration for StockPricePredictionML project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from . import views
from . import admin_lstm_views
urlpatterns = [
    path('',views.index),
    path('home/',views.index),
    path('Cities/',views.Cities),
    path('login/',views.login),
    path('admin/',views.admin),
    path('registeruser/',views.registeruser),
    path('user/',views.user),
    path('logout/',views.logout),
    path( "prediction/", views.prediction, name="prediction" ), 
    path("add-holding/",views.add_holding,name="add_holding"),
    path("reports/", views.reports, name="reports"),
    path(
        "lstm-evaluation/",
        admin_lstm_views.admin_lstm_evaluation,
        name="admin_lstm_evaluation"
    ),

    path(
        "admin/lstm-data/",
        admin_lstm_views.admin_lstm_data,
        name="admin_lstm_data"
    ),

    path(
        "admin/lstm-status/",
        admin_lstm_views.admin_lstm_status,
        name="admin_lstm_status"
    ),
    path(
        "news-analysis/",
        views.news_analysis,
        name="news_analysis"
    ),
    path(
        "news-analysis1/",
        views.news_analysis1,
        name="news_analysis1"
    ),
    path(
        "admin_training/",
        views.admin_training,
        name="admin_training"
    ),

    path(
        "train-company/",
        views.train_company,
        name="train_company"
    ),
    path(
        "market_prediction/",
        views.market_prediction,
        name="market_prediction"
    ),
    path(
    "holdings/",
    views.holdings,
    name="holdings"
    ),

    path(
        "holdings/delete/<int:holding_id>/",
        views.delete_holding_view,
        name="delete_holding"
    ),

]
