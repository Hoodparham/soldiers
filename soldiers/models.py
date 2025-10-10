# تنظیمات نمایش فیلدها برای پروفایل و خلاصه پرونده و گزارش
from django.db import models
from django.contrib.postgres.fields import ArrayField

class DisplaySettings(models.Model):
    profile_fields = models.TextField(blank=True, verbose_name="فیلدهای پروفایل")
    summary_fields = models.TextField(blank=True, verbose_name="فیلدهای خلاصه پرونده")
    report_fields = models.TextField(blank=True, verbose_name="فیلدهای گزارش دلخواه")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "تنظیمات نمایش فیلدها"
# soldiers/models.py (نسخه نهایی با الگوریتم دقیق محاسبه مرخصی استحقاقی)

import datetime
import uuid
import jdatetime
from django.db import models
from django.core.exceptions import ValidationError
from .utils import is_valid_iranian_national_id
from solo.models import SingletonModel
from dateutil.relativedelta import relativedelta
from django.db.models import Sum

# ===============================================================
# مدل سرباز (Soldier)
# ===============================================================
class Soldier(models.Model):
    class SoldierStatus(models.TextChoices):
        ACTIVE = 'ACT', 'در حال خدمت'
        DISCHARGED = 'DIS', 'ترخیص شده'
    
    class MaritalStatus(models.TextChoices):
        SINGLE = 'SINGLE', 'مجرد'
        MARRIED = 'MARRIED', 'متاهل'
    
    class EducationLevel(models.TextChoices):
        UNDER_DIPLOMA = 'UD', 'زیر دیپلم'
        DIPLOMA = 'DI', 'دیپلم'
        ASSOCIATE = 'AS', 'کاردانی'
        BACHELOR = 'BA', 'کارشناسی'
        MASTER = 'MA', 'کارشناسی ارشد'
        PHD = 'PH', 'دکتری'
        
    class JobSkillLevel(models.TextChoices):
        NONE = 'NO', 'بدون مهارت'
        BASIC = 'BA', 'مهارت پایه'
        INTERMEDIATE = 'IN', 'مهارت متوسط'
        ADVANCED = 'AD', 'مهارت پیشرفته'
        EXPERT = 'EX', 'مهارت تخصصی'
    class MilitaryRank(models.TextChoices):
        PRIVATE = 'PVT', 'سرباز'
        PRIVATES_SECOND_CLASS = 'PVTS2', 'سرباز دوم'
        PRIVATE_FIRST_CLASS = 'PVTS1', 'سرباز یکم'        
        CORPORAL = 'CORPL', 'سرجوخه'
        SERGEANT_THIRD_CLASS = 'SGNT3', 'گروهبان سوم'
        SERGEANT_SECOND_CLASS = 'SGNT2', 'گروهبان دوم'        
        SERGEANT_FIRST_CLASS = 'SGNT1', 'گروهبان یکم'
        LIEUTENANT_THIRD_CLASS = 'LTNT3', 'ستوان سوم'
        LIEUTENANT_SECOND_CLASS = 'LTNT2', 'ستوان دوم'
        LIEUTENANT_FIRST_CLASS = 'LTNT1' , 'ستوان یکم'
        RAZMYAR = 'RZMY1' , 'رزمیار'
        RAZMAVAR = 'RZMAV1' , 'رزم آور'


    # اطلاعات شناسنامه‌ای
    first_name = models.CharField(max_length=100, verbose_name="نام")
    last_name = models.CharField(max_length=100, verbose_name="نام خانوادگی")
    father_name = models.CharField(max_length=100, verbose_name="نام پدر")
    national_id = models.CharField(max_length=10, unique=True, verbose_name="شماره ملی")
    shenasnameh_id = models.CharField(max_length=10, blank=True, verbose_name="شماره شناسنامه", help_text="در صورتی که با شماره ملی یکسان است، خالی بگذارید.")
    birth_date = models.DateField(verbose_name="تاریخ تولد")
    birth_place = models.CharField(max_length=150, verbose_name="محل تولد")
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True, verbose_name="عکس پرسنلی")

    # اطلاعات تماس
    mobile_number = models.CharField(max_length=11, blank=True, null=True, verbose_name="شماره موبایل", help_text="مثال: 09123456789")
    home_address = models.TextField(blank=True, null=True, verbose_name="آدرس منزل")
    emergency_contact = models.CharField(max_length=11, blank=True, null=True, verbose_name="شماره تماس بستگان")
    bank_account_number = models.CharField(max_length=30, blank=True, null=True, verbose_name="شماره حساب بانکی")

    # اطلاعات مهارتی
    education = models.CharField(max_length=2, choices=EducationLevel.choices, default=EducationLevel.DIPLOMA, verbose_name="مدرک تحصیلی")
    has_motorcycle_license = models.BooleanField(default=False, verbose_name="دارای گواهینامه موتور")
    has_drivers_license = models.BooleanField(default=False, verbose_name="دارای گواهینامه رانندگی")
    job_skill_level = models.CharField(max_length=2, choices=JobSkillLevel.choices, default=JobSkillLevel.NONE, verbose_name="سطح مهارت شغلی")
    skills = models.TextField(blank=True, null=True, verbose_name="توضیحات مهارت‌های شغلی")

    # اطلاعات سازمانی
    file_number = models.CharField(max_length=50, blank=True, null=True, verbose_name="شماره پرونده")
    status = models.CharField(max_length=3, choices=SoldierStatus.choices, default=SoldierStatus.ACTIVE, verbose_name="وضعیت خدمتی")
    rank = models.CharField(max_length=20, choices=MilitaryRank.choices, default=MilitaryRank.PRIVATE, verbose_name="درجه")
    marital_status = models.CharField(max_length=10, choices=MaritalStatus.choices, default=MaritalStatus.SINGLE, verbose_name="وضعیت تاهل")
    
    # اطلاعات خدمتی
    dispatch_date = models.DateField(verbose_name="تاریخ اعزام اولیه")
    dispatch_location = models.CharField(max_length=200, blank=True, null=True, verbose_name="محل اعزام")
    training_center = models.CharField(max_length=200, blank=True, null=True, verbose_name="یگان آموزشی")
    current_unit_join_date = models.DateField(blank=True, null=True, verbose_name="تاریخ اعزام به یگان فعلی")
    current_unit = models.CharField(max_length=200, verbose_name="یگان خدمتی فعلی")
    current_post = models.CharField(max_length=200, blank=True, null=True, verbose_name="پست فعلی")
    
    # اطلاعات موقعیتی
    distance_from_home_km = models.PositiveIntegerField(default=0, verbose_name="فاصله از منزل (کیلومتر)")
    is_manually_set_non_local = models.BooleanField(default=False, verbose_name="غیر بومی دستی")
    
    # سوابق مرخصی قبلی
    used_entitled_leave_previous = models.IntegerField(default=0, verbose_name="مرخصی استحقاقی استفاده شده (یگان قبل)")
    used_incentive_leave_previous = models.IntegerField(default=0, verbose_name="مرخصی تشویقی استفاده شده (یگان قبل)")
    used_sick_leave_previous = models.IntegerField(default=0, verbose_name="مرخصی استعلاجی استفاده شده (یگان قبل)")

    def __str__(self):
        return f"{self.get_rank_display()} {self.first_name} {self.last_name} - {self.national_id}"

    @property
    def personnel_id(self):
        fn = self.file_number or ''
        nid = self.national_id or ''
        return f"{fn}-{nid}"

    @property
    def is_non_local(self):
        config = SystemConfiguration.get_solo()
        return (self.distance_from_home_km > config.local_residence_max_km) or self.is_manually_set_non_local

    def get_active_non_local_plan(self):
        if self.distance_from_home_km > 0:
            try:
                return NonLocalPlan.objects.get(min_distance_km__lte=self.distance_from_home_km, max_distance_km__gte=self.distance_from_home_km)
            except NonLocalPlan.DoesNotExist:
                return None
        return None

    def has_used_travel_leave_in_season(self, check_date, leave_pk=None):
        jalali_date = jdatetime.date.fromgregorian(date=check_date)
        season_start_month = ((jalali_date.month - 1) // 3) * 3 + 1
        season_start_date = jdatetime.date(jalali_date.year, season_start_month, 1).togregorian()
        if season_start_month + 3 > 12:
            season_end_date = jdatetime.date(jalali_date.year, 12, jdatetime.date.j_days_in_month[11]).togregorian()
        else:
            season_end_date = (jdatetime.date(jalali_date.year, season_start_month + 3, 1) - datetime.timedelta(days=1)).togregorian()
        query = self.leave_set.filter(start_date__range=[season_start_date, season_end_date], use_travel_leave=True)
        if leave_pk:
            query = query.exclude(pk=leave_pk)
        return query.exists()

    @property
    def final_discharge_date(self):
        if not self.dispatch_date: return None
        config = SystemConfiguration.get_solo()
        total_months_adj = config.base_service_duration_months
        if self.marital_status == self.MaritalStatus.MARRIED:
            total_months_adj -= config.married_soldier_reduction_months
        if self.is_non_local:
            total_months_adj -= config.non_local_reduction_months
        total_days_adj = 0
        for adj in self.adjustments.all():
            reduction_types = [ServiceAdjustment.AdjustmentType.BASIJ_REDUCTION, ServiceAdjustment.AdjustmentType.FATHER_SERVICE_REDUCTION]
            if adj.adjustment_type in reduction_types:
                total_months_adj -= adj.months
                total_days_adj -= adj.days
            else:
                total_months_adj += adj.months
                total_days_adj += adj.days
        start_jalali = jdatetime.date.fromgregorian(date=self.dispatch_date)
        new_year = start_jalali.year + (start_jalali.month + total_months_adj - 1) // 12
        new_month = (start_jalali.month + total_months_adj - 1) % 12 + 1
        new_day = start_jalali.day
        try:
            intermediate_jalali_date = jdatetime.date(new_year, new_month, new_day)
        except ValueError:
            last_day_of_month = jdatetime.date.j_days_in_month[new_month-1]
            if new_month == 12 and not jdatetime.date(new_year, 1, 1).isleap():
                last_day_of_month = 29
            intermediate_jalali_date = jdatetime.date(new_year, new_month, last_day_of_month)
        final_jalali_date = intermediate_jalali_date + datetime.timedelta(days=total_days_adj)
        return final_jalali_date.togregorian()

    @property
    def total_service_days(self):
        if not self.dispatch_date: return 0
        total_duration = self.final_discharge_date - self.dispatch_date
        return total_duration.days

    @property
    def remaining_service_days(self):
        if not self.dispatch_date or self.status == self.SoldierStatus.DISCHARGED:
            return "---"
        today = datetime.date.today()
        if today > self.final_discharge_date:
            return "پایان خدمت"
        remaining_duration = self.final_discharge_date - today
        return remaining_duration.days

    @property
    def total_entitled_leave_used(self):
        result = self.leave_set.aggregate(total=Sum('entitled_days_used'))
        return result['total'] or 0

    @property
    def total_incentive_leave_used(self):
        result = self.leave_set.aggregate(total=Sum('incentive_days_used'))
        return result['total'] or 0

    @property
    def effective_service_duration(self):
        """محاسبه مدت خدمت موثر بر حسب ماه و روز"""
        config = SystemConfiguration.get_solo()
        total_months = config.base_service_duration_months
        total_days = 0
        if self.marital_status == self.MaritalStatus.MARRIED:
            total_months -= config.married_soldier_reduction_months
        if self.is_non_local:
            total_months -= config.non_local_reduction_months
        for adj in self.adjustments.all():
            reduction_types = [ServiceAdjustment.AdjustmentType.BASIJ_REDUCTION, ServiceAdjustment.AdjustmentType.FATHER_SERVICE_REDUCTION]
            if adj.adjustment_type in reduction_types:
                total_months -= adj.months
                total_days -= adj.days
            else:
                total_months += adj.months
                total_days += adj.days
        month_from_days = total_days // 30
        remaining_days = total_days % 30
        total_months += month_from_days
        return total_months, remaining_days

    @property
    def entitled_leave_allowance(self):
        """محاسبه کل مرخصی استحقاقی بر اساس مدت خدمت موثر"""
        full_months, remaining_days = self.effective_service_duration
        allowance_from_months = full_months * 2.5
        allowance_from_days = (2.5 / 30) * remaining_days
        return allowance_from_months + allowance_from_days

    @property
    def remaining_entitled_leave(self):
        return self.entitled_leave_allowance - self.total_entitled_leave_used

    @property
    def total_reduction_days(self):
        """محاسبه کل روزهای کسر خدمت"""
        total_days = 0
        reduction_types = [
            ServiceAdjustment.AdjustmentType.BASIJ_REDUCTION,
            ServiceAdjustment.AdjustmentType.FATHER_SERVICE_REDUCTION,
            ServiceAdjustment.AdjustmentType.OTHER_REDUCTION
        ]
        adjustments = self.adjustments.filter(adjustment_type__in=reduction_types)
        for adj in adjustments:
            total_days += (adj.months * 30) + adj.days
        
        # اضافه کردن کسر خدمت‌های سیستمی
        config = SystemConfiguration.get_solo()
        if self.marital_status == self.MaritalStatus.MARRIED:
            total_days += config.married_soldier_reduction_months * 30
        if self.is_non_local:
            total_days += config.non_local_reduction_months * 30
        
        return total_days

    @property
    def total_addition_days(self):
        """محاسبه کل روزهای اضافه خدمت"""
        total_days = 0
        addition_types = [
            ServiceAdjustment.AdjustmentType.DISCIPLINARY_ADDITION,
            ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
            ServiceAdjustment.AdjustmentType.AWOL_GAP,
            ServiceAdjustment.AdjustmentType.SICK_LEAVE_ADDITION,
            ServiceAdjustment.AdjustmentType.OTHER_ADDITION
        ]
        adjustments = self.adjustments.filter(adjustment_type__in=addition_types)
        for adj in adjustments:
            total_days += (adj.months * 30) + adj.days
        return total_days
    
    @property
    def total_leave_days(self):
        """محاسبه کل روزهای مرخصی استفاده شده"""
        return {
            'entitled': self.leave_set.aggregate(
                total=Sum('entitled_days_used'))['total'] or 0,
            'incentive': self.leave_set.aggregate(
                total=Sum('incentive_days_used'))['total'] or 0,
            'travel': self.leave_set.aggregate(
                total=Sum('travel_days_count'))['total'] or 0,
            'sick': self.leave_set.filter(
                leave_type=Leave.LeaveType.SICK).count(),
            'absence': self.leave_set.filter(
                leave_type=Leave.LeaveType.ABSENCE).count()
        }

    @property
    def remaining_entitled_leave(self):
        """محاسبه مرخصی استحقاقی باقیمانده"""
        from .service_calculator import calculate_total_entitled_leave
        total_allowance = calculate_total_entitled_leave(self)
        used_leave = self.total_leave_days['entitled']
        return max(0, total_allowance - used_leave)

    @property
    def remaining_travel_leave(self):
        """محاسبه مرخصی توراهی باقیمانده در فصل جاری"""
        from .service_calculator import calculate_remaining_travel_leave
        return calculate_remaining_travel_leave(self)

    def clean(self):
        super().clean()
        if self.file_number:
            conflicting_soldiers = Soldier.objects.filter(status=self.SoldierStatus.ACTIVE, file_number=self.file_number).exclude(pk=self.pk)
            if conflicting_soldiers.exists():
                raise ValidationError({'file_number': 'این شماره پرونده برای یک سرباز فعال دیگر استفاده شده است.'})
        if self.national_id and not is_valid_iranian_national_id(self.national_id):
            raise ValidationError({'national_id': 'کد ملی وارد شده معتبر نیست. لطفاً آن را بررسی کنید.'})

    def save(self, *args, **kwargs):
        if self.birth_date and self.birth_date.year > 1991 and not self.shenasnameh_id:
            self.shenasnameh_id = self.national_id
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "سرباز"
        verbose_name_plural = "سربازان"
        ordering = ['last_name', 'first_name']

# ===============================================================
# بقیه مدل‌ها (Holiday, Leave, SystemConfiguration, etc.)
# این مدل‌ها بدون تغییر باقی می‌مانند
# ===============================================================

# مدل گزارش دلخواه
class CustomReport(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام گزارش")
    fields = models.JSONField(verbose_name="فیلدهای انتخابی")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
class Holiday(models.Model):
    date = models.DateField(unique=True, verbose_name="تاریخ تعطیلی")
    description = models.CharField(max_length=200, verbose_name="مناسبت")
    def __str__(self):
        return f"{self.date.strftime('%Y-%m-%d')} - {self.description}"
    class Meta:
        verbose_name = "تعطیلی رسمی"
        verbose_name_plural = "تقویم تعطیلات رسمی"
        ordering = ['date']
class Leave(models.Model):
    class LeaveType(models.TextChoices):
        ENTITLED = 'ENT', 'استحقاقی'
        INCENTIVE = 'INC', 'تشویقی'
        SICK = 'SIC', 'استعلاجی'
        ABSENCE = 'ABS', 'غیبت'
        OTHER = 'OTH', 'سایر'
    leave_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="شناسه یکتا مرخصی")
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='leave_set', verbose_name="سرباز")
    leave_type = models.CharField(max_length=20, choices=LeaveType.choices, default=LeaveType.ENTITLED, verbose_name="نوع مرخصی")
    start_date = models.DateField(verbose_name="تاریخ شروع")
    end_date = models.DateField(verbose_name="تاریخ پایان")
    incentive_days_used = models.PositiveIntegerField(default=0, verbose_name="روزهای تشویقی (برای کسر)")
    use_travel_leave = models.BooleanField(default=False, verbose_name="استفاده از مرخصی توراهی فصلی")
    entitled_days_used = models.PositiveIntegerField(default=0, verbose_name="روزهای استحقاقی محاسبه‌شده")
    holiday_days_count = models.PositiveIntegerField(default=0, verbose_name="تعداد روزهای تعطیل در بازه")
    travel_days_count = models.PositiveIntegerField(default=0, verbose_name="تعداد روزهای بین راهی محاسبه شده")
    description = models.TextField(blank=True, null=True, verbose_name="توضیحات / مقصد")
    def __str__(self):
        return f"مرخصی {self.get_leave_type_display()} برای {self.soldier.last_name} ({str(self.leave_id)[:8]})"
    def clean(self):
        super().clean()
        # prevent overlapping leave ranges for the same soldier
        if self.start_date and self.end_date and self.start_date <= self.end_date:
            overlapping = Leave.objects.filter(
                soldier=self.soldier,
                start_date__lte=self.end_date,
                end_date__gte=self.start_date
            )
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            if overlapping.exists():
                # پیام فارسی هنگام تداخل مرخصی
                raise ValidationError({'__all__': 'در این بازه زمانی قبلاً یک رکورد مرخصی ثبت شده است. لطفاً تاریخ مرخصی را اصلاح کنید و مجدداً ارسال نمایید.'})
        if self.use_travel_leave:
            if not self.start_date:
                raise ValidationError("برای استفاده از مرخصی توراهی، تاریخ شروع باید مشخص باشد.")
            plan = self.soldier.get_active_non_local_plan()
            if not plan:
                raise ValidationError({"use_travel_leave": "این سرباز شامل هیچ طرح غیربومی برای مرخصی توراهی نمی‌شود."})
            if self.soldier.has_used_travel_leave_in_season(self.start_date, leave_pk=self.pk):
                raise ValidationError({"use_travel_leave": f"این سرباز قبلاً در این فصل از مرخصی توراهی خود استفاده کرده است."})
    def save(self, *args, **kwargs):
        self.full_clean()

        if not (self.start_date and self.end_date and self.start_date <= self.end_date):
            self.entitled_days_used = 0
            self.holiday_days_count = 0
            self.travel_days_count = 0
            super().save(*args, **kwargs)
            return

        config = SystemConfiguration.get_solo()
        total_days = (self.end_date - self.start_date).days + 1
        leave_dates = [self.start_date + datetime.timedelta(days=i) for i in range(total_days)]

        # محاسبه روزهای تعطیل
        if self.leave_type not in [self.LeaveType.SICK, self.LeaveType.ABSENCE]:
            official_holidays = set(Holiday.objects.filter(date__in=leave_dates).values_list('date', flat=True))
            self.holiday_days_count = sum(1 for day in leave_dates if 
                jdatetime.date.fromgregorian(date=day).weekday() == 6 or day in official_holidays)
        else:
            self.holiday_days_count = 0

        remaining_days = total_days - self.holiday_days_count

        # محاسبه روزهای تشویقی
        if self.leave_type == self.LeaveType.INCENTIVE:
            if self.incentive_days_used > config.max_incentive_leave_days_per_year:
                raise ValidationError("تعداد روزهای تشویقی بیشتر از حد مجاز سالانه است.")
            self.entitled_days_used = 0
            self.travel_days_count = 0
        
        # محاسبه روزهای مرخصی توراهی
        elif self.use_travel_leave and self.leave_type == self.LeaveType.ENTITLED:
            plan = self.soldier.get_active_non_local_plan()
            if not plan:
                raise ValidationError("سرباز مشمول طرح مرخصی توراهی نیست.")
            
            if self.soldier.has_used_travel_leave_in_season(self.start_date, self.pk):
                raise ValidationError("در این فصل قبلاً از مرخصی توراهی استفاده شده است.")
            
            remaining_days -= self.incentive_days_used
            self.travel_days_count = min(remaining_days, plan.travel_leave_days_per_season)
            self.entitled_days_used = remaining_days - self.travel_days_count
        
        # محاسبه روزهای استعلاجی
        elif self.leave_type == self.LeaveType.SICK:
            self.entitled_days_used = 0
            self.travel_days_count = 0
            
            # حذف غیبت‌های همزمان در صورت وجود
            overlapping_absences = Absence.objects.filter(
                soldier=self.soldier,
                start_date__lte=self.end_date,
                end_date__gte=self.start_date
            )
            if overlapping_absences.exists():
                overlapping_absences.delete()
        
        # محاسبه روزهای غیبت
        elif self.leave_type == self.LeaveType.ABSENCE:
            self.entitled_days_used = 0
            self.travel_days_count = 0
            
            # ایجاد خلع و اضافه خدمت غیبت
            ServiceAdjustment.objects.create(
                soldier=self.soldier,
                adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_GAP,
                days=total_days,
                reason=f"خلع ناشی از غیبت از تاریخ {self.start_date} تا {self.end_date}"
            )
            
            ServiceAdjustment.objects.create(
                soldier=self.soldier,
                adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
                days=total_days * config.absence_penalty_multiplier,
                reason=f"اضافه خدمت ناشی از غیبت از تاریخ {self.start_date} تا {self.end_date}"
            )
        
        # محاسبه روزهای استحقاقی عادی
        else:
            remaining_days -= self.incentive_days_used
            self.entitled_days_used = remaining_days
            self.travel_days_count = 0

        super().save(*args, **kwargs)

        # به‌روزرسانی خلع استعلاجی پس از ذخیره
        if self.leave_type == self.LeaveType.SICK:
            self.recalculate_sick_leave_additions()

    def recalculate_sick_leave_additions(self):
        """
        محاسبه و ثبت اضافه خدمت ناشی از مرخصی استعلاجی بیش از حد مجاز.
        این متد تمام مرخصی‌های استعلاجی سرباز را بررسی کرده و به ازای هر سال خدمتی،
        در صورتی که مجموع مرخصی‌ها از 30 روز بیشتر شود، خلع ثبت می‌کند.
        """
        soldier = self.soldier
        if not soldier.dispatch_date:
            return

        # حذف خلع‌های استعلاجی قبلی برای محاسبه مجدد
        ServiceAdjustment.objects.filter(
            soldier=soldier,
            adjustment_type=ServiceAdjustment.AdjustmentType.SICK_LEAVE_ADDITION
        ).delete()

        all_sick_leaves = Leave.objects.filter(
            soldier=soldier,
            leave_type=self.LeaveType.SICK
        ).order_by('start_date')

        if not all_sick_leaves.exists():
            return

        # دسته‌بندی مرخصی‌ها بر اساس سال خدمتی
        leaves_by_service_year = {}
        for leave in all_sick_leaves:
            if not leave.start_date:
                continue
            
            # محاسبه سال خدمتی
            service_year = (leave.start_date.year - soldier.dispatch_date.year)
            if leave.start_date.month < soldier.dispatch_date.month or \
               (leave.start_date.month == soldier.dispatch_date.month and leave.start_date.day < soldier.dispatch_date.day):
                service_year -= 1
            
            if service_year not in leaves_by_service_year:
                leaves_by_service_year[service_year] = []
            
            leaves_by_service_year[service_year].append(leave)

        # محاسبه خلع برای هر سال خدمتی
        for year, leaves in leaves_by_service_year.items():
            total_sick_days_in_year = sum([(l.end_date - l.start_date).days + 1 for l in leaves if l.start_date and l.end_date])
            
            if total_sick_days_in_year > 30:
                excess_days = total_sick_days_in_year - 30
                
                # ایجاد رکورد خلع
                ServiceAdjustment.objects.create(
                    soldier=soldier,
                    adjustment_type=ServiceAdjustment.AdjustmentType.SICK_LEAVE_ADDITION,
                    days=excess_days,
                    reason=f"خلع ناشی از استعلاجی مازاد بر 30 روز در سال خدمتی {year + 1}"
                )

    class Meta:
        verbose_name = "مرخصی"
        verbose_name_plural = "مرخصی‌ها"
        ordering = ['-start_date']
