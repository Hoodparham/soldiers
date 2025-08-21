# soldiers/models.py (نسخه نهایی با الگوریتم صحیح محاسبه تاریخ)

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
    class MilitaryRank(models.TextChoices):
        PRIVATE = 'PVT', 'سرباز'
        PRIVATE_FIRST_CLASS = 'PFC', 'سرباز یکم'
        CORPORAL = 'CPL', 'سرجوخه'
        SERGEANT = 'SGT', 'گروهبان سوم'

    first_name = models.CharField(max_length=100, verbose_name="نام")
    last_name = models.CharField(max_length=100, verbose_name="نام خانوادگی")
    father_name = models.CharField(max_length=100, verbose_name="نام پدر")
    national_id = models.CharField(max_length=10, unique=True, verbose_name="شماره ملی")
    shenasnameh_id = models.CharField(max_length=10, blank=True, verbose_name="شماره شناسنامه", help_text="در صورتی که با شماره ملی یکسان است، خالی بگذارید.")
    birth_date = models.DateField(verbose_name="تاریخ تولد")
    birth_place = models.CharField(max_length=150, verbose_name="محل تولد")
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True, verbose_name="عکس پرسنلی")
    marital_status = models.CharField(max_length=10, choices=MaritalStatus.choices, default=MaritalStatus.SINGLE, verbose_name="وضعیت تاهل")
    education = models.CharField(max_length=2, choices=EducationLevel.choices, default=EducationLevel.DIPLOMA, verbose_name="مدرک تحصیلی")
    has_drivers_license = models.BooleanField(default=False, verbose_name="دارای گواهینامه رانندگی")
    skills = models.TextField(blank=True, null=True, verbose_name="مهارت‌های شغلی", help_text="هر مهارت را در یک خط جدید بنویسید.")
    file_number = models.CharField(max_length=50, blank=True, null=True, verbose_name="شماره پرونده")
    status = models.CharField(max_length=3, choices=SoldierStatus.choices, default=SoldierStatus.ACTIVE, verbose_name="وضعیت خدمتی")
    rank = models.CharField(max_length=3, choices=MilitaryRank.choices, default=MilitaryRank.PRIVATE, verbose_name="درجه")
    dispatch_date = models.DateField(verbose_name="تاریخ اعزام به خدمت")
    training_center = models.CharField(max_length=200, blank=True, verbose_name="مرکز آموزشی")
    current_unit = models.CharField(max_length=200, verbose_name="یگان فعلی")
    distance_from_home_km = models.PositiveIntegerField(default=0, verbose_name="فاصله از منزل (کیلومتر)")
    is_manually_set_non_local = models.BooleanField(default=False, verbose_name="غیر بومی دستی (جهت بهره‌مندی از کسر خدمت)")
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
        """محاسبه تاریخ ترخیص نهایی بر اساس الگوریتم دو مرحله‌ای (اول ماه، سپس روز) با استفاده از منطق تقویم شمسی"""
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
        
        # محاسبه دستی ماه و سال جدید در سیستم شمسی
        new_year = start_jalali.year + (start_jalali.month + total_months_adj - 1) // 12
        new_month = (start_jalali.month + total_months_adj - 1) % 12 + 1
        new_day = start_jalali.day
        
        # اطمینان از اینکه روز در ماه جدید معتبر است (برای ماه اسفند)
        try:
            intermediate_jalali_date = jdatetime.date(new_year, new_month, new_day)
        except ValueError:
            # اگر روز نامعتبر بود (مثلا ۳۰ اسفند در سال غیر کبیسه)، به آخرین روز ماه می‌رویم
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
    def service_days_so_far(self):
        if not self.dispatch_date: return 0
        return (datetime.date.today() - self.dispatch_date).days

    @property
    def entitled_leave_allowance(self):
        return (self.service_days_so_far / 30) * 2.5

    @property
    def remaining_entitled_leave(self):
        return self.entitled_leave_allowance - self.total_entitled_leave_used

    @property
    def total_reduction_days(self):
        total_days = 0
        reduction_types = [ServiceAdjustment.AdjustmentType.BASIJ_REDUCTION, ServiceAdjustment.AdjustmentType.FATHER_SERVICE_REDUCTION]
        adjustments = self.adjustments.filter(adjustment_type__in=reduction_types)
        for adj in adjustments:
            total_days += (adj.months * 30) + adj.days
        return total_days

    @property
    def total_addition_days(self):
        total_days = 0
        addition_types = [ServiceAdjustment.AdjustmentType.DISCIPLINARY_ADDITION, ServiceAdjustment.AdjustmentType.AWOL_ADDITION]
        adjustments = self.adjustments.filter(adjustment_type__in=addition_types)
        for adj in adjustments:
            total_days += (adj.months * 30) + adj.days
        return total_days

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
# مدل تعطیلات رسمی (Holiday)
# ===============================================================
class Holiday(models.Model):
    date = models.DateField(unique=True, verbose_name="تاریخ تعطیلی")
    description = models.CharField(max_length=200, verbose_name="مناسبت")
    def __str__(self):
        return f"{self.date.strftime('%Y-%m-%d')} - {self.description}"
    class Meta:
        verbose_name = "تعطیلی رسمی"
        verbose_name_plural = "تقویم تعطیلات رسمی"
        ordering = ['date']

