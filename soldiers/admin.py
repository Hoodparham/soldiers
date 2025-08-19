# soldiers/admin.py (نسخه با تقویم میلادی پیش‌فرض)

from django.contrib import admin
from .models import Soldier, Holiday, Leave, SystemConfiguration, ServiceAdjustment, Absence, NonLocalPlan
from solo.admin import SingletonModelAdmin

@admin.register(Soldier)
class SoldierAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'rank', 'status', 'final_discharge_date')
    search_fields = ('first_name', 'last_name', 'national_id', 'file_number')
    list_filter = ('status', 'rank', 'current_unit', 'marital_status')
    readonly_fields = ('final_discharge_date',)
    
    fieldsets = (
        ('اطلاعات شناسنامه‌ای', {
            'fields': (('first_name', 'last_name', 'father_name'), ('national_id', 'birth_date', 'birth_place'), 'profile_picture')
        }),
        ('اطلاعات تماس', {
            'classes': ('collapse',),
            'fields': ('phone_number', 'address', 'relative_phone_number')
        }),
        ('اطلاعات مهارتی', {
            'classes': ('collapse',),
            'fields': ('education', 'has_drivers_license', 'skills')
        }),
        ('اطلاعات سازمانی و خدمتی', {
            'fields': (('file_number', 'status', 'rank'), ('dispatch_date', 'deployment_unit_date'), ('training_center', 'current_unit', 'current_post'), ('distance_from_home_km', 'manual_service_addition_months'))
        }),
        ('محاسبات خودکار', {
            'fields': ('final_discharge_date',)
        }),
    )

@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'primary_type', 'start_date', 'end_date', 'total_days', 'final_entitled_days')
    list_filter = ('primary_type', 'soldier__last_name')
    autocomplete_fields = ['soldier']
    readonly_fields = ('leave_id', 'total_days', 'holiday_days', 'travel_days', 'final_entitled_days')
    
    fieldsets = (
        (None, {
            'fields': ('soldier', 'primary_type', ('start_date', 'end_date'))
        }),
        ('جزئیات مرخصی استحقاقی (فقط در صورت انتخاب)', {
            'classes': ('collapse',),
            'fields': ('applied_incentive_days', 'applied_sick_days', 'use_travel_leave')
        }),
        ('محاسبات خودکار', {
            'fields': readonly_fields
        }),
    )

@admin.register(Absence)
class AbsenceAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'start_date', 'end_date', 'is_converted_to_leave')
    autocomplete_fields = ['soldier']
    readonly_fields = ('penalty_adjustment',)

@admin.register(ServiceAdjustment)
class ServiceAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('soldier', 'adjustment_type', 'months', 'days', 'created_at')
    autocomplete_fields = ['soldier']

@admin.register(NonLocalPlan)
class NonLocalPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'min_distance_km', 'max_distance_km', 'travel_leave_days_per_season')

@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('date', 'description')

admin.site.register(SystemConfiguration, SingletonModelAdmin)
