# soldiers/management/commands/populate_holidays.py (نسخه نهایی و کامل)

from django.core.management.base import BaseCommand
import jdatetime
from soldiers.models import Holiday

class Command(BaseCommand):
    help = 'Populates the Holiday model with official Iranian holidays AND Fridays for a given year.'

    def add_arguments(self, parser):
        parser.add_argument('year', type=int, help='The Jalali year to populate holidays for (e.g., 1404)')

    def handle(self, *args, **options):
        year = options['year']
        self.stdout.write(f"Populating holidays and Fridays for the year {year}...")
        
        count_added = 0
        count_skipped = 0

        # --- بخش اول: اضافه کردن تعطیلات رسمی (داده‌های ثابت) ---
        self.stdout.write(self.style.HTTP_INFO('Adding official holidays...'))
        holidays_1404 = [
            (1, 1, "جشن نوروز/جشن سال نو"), (1, 2, "عید نوروز"), (1, 3, "عید نوروز"), (1, 4, "عید نوروز"),
            (1, 12, "روز جمهوری اسلامی ایران"), (1, 13, "جشن سیزده به در"), (1, 22, "شهادت حضرت علی (ع)"),
            (2, 1, "عید سعید فطر"), (2, 2, "تعطیل به مناسبت عید سعید فطر"), (2, 25, "شهادت حضرت امام جعفر صادق (ع)"),
            (3, 14, "رحلت حضرت امام خمینی (ره)"), (3, 15, "قیام خونین 15 خرداد"), (4, 8, "عید سعید قربان"),
            (4, 16, "عید سعید غدیر خم"), (5, 24, "تاسوعای حسینی"), (5, 25, "عاشورای حسینی"),
            (7, 3, "اربعین حسینی"), (7, 11, "رحلت حضرت رسول اکرم (ص)"), (7, 13, "شهادت حضرت امام رضا (ع)"),
            (7, 21, "شهادت حضرت امام حسن عسکری (ع)"), (8, 9, "میلاد حضرت رسول اکرم (ص) و روز اخلاق و مهرورزی"),
            (9, 27, "شهادت حضرت فاطمه زهرا (س)"), (11, 22, "پیروزی انقلاب اسلامی ایران"), (12, 9, "روز ملی شدن صنعت نفت ایران"),
            (12, 29, "مبعث حضرت رسول اکرم (ص)"),
        ]
        
        for month, day, occasion in holidays_1404:
            obj, created = self.add_holiday(year, month, day, occasion)
            if created: count_added += 1
            else: count_skipped += 1
            
        # --- بخش دوم: اضافه کردن تمام جمعه‌های سال ---
        self.stdout.write(self.style.HTTP_INFO('Adding all Fridays of the year...'))
        start_of_year = jdatetime.date(year, 1, 1)
        # پیدا کردن اولین جمعه سال
        first_friday = start_of_year
        while first_friday.weekday() != 6: # در jdatetime، جمعه‌ها دارای weekday() برابر با 6 هستند
            first_friday += jdatetime.timedelta(days=1)
        
        current_friday = first_friday
        while current_friday.year == year:
            obj, created = self.add_holiday(current_friday.year, current_friday.month, current_friday.day, "جمعه")
            if created: count_added += 1
            else: count_skipped += 1
            current_friday += jdatetime.timedelta(days=7) # برو به جمعه بعدی

        self.stdout.write(self.style.SUCCESS(f"\nOperation complete. Total Added: {count_added}, Total Skipped: {count_skipped}."))

    def add_holiday(self, year, month, day, occasion):
        try:
            jalali_date = jdatetime.date(year, month, day)
            gregorian_date = jalali_date.togregorian()
            obj, created = Holiday.objects.get_or_create(
                date=gregorian_date,
                defaults={'description': occasion}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Added: {jalali_date.strftime("%Y/%m/%d")} - {occasion}'))
            return obj, created
        except ValueError:
            self.stderr.write(self.style.ERROR(f"Invalid date: {year}/{month}/{day}. Skipping."))
            return None, False