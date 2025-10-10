# soldiers/admin.py (نسخه نهایی با تاریخ شمسی در لیست‌ها و لینک پروفایل)

from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from .models import Soldier, Holiday, Leave, SystemConfiguration, ServiceAdjustment, Absence, NonLocalPlan, CustomReport
from solo.admin import SingletonModelAdmin
from jalali_date.fields import JalaliDateField
from jalali_date.widgets import AdminJalaliDateWidget
import jdatetime
from django.urls import reverse
from django.utils.html import format_html

# --- فرم‌های سفارشی با فیلدهای تاریخ شمسی (بدون تغییر) ---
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
    def clean(self):
        cleaned = super().clean()
        # run model full_clean to ensure model-level validation (overlap prevention) is applied
        if self.instance:
            try:
                self.instance.start_date = cleaned.get('start_date') or self.instance.start_date
                self.instance.end_date = cleaned.get('end_date') or self.instance.end_date
                self.instance.soldier = cleaned.get('soldier') or self.instance.soldier
                self.instance.full_clean()
            except ValidationError as e:
                raise forms.ValidationError(e)
        return cleaned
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

# --- پنل مدیریت سرباز (با قابلیت‌های جدید) ---
@admin.register(Soldier)
class SoldierAdmin(admin.ModelAdmin):
    form = SoldierAdminForm
    list_display = (
        'last_name', 
        'first_name', 
        'get_rank_display',
        'status',
        'jalali_final_discharge_date', # <-- استفاده از تابع سفارشی برای نمایش شمسی
        'view_profile_link'          # <-- اضافه شدن لینک پروفایل
    )
    search_fields = ('last_name', 'first_name', 'national_id', 'file_number')
    list_filter = ('status', 'rank', 'current_unit', 'marital_status')
    readonly_fields = ('personnel_id', 'final_discharge_date', 'remaining_service_days', 'total_service_days', 'total_entitled_leave_used', 'remaining_entitled_leave', 'total_incentive_leave_used', 'total_reduction_days', 'total_addition_days')
    fieldsets = (
        ('اطلاعات اصلی', {'fields': ('first_name', 'last_name', 'father_name', 'profile_picture', 'national_id', 'shenasnameh_id', 'birth_date', 'birth_place')}),
        ('اطلاعات سازمانی و خدمتی', {'fields': ('file_number', 'status', 'rank', 'dispatch_date', 'current_unit', 'distance_from_home_km', 'is_manually_set_non_local')}),
        ('اطلاعات تکمیلی', {'classes': ('collapse',), 'fields': ('marital_status', 'education', 'has_drivers_license', 'home_address', 'bank_account_number', 'skills')}),
        ('اطلاعات یگان قبلی (در صورت وجود)', {'classes': ('collapse',), 'fields': ('used_entitled_leave_previous', 'used_incentive_leave_previous', 'used_sick_leave_previous')}),
        ('محاسبات خودکار (فقط خواندنی)', {'classes': ('collapse',), 'fields': readonly_fields}),
    )

    @admin.display(description="تاریخ ترخیص نهایی (شمسی)", ordering='dispatch_date')
    def jalali_final_discharge_date(self, obj):
        if obj.final_discharge_date:
            return jdatetime.date.fromgregorian(date=obj.final_discharge_date).strftime('%Y/%m/%d')
        return "---"

    @admin.display(description="خلاصه پرونده")
    def view_profile_link(self, obj):
        url = reverse('soldiers:soldier-profile', args=[obj.pk])
        return format_html('<a href="{}" target="_blank">مشاهده پرونده</a>', url)

# --- بقیه پنل‌های مدیریت (با نمایش تاریخ شمسی در لیست‌ها) ---
@admin.register(CustomReport)
class CustomReportAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name',)

    def add_view(self, request, form_url='', extra_context=None):
        from django.shortcuts import redirect
        from django.urls import reverse
        return redirect(reverse('soldiers:create-custom-report'))
@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    form = LeaveAdminForm
    list_display = ('soldier', 'leave_type', 'jalali_start_date', 'jalali_end_date', 'entitled_days_used')
    list_filter = ('leave_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
    readonly_fields = ('leave_id', 'entitled_days_used', 'holiday_days_count', 'travel_days_count')
    @admin.display(description="تاریخ شروع (شمسی)", ordering='start_date')
    def jalali_start_date(self, obj):
        return jdatetime.date.fromgregorian(date=obj.start_date).strftime('%Y/%m/%d')
    @admin.display(description="تاریخ پایان (شمسی)", ordering='end_date')
    def jalali_end_date(self, obj):
        return jdatetime.date.fromgregorian(date=obj.end_date).strftime('%Y/%m/%d')

@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    form = AbsenceAdminForm
    list_display = ('soldier', 'jalali_start_date', 'jalali_end_date', 'jalali_created_at')
    list_filter = ('soldier__last_name',)
    autocomplete_fields = ['soldier']
    @admin.display(description="تاریخ شروع (شمسی)", ordering='start_date')
    def jalali_start_date(self, obj):
        return jdatetime.date.fromgregorian(date=obj.start_date).strftime('%Y/%m/%d')
    @admin.display(description="تاریخ پایان (شمسی)", ordering='end_date')
    def jalali_end_date(self, obj):
        return jdatetime.date.fromgregorian(date=obj.end_date).strftime('%Y/%m/%d')
    @admin.display(description="تاریخ ثبت (شمسی)", ordering='created_at')
    def jalali_created_at(self, obj):
        return jdatetime.datetime.fromgregorian(datetime=obj.created_at).strftime('%Y/%m/%d')

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    form = HolidayAdminForm
    list_display = ('jalali_date', 'description')
    list_filter = ('date',)
    @admin.display(description="تاریخ (شمسی)", ordering='date')
    def jalali_date(self, obj):
        return jdatetime.date.fromgregorian(date=obj.date).strftime('%Y/%m/%d')

@admin.register(ServiceAdjustment)
class ServiceAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'adjustment_type', 'months', 'days', 'jalali_created_at')
    list_filter = ('adjustment_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
    @admin.display(description="تاریخ ثبت (شمسی)", ordering='created_at')
    def jalali_created_at(self, obj):
        return jdatetime.datetime.fromgregorian(datetime=obj.created_at).strftime('%Y/%m/%d')

@admin.register(NonLocalPlan)
class NonLocalPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_distance_km', 'max_distance_km', 'travel_leave_days_per_season')

admin.site.register(SystemConfiguration, SingletonModelAdmin)
