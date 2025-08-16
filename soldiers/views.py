# soldiers/views.py

from django.shortcuts import render
from .models import Soldier

# این همان تابعی است که فایل urls.py ما به دنبال آن می‌گردد
def soldier_list_view(request):
    """
    این View مسئول نمایش لیست تمام سربازان است.
    """
    # 1. تمام آبجکت‌های مدل Soldier را از دیتابیس می‌خواند
    all_soldiers = Soldier.objects.filter(status=Soldier.SoldierStatus.ACTIVE).order_by('last_name')

    # 2. داده‌ها را در یک دیکشنری به نام context آماده می‌کند تا به Template ارسال شود
    context = {
        'soldier_list': all_soldiers,
    }

    # 3. در نهایت، Template مربوطه (soldier_list.html) را با داده‌های context رندر کرده
    # و نتیجه نهایی را به عنوان پاسخ HTTP به مرورگر کاربر برمی‌گرداند.
    return render(request, 'soldiers/soldier_list.html', context)
# soldiers/views.py
# ... (import ها و تابع soldier_list_view) ...

def homepage_view(request):
    """این View صفحه اصلی را نمایش می‌دهد."""
    return render(request, 'soldiers/homepage.html')
# soldiers/views.py
from django.shortcuts import render, get_object_or_404 # get_object_or_404 را اضافه کنید

# ... (homepage_view و soldier_list_view) ...

def soldier_profile_view(request, soldier_id):
    """این View پروفایل یک سرباز مشخص را نمایش می‌دهد."""
    soldier = get_object_or_404(Soldier, pk=soldier_id)

    if request.method == 'POST':
        # اگر فرمی ارسال شده بود (یعنی کاربر عکسی آپلود کرده)
        new_picture = request.FILES.get('profile_picture')
        if new_picture:
            soldier.profile_picture = new_picture
            soldier.save()

    context = {
        'soldier': soldier
    }
    return render(request, 'soldiers/soldier_profile.html', context)