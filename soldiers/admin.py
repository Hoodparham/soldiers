# soldiers/admin.py (نسخه نهایی و هماهنگ شده با آخرین مدل‌ها)

from django.contrib import admin
from django import forms
from .models import Soldier, Holiday, Leave, SystemConfiguration, ServiceAdjustment, Absence, NonLocalPlan
from solo.admin import SingletonModelAdmin
from jalali_date.fields import JalaliDateField
from jalali_date.widgets import AdminJalaliDateWidget

# --- فرم‌های سفارشی با فیلدهای تاریخ شمسی برای تبدیل صحیح تاریخ ---

class SoldierAdminForm(forms.ModelForm):
    birth_date = JalaliDateField(label="تاریخ تولد", widget=AdminJalaliDateWidget)
    dispatch_date = JalaliDateField(label="تاریخ اعزام به خدمت", widget=AdminJalaliDateWidget)

    class Meta:
        model = Soldier
        fields = '__all__'

class LeaveAdminForm(forms.ModelForm):
    start_date = JalaliDateField(label="تاریخ شروع", widget=AdminJalaliDateWidget)
    end_date = JalaliDateField(label="تاریخ پایان", widget=AdminJalaliDateWidget)

    class Meta:
        model = Leave
        fields = '__all__'

class AbsenceAdminForm(forms.ModelForm):
    start_date = JalaliDateField(label="تاریخ شروع غیبت", widget=AdminJalaliDateWidget)
    end_date = JalaliDateField(label="تاریخ پایان غیبت", widget=AdminJalaliDateWidget)

    class Meta:
        model = Absence
        fields = '__all__'

class HolidayAdminForm(forms.ModelForm):
    date = JalaliDateField(label="تاریخ تعطیلی", widget=AdminJalaliDateWidget)

    class Meta:
        model = Holiday
        fields = '__all__'

# --- اتصال فرم‌های سفارشی به پنل‌های مدیریت ---

@admin.register(Soldier)
class SoldierAdmin(admin.ModelAdmin):
    form = SoldierAdminForm
    list_display = ('last_name', 'first_name', 'national_id', 'get_rank_display', 'status', 'final_discharge_date')
    search_fields = ('last_name', 'first_name', 'national_id', 'file_number')
    list_filter = ('status', 'rank', 'current_unit', 'marital_status')
    readonly_fields = ('personnel_id', 'final_discharge_date', 'remaining_service_days', 'total_service_days', 'total_entitled_leave_used', 'remaining_entitled_leave', 'total_incentive_leave_used', 'total_reduction_days', 'total_addition_days')
    
    fieldsets = (
        ('اطلاعات اصلی', {'fields': ('first_name', 'last_name', 'father_name', 'profile_picture', 'national_id', 'shenasnameh_id', 'birth_date', 'birth_place')}),
        ('اطلاعات سازمانی و خدمتی', {'fields': ('file_number', 'status', 'rank', 'dispatch_date', 'current_unit', 'distance_from_home_km', 'is_manually_set_non_local')}),
        ('اطلاعات تکمیلی', {'classes': ('collapse',), 'fields': ('marital_status', 'education', 'has_drivers_license', 'skills')}),
        ('اطلاعات یگان قبلی (در صورت وجود)', {'classes': ('collapse',), 'fields': ('used_entitled_leave_previous', 'used_incentive_leave_previous', 'used_sick_leave_previous')}),
        ('محاسبات خودکار (فقط خواندنی)', {'classes': ('collapse',), 'fields': readonly_fields}),
    )

@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    form = LeaveAdminForm
    list_display = ('leave_id', 'soldier', 'leave_type', 'start_date', 'end_date', 'entitled_days_used')
    list_filter = ('leave_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
    readonly_fields = ('leave_id', 'entitled_days_used', 'holiday_days_count', 'travel_days_count')

@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    form = AbsenceAdminForm
    list_display = ('soldier', 'start_date', 'end_date', 'created_at')
    list_filter = ('soldier__last_name',)
    autocomplete_fields = ['soldier']

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    form = HolidayAdminForm
    list_display = ('date', 'description')
    list_filter = ('date',)

@admin.register(ServiceAdjustment)
class ServiceAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'adjustment_type', 'months', 'days', 'created_at')
    list_filter = ('adjustment_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']

@admin.register(NonLocalPlan)
class NonLocalPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_distance_km', 'max_distance_km', 'travel_leave_days_per_season')

admin.site.register(SystemConfiguration, SingletonModelAdmin)
