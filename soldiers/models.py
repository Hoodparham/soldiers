# soldiers/models.py (نسخه نهایی کامل بر اساس الگوریتم جدید)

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

    # --- بخش ۱: اطلاعات شناسنامه‌ای ---
    first_name = models.CharField(max_length=100, verbose_name="نام")
    last_name = models.CharField(max_length=100, verbose_name="نام خانوادگی")
    father_name = models.CharField(max_length=100, verbose_name="نام پدر")
    national_id = models.CharField(max_length=10, unique=True, verbose_name="شماره ملی")
    birth_date = models.DateField(verbose_name="تاریخ تولد")
    birth_place = models.CharField(max_length=150, verbose_name="محل تولد")
    profile_picture = models.ImageField(upload_to='profile_pics/', blank=True, null=True, verbose_name="عکس پرسنلی")
    marital_status = models.CharField(max_length=10, choices=MaritalStatus.choices, default=MaritalStatus.SINGLE, verbose_name="وضعیت تاهل")
    
    # --- بخش ۲: اطلاعات تماس ---
    phone_number = models.CharField(max_length=15, blank=True, verbose_name="شماره موبایل سرباز")
    address = models.TextField(blank=True, null=True, verbose_name="آدرس منزل")
    relative_phone_number = models.CharField(max_length=15, blank=True, verbose_name="شماره موبایل بستگان")

    # --- بخش ۳: اطلاعات مهارتی ---
    education = models.CharField(max_length=2, choices=EducationLevel.choices, default=EducationLevel.DIPLOMA, verbose_name="مدرک تحصیلی")
    has_drivers_license = models.BooleanField(default=False, verbose_name="دارای گواهینامه رانندگی")
    skills = models.TextField(blank=True, null=True, verbose_name="مهارت‌های شغلی")
    
    # --- بخش ۴: اطلاعات سازمانی ---
    file_number = models.CharField(max_length=50, blank=True, null=True, verbose_name="شماره پرونده")
    status = models.CharField(max_length=3, choices=SoldierStatus.choices, default=SoldierStatus.ACTIVE, verbose_name="وضعیت خدمتی")
    rank = models.CharField(max_length=3, choices=MilitaryRank.choices, default=MilitaryRank.PRIVATE, verbose_name="درجه")
    dispatch_date = models.DateField(verbose_name="تاریخ اعزام اولیه")
    deployment_unit_date = models.DateField(null=True, blank=True, verbose_name="تاریخ اعزام به یگان خدمتی")
    training_center = models.CharField(max_length=200, blank=True, verbose_name="محل یگان آموزشی")
    current_unit = models.CharField(max_length=200, verbose_name="یگان خدمت فعلی")
    current_post = models.CharField(max_length=200, blank=True, verbose_name="پست فعلی")
    distance_from_home_km = models.PositiveIntegerField(default=0, verbose_name="فاصله از منزل (کیلومتر)")
    manual_service_addition_months = models.PositiveIntegerField(default=0, verbose_name="اضافه خدمت دفترچه‌ای (ماه)")

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    # --- متدهای محاسباتی و هوشمند ---
    def get_sick_leave_usage_by_service_year(self):
        """میزان استفاده از مرخصی استعلاجی را به تفکیک سال خدمتی محاسبه می‌کند"""
        if not self.dispatch_date:
            return {}
        
        usage = {}
        sick_leaves = self.leave_set.filter(primary_type='SICK')
        
        for leave in sick_leaves:
            # محاسبه سال خدمتی برای تاریخ شروع مرخصی
            service_year = (leave.start_date.year - self.dispatch_date.year) + 1
            if service_year not in usage:
                usage[service_year] = 0
            
            # محاسبه روزهای استعلاجی در این برگه مرخصی
            duration = (leave.end_date - leave.start_date).days + 1
            usage[service_year] += duration
            
        return usage

    @property
    def sick_leave_penalty_days(self):
        """محاسبه خلا استعلاجی (تعداد روزهای مازاد بر سقف مجاز سالانه)"""
        config = SystemConfiguration.get_solo()
        usage_per_year = self.get_sick_leave_usage_by_service_year()
        total_penalty = 0
        
        for year, used_days in usage_per_year.items():
            if used_days > config.sick_leave_allowance_per_year:
                total_penalty += (used_days - config.sick_leave_allowance_per_year)
                
        return total_penalty

    @property
    def final_discharge_date(self):
        if not self.dispatch_date: return None
        config = SystemConfiguration.get_solo()
        
        # شروع با تاریخ اعزام
        final_date = self.dispatch_date
        
        # 1. اضافه کردن مدت خدمت پایه و اضافه خدمت دفترچه‌ای
        total_base_months = config.base_service_duration_months + self.manual_service_addition_months
        final_date += relativedelta(months=total_base_months)
        
        # 2. کسر خدمت‌های ماهانه
        total_reduction_months = 0
        if self.marital_status == self.MaritalStatus.MARRIED:
            total_reduction_months += config.married_soldier_reduction_months
        if self.distance_from_home_km > config.local_residence_max_km:
            total_reduction_months += config.non_local_reduction_months
        final_date -= relativedelta(months=total_reduction_months)
        
        # 3. اعمال تمام کسر و اضافه خدمت‌های روزانه
        total_day_adjustment = self.sick_leave_penalty_days
        
        reduction_types = [ServiceAdjustment.AdjustmentType.BASIJ_REDUCTION, ServiceAdjustment.AdjustmentType.FATHER_SERVICE_REDUCTION, ServiceAdjustment.AdjustmentType.OTHER_REDUCTION]
        addition_types = [ServiceAdjustment.AdjustmentType.DISCIPLINARY_ADDITION, ServiceAdjustment.AdjustmentType.AWOL_ADDITION]

        for adj in self.adjustments.all():
            adj_days = (adj.months * 30) + adj.days
            if adj.adjustment_type in reduction_types:
                total_day_adjustment -= adj_days
            elif adj.adjustment_type in addition_types:
                total_day_adjustment += adj_days
                
        final_date += relativedelta(days=total_day_adjustment)
        
        return final_date

    def clean(self):
        super().clean()
        if self.file_number:
            conflicting_soldiers = Soldier.objects.filter(status=self.SoldierStatus.ACTIVE, file_number=self.file_number).exclude(pk=self.pk)
            if conflicting_soldiers.exists():
                raise ValidationError({'file_number': 'این شماره پرونده برای یک سرباز فعال دیگر استفاده شده است.'})
        if self.national_id and not is_valid_iranian_national_id(self.national_id):
            raise ValidationError({'national_id': 'کد ملی وارد شده معتبر نیست. لطفاً آن را بررسی کنید.'})

    class Meta:
        verbose_name = "سرباز"
        verbose_name_plural = "سربازان"
        ordering = ['last_name', 'first_name']

