from django.urls import path
from . import views

app_name = 'found'

urlpatterns = [
    path('', views.home, name='home'),
    path('report/lost/', views.report_lost, name='report_lost'),
    path('report/found/', views.report_found, name='report_found'),
    path('search/found/', views.search_found, name='search_found'),
    path('my-reports/', views.my_reports, name='my_reports'),

    # detail + claim flow
    path('found/<int:pk>/', views.found_detail, name='found_detail'),
    path('found/<int:pk>/claim/', views.claim_document, name='claim_document'),
    path('found/<int:pk>/claim/pay/', views.claim_pay, name='claim_pay'),

    # paynow endpoints (global paths)
    path('paynow/result/', views.paynow_result, name='paynow_result'),
    path('paynow/return/', views.paynow_return, name='paynow_return'),
]
