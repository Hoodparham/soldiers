# soldiers/management/commands/populate_holidays.py (نسخه نهایی و خودکفا)

from django.core.management.base import BaseCommand
import jdatetime
from soldiers.models import Holiday

# ما لیست تعطیلات را مستقیماً در اینجا تعریف می‌کنیم
HOLIDAYS_1404 = [
    (1, 1, "جشن نوروز/جشن سال نو"),
    (1, 2, "عید نوروز"),
    (1, 3, "عید نوروز"),
    (1, 4, "عید نوروز"),
    (1, 12, "روز جمهوری اسلامی ایران"),
    (1, 13, "جشن سیزده به در"),
    (1, 22, "شهادت حضرت علی (ع)"),
    (2, 1, "عید سعید فطر"),
    (2, 2, "تعطیل به مناسبت عید سعید فطر"),
    (2, 25, "شهادت حضرت امام جعفر صادق (ع)"),
    (3, 14, "رحلت حضرت امام خمینی (ره)"),
    (3, 15, "قیام خونین 15 خرداد"),
    (4, 8, "عید سعید قربان"),
    (4, 16, "عید سعید غدیر خم"),
    (5, 24, "تاسوعای حسینی"),
    (5, 25, "عاشورای حسینی"),
    (7, 3, "اربعین حسینی"),
    (7, 11, "رحلت حضرت رسول اکرم (ص)"),
    (7, 13, "شهادت حضرت امام رضا (ع)"),
    (7, 21, "شهادت حضرت امام حسن عسکری (ع)"),
    (8, 9, "میلاد حضرت رسول اکرم (ص) و روز اخلاق و مهرورزی"),
    (9, 27, "شهادت حضرت فاطمه زهرا (س)"),
    (11, 22, "پیروزی انقلاب اسلامی ایران"),
    (12, 9, "روز ملی شدن صنعت نفت ایران"),
    (12, 29, "مبعث حضرت رسول اکرم (ص)"),
]

class Command(BaseCommand):
    help = 'Populates the Holiday model with official Iranian holidays for a given year.'

    def add_arguments(self, parser):
        parser.add_argument('year', type=int, help='The Jalali year to populate holidays for (e.g., 1404)')

    def handle(self, *args, **options):
        year = options['year']
        
        if year != 1404:
            self.stderr.write(self.style.ERROR(f"Holiday data is only available for the year 1404 in this script."))
            return
            
        self.stdout.write(f"Populating holidays for the year {year} using internal data...")
        
        holidays_to_populate = HOLIDAYS_1404
        
        count_added = 0
        count_skipped = 0

        for month, day, occasion in holidays_to_populate:
            try:
                jalali_date = jdatetime.date(year, month, day)
                gregorian_date = jalali_date.togregorian()
                
                obj, created = Holiday.objects.get_or_create(
                    date=gregorian_date,
                    defaults={'description': occasion}
                )
                
                if created:
                    self.stdout.write(self.style.SUCCESS(f'Successfully added: {jalali_date.strftime("%Y/%m/%d")} - {occasion}'))
                    count_added += 1
                else:
                    self.stdout.write(f'Skipped (already exists): {jalali_date.strftime("%Y/%m/%d")} - {occasion}')
                    count_skipped += 1
            except ValueError:
                self.stderr.write(self.style.ERROR(f"Invalid date: {year}/{month}/{day}. Skipping."))

        
        self.stdout.write(self.style.SUCCESS(f"\nOperation complete. Added: {count_added}, Skipped: {count_skipped}."))
        