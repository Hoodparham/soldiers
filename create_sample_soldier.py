import os
import django
import datetime
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'vazife_project.settings')
django.setup()
from soldiers.models import Soldier
from soldiers.utils import is_valid_iranian_national_id

def find_valid_national_id():
    for base in range(100000000, 100000200):
        s = str(base)
        total = sum(int(s[i]) * (10 - i) for i in range(9))
        r = total % 11
        check = r if r < 2 else 11 - r
        nid = s + str(check)
        if is_valid_iranian_national_id(nid):
            return nid
    return None

nid = find_valid_national_id()
if not nid:
    print('No valid national id found')
    exit(1)

soldier = Soldier(
    first_name='علی',
    last_name='رضایی',
    father_name='حسین',
    national_id=nid,
    birth_date=datetime.date(2000, 1, 1),
    birth_place='تهران',
    current_unit='یگان نمونه',
    dispatch_date=datetime.date(2023, 7, 1),
)
soldier.save()
print(f'Created soldier pk={soldier.pk}, national_id={soldier.national_id}')