# ===============================================================
# مدل تنظیمات کلی سیستم (SystemConfiguration)
# ===============================================================
class SystemConfiguration(SingletonModel):
    base_service_duration_months = models.PositiveIntegerField(default=21, verbose_name="مدت خدمت پایه (ماه)")
    local_residence_max_km = models.PositiveIntegerField(default=200, verbose_name="حداقل فاصله برای غیربومی بودن (کیلومتر)")
    non_local_reduction_months = models.PositiveIntegerField(default=3, verbose_name="کسر خدمت غیربومی (ماه)")
    married_soldier_reduction_months = models.PositiveIntegerField(default=2, verbose_name="کسر خدمت تاهل (ماه)")
    sick_leave_allowance_per_year = models.PositiveIntegerField(default=30, verbose_name="سقف مرخصی استعلاجی در سال (روز)")
    incentive_leave_allowance_per_year = models.PositiveIntegerField(default=30, verbose_name="سقف مرخصی تشویقی در سال (روز)")

    def __str__(self):
        return "تنظیمات سیستم"
    class Meta:
        verbose_name = "تنظیمات سیستم"

# ===============================================================
# مدل مرخصی‌ها (Leave)
# ===============================================================
class Leave(models.Model):
    class PrimaryType(models.TextChoices):
        ENTITLED = 'ENT', 'استحقاقی (با تمام جزئیات)'
        SICK = 'SIC', 'استعلاجی (کل بازه)'
        ABSENCE = 'ABS', 'غیبت (کل بازه)'

    leave_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="شناسه یکتا مرخصی")
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='leave_set', verbose_name="سرباز")
    primary_type = models.CharField(max_length=3, choices=PrimaryType.choices, default=PrimaryType.ENTITLED, verbose_name="نوع اصلی مرخصی")
    start_date = models.DateField(verbose_name="تاریخ شروع")
    end_date = models.DateField(verbose_name="تاریخ پایان")
    
    # فیلدهای مربوط به مرخصی استحقاقی
    applied_incentive_days = models.PositiveIntegerField(default=0, verbose_name="روزهای تشویقی اعمال شده")
    applied_sick_days = models.PositiveIntegerField(default=0, verbose_name="روزهای استعلاجی اعمال شده")
    use_travel_leave = models.BooleanField(default=False, verbose_name="استفاده از مرخصی توراهی فصلی")
    
    # فیلدهای محاسباتی (فقط خواندنی)
    total_days = models.PositiveIntegerField(default=0, editable=False, verbose_name="کل روزهای بازه")
    holiday_days = models.PositiveIntegerField(default=0, editable=False, verbose_name="روزهای تعطیل")
    travel_days = models.PositiveIntegerField(default=0, editable=False, verbose_name="روزهای توراهی")
    final_entitled_days = models.PositiveIntegerField(default=0, editable=False, verbose_name="استحقاقی مصرف شده نهایی")

    def __str__(self):
        return f"مرخصی {self.get_primary_type_display()} برای {self.soldier} از {self.start_date}"

    def clean(self):
        super().clean()
        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValidationError("تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد.")
            overlaps = Leave.objects.filter(soldier=self.soldier, start_date__lte=self.end_date, end_date__gte=self.start_date).exclude(pk=self.pk)
            if overlaps.exists():
                raise ValidationError("در این بازه برای سرباز موردنظر مرخصی دیگری ثبت شده است.")

    def save(self, *args, **kwargs):
        self.total_days = (self.end_date - self.start_date).days + 1
        
        if self.primary_type in [self.PrimaryType.SICK, self.PrimaryType.ABSENCE]:
            self.holiday_days = 0
            self.travel_days = 0
            self.final_entitled_days = 0
        else: # اگر نوع مرخصی استحقاقی بود
            leave_dates = [self.start_date + datetime.timedelta(days=i) for i in range(self.total_days)]
            official_holidays = set(Holiday.objects.filter(date__in=leave_dates).values_list('date', flat=True))
            holiday_count = 0
            for day in leave_dates:
                if day.weekday() == 4 or day in official_holidays:
                    holiday_count += 1
            self.holiday_days = holiday_count
            
            self.travel_days = 0
            if self.use_travel_leave:
                # منطق پیچیده توراهی در اینجا پیاده‌سازی می‌شود
                pass # Placeholder for travel leave logic
            
            self.final_entitled_days = self.total_days - self.holiday_days - self.applied_incentive_days - self.applied_sick_days - self.travel_days
            self.final_entitled_days = max(0, self.final_entitled_days)
            
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "مرخصی"
        verbose_name_plural = "مرخصی‌ها"

