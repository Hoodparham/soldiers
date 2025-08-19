# soldiers/views.py (نسخه نهایی با قابلیت ارسال تاریخ گزارش)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.core.management import call_command
from django.contrib import messages
from io import StringIO, BytesIO
import jdatetime
from .models import Soldier
from django.http import JsonResponse, HttpResponse
import datetime
import openpyxl
from openpyxl.styles import Font, Alignment

# ===============================================================
# Views مربوط به رابط کاربری (Frontend)
# ===============================================================

def homepage_view(request):
    """این View صفحه اصلی (Homepage) را نمایش می‌دهد."""
    return render(request, 'soldiers/homepage.html')

def soldier_list_view(request):
    """این View لیست تمام سربازان فعال را نمایش می‌دهد."""
    all_soldiers = Soldier.objects.filter(status=Soldier.SoldierStatus.ACTIVE).order_by('last_name')
    context = {
        'soldier_list': all_soldiers,
    }
    return render(request, 'soldiers/soldier_list.html', context)

def soldier_profile_view(request, soldier_id):
    """این View پروفایل یک سرباز مشخص را نمایش می‌دهد و آپلود عکس را مدیریت می‌کند."""
    soldier = get_object_or_404(Soldier, pk=soldier_id)

    if request.method == 'POST':
        new_picture = request.FILES.get('profile_picture')
        if new_picture:
            soldier.profile_picture = new_picture
            soldier.save()

    context = {
        'soldier': soldier,
        # تاریخ و ساعت فعلی را به صورت شمسی برای نمایش در گزارش اضافه می‌کنیم
        'report_datetime': jdatetime.datetime.now().strftime('%Y/%m/%d ساعت %H:%M'),
    }
    return render(request, 'soldiers/soldier_profile.html', context)

# ===============================================================
# View جدید برای خروجی اکسل
# ===============================================================

def export_soldiers_to_excel(request):
    """لیست سربازان فعال را به صورت فایل اکسل خروجی می‌دهد."""
    soldiers = Soldier.objects.filter(status=Soldier.SoldierStatus.ACTIVE).order_by('last_name')
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "لیست سربازان فعال"
    sheet.sheet_view.rightToLeft = True # راست‌چین کردن شیت

    headers = [
        "ردیف", "شماره پرونده", "درجه", "نام", "نام خانوادگی", "نام پدر", 
        "محل خدمت", "استحقاقی استفاده شده", "استحقاقی باقی‌مانده", 
        "تشویقی استفاده شده", "تاریخ شروع خدمت", "تاریخ پایان خدمت", 
        "مجموع کسر خدمت (روز)", "مجموع اضافه خدمت (روز)"
    ]
    
    header_font = Font(bold=True)
    header_alignment = Alignment(horizontal='center')

    for col_num, header_title in enumerate(headers, 1):
        cell = sheet.cell(row=1, column=col_num, value=header_title)
        cell.font = header_font
        cell.alignment = header_alignment

    for row_num, soldier in enumerate(soldiers, 2):
        # تبدیل تاریخ‌های میلادی به شمسی برای نمایش در اکسل
        dispatch_date_jalali = jdatetime.date.fromgregorian(date=soldier.dispatch_date).strftime('%Y/%m/%d') if soldier.dispatch_date else ""
        final_discharge_date_jalali = jdatetime.date.fromgregorian(date=soldier.final_discharge_date).strftime('%Y/%m/%d') if soldier.final_discharge_date else ""
        
        sheet.cell(row=row_num, column=1, value=row_num - 1)
        sheet.cell(row=row_num, column=2, value=soldier.file_number)
        sheet.cell(row=row_num, column=3, value=soldier.get_rank_display())
        sheet.cell(row=row_num, column=4, value=soldier.first_name)
        sheet.cell(row=row_num, column=5, value=soldier.last_name)
        sheet.cell(row=row_num, column=6, value=soldier.father_name)
        sheet.cell(row=row_num, column=7, value=soldier.current_unit)
        sheet.cell(row=row_num, column=8, value=f"{soldier.total_entitled_leave_used:.1f}")
        sheet.cell(row=row_num, column=9, value=f"{soldier.remaining_entitled_leave:.1f}")
        sheet.cell(row=row_num, column=10, value=soldier.total_incentive_leave_used)
        sheet.cell(row=row_num, column=11, value=dispatch_date_jalali)
        sheet.cell(row=row_num, column=12, value=final_discharge_date_jalali)
        sheet.cell(row=row_num, column=13, value=soldier.total_reduction_days)
        sheet.cell(row=row_num, column=14, value=soldier.total_addition_days)

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="soldiers_list.xlsx"'
    
    workbook.save(response)
    
    return response

# ===============================================================
# Views مربوط به عملیات‌های سفارشی ادمین و AJAX
# ===============================================================

@staff_member_required
def update_holidays_view(request):
    current_jalali_year = jdatetime.date.today().year
    out = StringIO()
    try:
        call_command('populate_holidays', str(current_jalali_year), stdout=out)
        messages.success(request, f"تقویم تعطیلات برای سال {current_jalali_year} با موفقیت به‌روز شد.")
        messages.info(request, out.getvalue())
    except Exception as e:
        messages.error(request, f"خطا در به‌روزرسانی تقوim: {e}")
    return redirect('admin:index')

def check_travel_leave_eligibility(request):
    soldier_id = request.GET.get('soldier_id')
    date_str = request.GET.get('start_date')
    data = {'is_eligible': False}
    if soldier_id and date_str:
        try:
            soldier = Soldier.objects.get(pk=soldier_id)
            check_date = datetime.date.fromisoformat(date_str)
            plan = soldier.get_active_non_local_plan()
            if plan and not soldier.has_used_travel_leave_in_season(check_date):
                data = {'is_eligible': True, 'days': plan.travel_leave_days_per_season, 'plan_name': plan.name}
        except (Soldier.DoesNotExist, ValueError):
            pass
    return JsonResponse(data)
