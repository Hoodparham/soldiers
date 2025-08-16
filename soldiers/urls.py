# soldiers/urls.py

from django.urls import path
from . import views

app_name = 'soldiers'

urlpatterns = [
    # آدرس اصلی (/) به homepage متصل است
    path('', views.homepage_view, name='homepage'),
    
    # آدرس /list/ به لیست سربازان متصل است
    path('list/', views.soldier_list_view, name='soldier-list'),
    
    # آدرس /profile/ID/ به پروفایل سرباز متصل است
    path('profile/<int:soldier_id>/', views.soldier_profile_view, name='soldier-profile'),
]