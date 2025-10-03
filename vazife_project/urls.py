# vazife_project/urls.py

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
# =======================================================
# بخش شخصی‌سازی ادمین
admin.site.site_header = " پنل مدیریت کارکنان وظیفه بنیاد تعاون ستاد کل نیروهای مسلح"
admin.site.site_title = "پورتال مدیریت وظیفه"
admin.site.index_title = "به پنل مدیریت خوش آمدید "
# =======================================================

urlpatterns = [
    path('admin/', admin.site.urls),

    # This line correctly delegates all root URLs to the soldiers app
    path('', include('soldiers.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)