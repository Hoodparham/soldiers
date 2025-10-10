# soldiers/templatetags/soldiers_tags.py

from django import template
import jdatetime

register = template.Library()

@register.filter(name='to_persian_digits')
def to_persian_digits(value):
    """
    این فیلتر هر عدد یا رشته‌ای را گرفته و ارقام انگلیسی آن را به فارسی تبدیل می‌کند.
    """
    if value is None:
        return ""
        
    value = str(value)
    persian_digits = {
        '0': '۰', '1': '۱', '2': '۲', '3': '۳', '4': '۴',
        '5': '۵', '6': '۶', '7': '۷', '8': '۸', '9': '۹',
        '.': '٫' # برای اعداد اعشاری
    }
    
    return "".join(persian_digits.get(char, char) for char in value)

@register.filter(name='to_jalali')
def to_jalali(gregorian_date, format_str='%Y/%m/%d'):
    """
    این فیلتر تاریخ میلادی را به شمسی تبدیل می‌کند.
    """
    if not gregorian_date:
        return ""
    try:
        return jdatetime.date.fromgregorian(date=gregorian_date).strftime(format_str)
    except (AttributeError, ValueError):
        # Fallback if the date is not a valid date object
        return gregorian_date