# ===============================================================
# مدل برای ثبت تغییرات مدت خدمت (کسر یا اضافه)
# ===============================================================
class ServiceAdjustment(models.Model):
    class AdjustmentType(models.TextChoices):
        BASIJ_REDUCTION = 'BR', 'کسر خدمت بسیج'
        FATHER_SERVICE_REDUCTION = 'FR', 'کسر خدمت جبهه والدین'
        OTHER_REDUCTION = 'OR', 'سایر کسر خدمت‌ها'
        DISCIPLINARY_ADDITION = 'DA', 'اضافه خدمت انضباطی'
        AWOL_ADDITION = 'AA', 'اضافه خدمت غیبت'
    
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='adjustments', verbose_name="سرباز")
    adjustment_type = models.CharField(max_length=2, choices=AdjustmentType.choices, verbose_name="نوع تغییر")
    months = models.PositiveIntegerField(default=0, verbose_name="مقدار (ماه)")
    days = models.PositiveIntegerField(default=0, verbose_name="مقدار (روز)")
    reason = models.TextField(verbose_name="علت / شماره نامه")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")

    class Meta:
        verbose_name = "تغییر مدت خدمت"
        verbose_name_plural = "تغییرات مدت خدمت"

# ===============================================================
# مدل برای ثبت دوره‌های غیبت سربازان
# ===============================================================
class Absence(models.Model):
    soldier = models.ForeignKey(Soldier, on_delete=models.CASCADE, related_name='absences', verbose_name="سرباز")
    start_date = models.DateField(verbose_name="تاریخ شروع غیبت")
    end_date = models.DateField(verbose_name="تاریخ پایان غیبت")
    is_converted_to_leave = models.BooleanField(default=False, verbose_name="تبدیل به مرخصی استحقاقی شود؟")
    penalty_adjustment = models.OneToOneField(ServiceAdjustment, on_delete=models.SET_NULL, null=True, blank=True, editable=False)

    def __str__(self):
        return f"غیبت برای {self.soldier} از {self.start_date}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        absence_days = (self.end_date - self.start_date).days + 1
        
        if self.is_converted_to_leave:
            # اگر تیک تبدیل به مرخصی خورده بود، اضافه خدمت را حذف کن
            if self.penalty_adjustment:
                self.penalty_adjustment.delete()
                self.penalty_adjustment = None
        else:
            # اگر تیک نخورده بود، اضافه خدمت را بساز یا به‌روز کن
            penalty_days = absence_days * 3 # قانون ۱ روز غیبت = ۳ روز اضافه خدمت
            reason_text = f"جریمه غیبت از {self.start_date} تا {self.end_date}"
            
            if self.penalty_adjustment:
                self.penalty_adjustment.days = penalty_days
                self.penalty_adjustment.save()
            else:
                adj = ServiceAdjustment.objects.create(
                    soldier=self.soldier,
                    adjustment_type=ServiceAdjustment.AdjustmentType.AWOL_ADDITION,
                    days=penalty_days,
                    reason=reason_text
                )
                self.penalty_adjustment = adj
        
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "غیبت"
        verbose_name_plural = "غیبت‌ها"

# ===============================================================
# مدل برای تعریف طرح‌های مرخصی توراهی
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
