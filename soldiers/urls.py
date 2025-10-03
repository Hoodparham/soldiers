# soldiers/urls.py

from django.urls import path
from . import views # This import is correct here

app_name = 'soldiers'

urlpatterns = [
    path('', views.homepage_view, name='homepage'),
    path('list/', views.soldier_list_view, name='soldier-list'),
    path('profile/<int:soldier_id>/', views.soldier_profile_view, name='soldier-profile'),
    path('profile/<int:pk>/print-summary/', views.soldier_print_summary, name='soldier-print-summary'),
    path('export/excel/', views.export_soldiers_to_excel, name='export-excel'),
    path('update-holidays/', views.update_holidays_view, name='update-holidays'),
    path('ajax/check-travel-leave/', views.check_travel_leave_eligibility, name='ajax-check-travel-leave'),
    path('custom-report/', views.custom_report_view, name='custom-report'),
    path('create-custom-report/', views.create_custom_report_view, name='create-custom-report'),
]