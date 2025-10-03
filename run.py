# This is the FINAL and CORRECT version of run.py

from waitress import serve
from vazife_project.wsgi import application  # <-- مشکل اینجا بود! آدرس صحیح این است

if __name__ == '__main__':
    print("Starting server at http://127.0.0.1:8000")
    serve(application, host='127.0.0.1', port='8000')