class SystemConfiguration(SingletonModel):
    base_service_duration_months = models.PositiveIntegerField(default=21, verbose_name="طول خدمت عادی (ماه)")
    local_residence_max_km = models.PositiveIntegerField(default=200, verbose_name="حداقل فاصله محل زندگی تا محل خدمت جهت غیر بومی (کیلومتر)")
    non_local_reduction_months = models.PositiveIntegerField(default=3, verbose_name="کسر خدمت غیر بومی (ماه)")
    married_soldier_reduction_months = models.PositiveIntegerField(default=2, verbose_name="کسر خدمت متاهلی (ماه)")
    max_sick_leave_days_per_year = models.PositiveIntegerField(default=30, verbose_name="حداکثر مرخصی استعلاجی مجاز سالانه (روز)")
    max_incentive_leave_days_per_year = models.PositiveIntegerField(default=30, verbose_name="حداکثر مرخصی تشویقی قابل اخذ سالانه (روز)")
    absence_penalty_multiplier = models.PositiveIntegerField(default=2, verbose_name="ضریب اضافه خدمت غیبت")
    entitled_leave_days_per_month = models.DecimalField(max_digits=4, decimal_places=2, default=2.5, verbose_name="تعداد روز مرخصی استحقاقی در ماه")
    training_period_months = models.PositiveIntegerField(default=2, verbose_name="مدت دوره آموزشی (ماه)")
    exclude_training_period_from_leave = models.BooleanField(default=False, verbose_name="عدم احتساب دوره آموزشی در محاسبه مرخصی استحقاقی")
    
    def __str__(self):
        return "تنظیمات سیستم"
    
    class Meta:
        verbose_name = "تنظیمات سیستم"
