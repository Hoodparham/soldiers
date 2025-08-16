from django.contrib import admin
from django import forms
from .models import Soldier, Holiday, Leave, SystemConfiguration, ServiceAdjustment, Absence, NonLocalPlan
from jalali_date.widgets import AdminJalaliDateWidget
from solo.admin import SingletonModelAdmin
# --- فرم و پنل مدیریت برای مدل Soldier ---
class SoldierAdminForm(forms.ModelForm):
    class Meta:
        model = Soldier
        fields = '__all__'
        widgets = {
            'birth_date': AdminJalaliDateWidget(),
            'dispatch_date': AdminJalaliDateWidget(),
        }
@admin.register(Soldier)
class SoldierAdmin(admin.ModelAdmin):
    form = SoldierAdminForm
    list_display = (
        'last_name', 
        'first_name', 
        'national_id', 
        'get_rank_display',
        'status',
        'final_discharge_date', 
        'remaining_service_days'
    )
    search_fields = ('last_name', 'national_id', 'file_number')
    list_filter = ('status', 'rank', 'marital_status', 'education', 'current_unit')
    readonly_fields = (
        'personnel_id',
        'final_discharge_date',
        'remaining_service_days',
        'total_service_days',
        'total_entitled_leave_used',
        'remaining_entitled_leave',
        'total_incentive_leave_used',
        'total_reduction_days',
        'total_addition_days'
        )

    fieldsets = (
        ('اطلاعات اصلی', {
            'fields': ('first_name', 'last_name', 'father_name', 'profile_picture', 'national_id', 'shenasnameh_id', 'birth_date', 'birth_place')
        }),
        ('اطلاعات سازمانی و خدمتی', {
            'fields': ('file_number', 'status', 'rank', 'dispatch_date', 'current_unit', 'distance_from_home_km', 'is_manually_set_non_local')
        }),
        ('اطلاعات تکمیلی', {
            'fields': ('marital_status', 'education', 'has_drivers_license', 'skills')
        }),
        ('اطلاعات یگان قبلی (در صورت وجود)', {
            'classes': ('collapse',),
            'fields': ('used_entitled_leave_previous', 'used_incentive_leave_previous', 'used_sick_leave_previous')
        }),
        ('محاسبات خودکار (فقط خواندنی)', {
            'classes': ('collapse',),
            'fields': readonly_fields
        }),
    )

# --- فرم و پنل مدیریت برای مدل Holiday ---
class HolidayAdminForm(forms.ModelForm):
    class Meta:
        model = Holiday
        fields = '__all__'
        widgets = {
            'date': AdminJalaliDateWidget(),
        }
@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    form = HolidayAdminForm
    list_display = ('date', 'description')
    list_filter = ('date',)

# --- فرم و پنل مدیریت برای مدل Leave ---
class LeaveAdminForm(forms.ModelForm):
    class Meta:
        model = Leave
        fields = '__all__'
        widgets = {
            'start_date': AdminJalaliDateWidget(),
            'end_date': AdminJalaliDateWidget(),
        }
@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    form = LeaveAdminForm
    list_display = ('leave_id', 'soldier', 'leave_type', 'start_date', 'end_date', 'entitled_days_used')
    list_filter = ('leave_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
     # این فیلد فقط خواندنی است و به صورت خودکار ساخته می‌شود
    readonly_fields = ('leave_id', 'entitled_days_used', 'holiday_days_count', 'travel_days_count')
    # --- بخش جدید برای اتصال فایل JS ---
class Media:
    js = ('soldiers/js/leave_admin.js',)

# --- فرم و پنل مدیریت برای مدل Absence ---
class AbsenceAdminForm(forms.ModelForm):
    class Meta:
        model = Absence
        fields = '__all__'
        widgets = {
            'start_date': AdminJalaliDateWidget(),
            'end_date': AdminJalaliDateWidget(),
        }

@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    form = AbsenceAdminForm
    list_display = ('soldier', 'start_date', 'end_date', 'created_at')
    list_filter = ('soldier__last_name',)
    autocomplete_fields = ['soldier']

# --- پنل مدیریت برای مدل ServiceAdjustment ---
@admin.register(ServiceAdjustment)
class ServiceAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'adjustment_type', 'months', 'days', 'created_at')
    list_filter = ('adjustment_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
@admin.register(NonLocalPlan)
class NonLocalPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_distance_km', 'max_distance_km', 'travel_leave_days_per_season')

# --- پنل مدیریت برای مدل SystemConfiguration ---
admin.site.register(SystemConfiguration, SingletonModelAdmin)