# ===============================================================
# مدل مرخصی‌ها (Leave)
# ===============================================================
class Leave(models.Model):
    class LeaveType(models.TextChoices):
        ENTITLED = 'ENT', 'استحقاقی'
        INCENTIVE = 'INC', 'تشویقی'
        SICK = 'SIC', 'استعلاجی'
        OTHER = 'OTH', 'سایر'
    leave_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="شناسه یکتا مرخصی")
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='leave_set', verbose_name="سرباز")
    leave_type = models.CharField(max_length=3, choices=LeaveType.choices, default=LeaveType.ENTITLED, verbose_name="نوع مرخصی")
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
        if self.start_date and self.end_date and self.start_date <= self.end_date:
            total_days = (self.end_date - self.start_date).days + 1
            leave_dates = [self.start_date + datetime.timedelta(days=i) for i in range(total_days)]
            official_holidays_in_range = set(Holiday.objects.filter(date__in=leave_dates).values_list('date', flat=True))
            non_working_days_count = 0
            for day in leave_dates:
                j_day = jdatetime.date.fromgregorian(date=day)
                if j_day.weekday() == 6 or day in official_holidays_in_range:
                    non_working_days_count += 1
            self.holiday_days_count = non_working_days_count
            remaining_work_days = total_days - self.holiday_days_count
            remaining_work_days -= self.incentive_days_used
            self.travel_days_count = 0
            if self.use_travel_leave:
                plan = self.soldier.get_active_non_local_plan()
                if plan:
                    eligible_travel_days = plan.travel_leave_days_per_season
                    self.travel_days_count = min(max(0, remaining_work_days), eligible_travel_days)
            self.entitled_days_used = total_days - self.holiday_days_count - self.incentive_days_used - self.travel_days_count
            self.entitled_days_used = max(0, self.entitled_days_used)
        else:
            self.entitled_days_used = 0
            self.holiday_days_count = 0
            self.travel_days_count = 0
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "مرخصی"
        verbose_name_plural = "مرخصی‌ها"
        ordering = ['-start_date']

# ===============================================================
# مدل تنظیمات کلی سیستم (SystemConfiguration)
# ===============================================================
class SystemConfiguration(SingletonModel):
    local_residence_max_km = models.PositiveIntegerField(default=50, verbose_name="حداکثر مسافت برای بومی بودن (کیلومتر)")
    base_service_duration_months = models.PositiveIntegerField(default=21, verbose_name="مدت خدمت پایه (ماه)")
    married_soldier_reduction_months = models.PositiveIntegerField(default=2, verbose_name="کسر خدمت تاهل (ماه)")
    non_local_reduction_months = models.PositiveIntegerField(default=0, verbose_name="کسر خدمت مناطق غیربومی (ماه)")
    def __str__(self):
        return "تنظیمات سیستم"
    class Meta:
        verbose_name = "تنظیمات سیستم"

# ===============================================================
# مدل برای ثبت تغییرات مدت خدمت (کسر یا اضافه)
# ===============================================================
class ServiceAdjustment(models.Model):
    class AdjustmentType(models.TextChoices):
        BASIJ_REDUCTION = 'BR', 'کسر خدمت بسیج'
        FATHER_SERVICE_REDUCTION = 'FR', 'کسر خدمت جبهه پدر'
        DISCIPLINARY_ADDITION = 'DA', 'اضافه خدمت انضباطی'
        AWOL_ADDITION = 'AA', 'اضافه خدمت غیبت'
        OTHER = 'OT', 'سایر موارد'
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

# ===============================================================
# مدل برای ثبت دوره‌های غیبت سربازان
# ===============================================================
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
                penalty_days = absence_days * 3
                ServiceAdjustment.objects.create(
                    soldier=self.soldier,
                    adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
                    days=penalty_days,
                    reason=f"جریمه غیبت از تاریخ {self.start_date.strftime('%Y-%m-%d')} تا {self.end_date.strftime('%Y-%m-%d')}"
                )
    class Meta:
        verbose_name = "غیبت"
        verbose_name_plural = "غیبت‌ها"
        ordering = ['-start_date']

# ===============================================================
# مدل برای تعریف طرح‌های مرخصی توراهی غیربومی بر اساس مسافت
# ===============================================================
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
