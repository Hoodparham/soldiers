// soldiers/static/soldiers/js/leave_admin.js

window.addEventListener("load", function() {
    // منتظر می‌مانیم تا کل صفحه ادمین بارگذاری شود
    (function($) {
        // انتخاب عناصر فرم با استفاده از jQuery که در ادمین جنگو موجود است
        const soldierSelect = $('#id_soldier');
        const startDateInput = $('#id_start_date');
        const useTravelLeaveCheckbox = $('#id_use_travel_leave');

        // تابعی که برای بررسی واجد شرایط بودن فراخوانی می‌شود
        function checkEligibility() {
            const soldierId = soldierSelect.val();
            const startDate = startDateInput.val();

            // فقط در صورتی که هم سرباز و هم تاریخ شروع انتخاب شده باشند، سوال را بپرس
            if (soldierId && startDate) {
                // آدرس URL پاسخ‌دهنده AJAX ما
                const url = `/ajax/check-travel-leave/?soldier_id=${soldierId}&start_date=${startDate}`;

                fetch(url)
                    .then(response => response.json())
                    .then(data => {
                        if (data.is_eligible) {
                            // اگر سرباز واجد شرایط بود
                            const message = `این سرباز واجد شرایط ${data.days} روز مرخصی توراهی (${data.plan_name}) در این فصل می‌باشد. آیا می‌خواهید از آن استفاده کنید؟`;

                            // نمایش پیام پاپ‌آپ
                            if (confirm(message)) {
                                // اگر کاربر "OK" را زد، چک‌باکس را فعال کن
                                useTravelLeaveCheckbox.prop('checked', true);
                            }
                        }
                    })
                    .catch(error => console.error('Error:', error));
            }
        }

        // هر زمان که کاربر سرباز را یا تاریخ شروع را تغییر داد، تابع را فراخوانی کن
        soldierSelect.on('change', checkEligibility);
        startDateInput.on('change', checkEligibility);

    })(django.jQuery);
});