import datetime
from dateutil.relativedelta import relativedelta
import jdatetime
from django.db.models import Sum, Q
from decimal import Decimal, ROUND_DOWN

from .models import SystemConfiguration

def calculate_total_entitled_leave(soldier):
    """
    محاسبه کل مرخصی استحقاقی با توجه به مدت خدمت موثر.
    """
    if not soldier.dispatch_date:
        return 0

    config = SystemConfiguration.get_solo()
    
    # محاسبه کل ماه‌های خدمت موثر
    total_months, _ = soldier.effective_service_duration
    
    # اگر گزینه فعال بود، ماه‌های آموزشی را کم کن
    if config.exclude_training_period_from_leave:
        total_months -= config.training_period_months

    # محاسبه کل مرخصی استحقاقی
    total_leave_allowance = total_months * config.entitled_leave_days_per_month
    
    # کسر مرخصی استفاده شده در یگان قبلی
    total_leave_allowance -= soldier.used_entitled_leave_previous
    
    return max(0, total_leave_allowance)

def calculate_remaining_travel_leave(soldier, current_date=None):
    """محاسبه مرخصی توراهی باقیمانده با توجه به استفاده در هر فصل"""
    if not soldier.dispatch_date or not soldier.is_non_local:
        return 0
    
    if current_date is None:
        current_date = datetime.date.today()
    
    plan = soldier.get_active_non_local_plan()
    if not plan:
        return 0
    
    # محاسبه تعداد فصل‌های کامل و باقیمانده
    total_service_days = (current_date - soldier.dispatch_date).days
    complete_quarters = total_service_days // 90
    remaining_days = total_service_days % 90
    
    total_travel_days = complete_quarters * plan.travel_leave_days_per_season
    if remaining_days > 0:
        # محاسبه نسبی برای روزهای باقیمانده
        travel_days_ratio = Decimal(str(plan.travel_leave_days_per_season)) / 90
        partial_travel_days = (travel_days_ratio * remaining_days).quantize(Decimal('0.01'), rounding=ROUND_DOWN)
        total_travel_days += partial_travel_days
    
    used_travel_days = soldier.leave_set.filter(
        use_travel_leave=True
    ).aggregate(total=Sum('travel_days_count'))['total'] or 0
    
    return max(0, total_travel_days - used_travel_days)

def calculate_sick_leave_excess(soldier, year_start_date=None):
    """محاسبه مازاد مرخصی استعلاجی در یک سال خدمتی"""
    if not soldier.dispatch_date:
        return 0
    
    if year_start_date is None:
        year_start_date = soldier.dispatch_date
    
    year_end_date = year_start_date + relativedelta(years=1)
    config = soldier.systemconfiguration.get_solo()
    
    sick_leaves = soldier.leave_set.filter(
        leave_type='SIC',
        start_date__gte=year_start_date,
        start_date__lt=year_end_date
    )
    
    total_sick_days = sum((leave.end_date - leave.start_date).days + 1 for leave in sick_leaves)
    excess_days = max(0, total_sick_days - config.max_sick_leave_days_per_year)
    
    return excess_days