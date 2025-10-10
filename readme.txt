Vazife Project - Soldier Management System
=========================================

Setup & Run Instructions (for Windows)
--------------------------------------

1. Install Python 3.10 or newer (from python.org).
2. Install PostgreSQL and create a database named vazife and a user vazife_user with password.
3. Open PowerShell or CMD in the project folder.
4. Install dependencies:
   pip install -r requirements.txt
5. Apply migrations:
   python manage.py migrate
6. (Optional) Import soldiers data:
   python manage.py import_soldiers
7. (Optional) Populate holidays:
   python manage.py populate_holidays
8. Run the development server:
   python manage.py runserver
9. Open http://127.0.0.1:8000/ in your browser.

Notes:
- Media files (profile pictures) are stored in media/profile_pics/
- Static files are served automatically in development.
- For production, configure static and media file serving as needed.

Admin Panel:
- Access via /admin (default user must be created with createsuperuser)