class ServiceAdjustment(models.Model):
    class AdjustmentType(models.TextChoices):
        # کسر خدمت‌ها
        BASIJ_REDUCTION = 'BR', 'کسر خدمت بسیج'
        FATHER_SERVICE_REDUCTION = 'FR', 'کسر خدمت جبهه پدر'
        OTHER_REDUCTION = 'OR', 'سایر کسر خدمت‌ها'
        
        # اضافه خدمت‌ها
        DISCIPLINARY_ADDITION = 'DA', 'اضافه خدمت انضباطی'
        AWOL_ADDITION = 'AA', 'اضافه خدمت غیبت'
        AWOL_GAP = 'AG', 'خلع ناشی از غیبت'
        SICK_LEAVE_ADDITION = 'SA', 'خلع ناشی از استعلاجی'
        OTHER_ADDITION = 'OA', 'سایر اضافه خدمت‌ها'
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='adjustments', verbose_name="سرباز")
    adjustment_type = models.CharField(max_length=2, choices=AdjustmentType.choices, verbose_name="نوع تغییر")
    months = models.PositiveIntegerField(default=0, verbose_name="مقدار (ماه)")
    days = models.PositiveIntegerField(default=0, verbose_name="مقدار (روز)")
    reason = models.TextField(verbose_name="علت / شماره نامه")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    def __str__(self):
        return f"{self.get_adjustment_type_display()} برای {self.soldier.last_name} - {self.months} ماه و {self.days} روز"
    class Meta:
        verbose_name = "تغییر مدت خدمت"
        verbose_name_plural = "تغییرات مدت خدمت"
        ordering = ['-created_at']
class Absence(models.Model):
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='absences', verbose_name="سرباز")
    start_date = models.DateField(verbose_name="تاریخ شروع غیبت")
    end_date = models.DateField(verbose_name="تاریخ پایان غیبت")
    reason = models.TextField(blank=True, null=True, verbose_name="توضیحات")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")
    def __str__(self):
        return f"غیبت برای {self.soldier.last_name} از {self.start_date} تا {self.end_date}"
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            if self.start_date and self.end_date and self.start_date <= self.end_date:
                absence_days = (self.end_date - self.start_date).days + 1
                # جریمه غیبت دیگر به صورت خودکار ثبت نمی‌شود
                # penalty_days = absence_days * 3
                # ServiceAdjustment.objects.create(
                #     soldier=self.soldier,
                #     adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
                #     days=penalty_days,
                #     reason=f"جریمه غیبت از تاریخ {self.start_date.strftime('%Y-%m-%d')} تا {self.end_date.strftime('%Y-%m-%d')}"
                # )
    
    def delete(self, *args, **kwargs):
        # قبل از حذف غیبت، اضافه خدمت مربوط به آن را نیز حذف می‌کنیم
        # این کار برای جلوگیری از باقی ماندن جریمه‌های نامرتبط است
        related_adjustments = ServiceAdjustment.objects.filter(
            soldier=self.soldier,
            adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
            reason__icontains=f"جریمه غیبت از تاریخ {self.start_date.strftime('%Y-%m-%d')}"
        )
        related_adjustments.delete()
        super().delete(*args, **kwargs)

    class Meta:
        verbose_name = "غیبت"
        verbose_name_plural = "غیبت‌ها"
        ordering = ['-start_date']
class NonLocalPlan(models.Model):
    name = models.CharField(max_length=100, verbose_name="نام طرح")
    min_distance_km = models.PositiveIntegerField(verbose_name="حداقل فاصله (کیلومتر)")
    max_distance_km = models.PositiveIntegerField(verbose_name="حداکثر فاصله (کیلومتر)")
    travel_leave_days_per_season = models.PositiveIntegerField(default=2, verbose_name="مرخصی توراهی در هر فصل (روز)")
    def __str__(self):
        return f"{self.name} ({self.min_distance_km}km - {self.max_distance_km}km)"
    class Meta:
        verbose_name = "طرح مرخصی توراهی"
        verbose_name_plural = "طرح‌های مرخصی توراهی"
        ordering = ['min_distance_km']
