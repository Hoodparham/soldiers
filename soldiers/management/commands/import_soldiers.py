# soldiers/management/commands/import_soldiers.py (نسخه نهایی و کامل)

import openpyxl
import datetime
from django.core.management.base import BaseCommand
from django.core.exceptions import ValidationError
from soldiers.models import Soldier

class Command(BaseCommand):
    """
    A Django management command to import soldiers from a specified Excel file.
    The Excel file structure must match the predefined format.
    """
    help = 'Imports soldiers from a specified Excel file into the database.'

    def add_arguments(self, parser):
        """
        Adds a command-line argument for the Excel file path.
        """
        parser.add_argument('file_path', type=str, help='The full path to the Excel file to be imported.')

    def handle(self, *args, **options):
        """
        The main logic for the command. Reads the Excel file and creates/updates Soldier objects.
        """
        file_path = options['file_path']

        try:
            workbook = openpyxl.load_workbook(file_path, data_only=True) # data_only=True reads cell values, not formulas
            sheet = workbook.active
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'Error: File not found at "{file_path}"'))
            return

        self.stdout.write(self.style.SUCCESS('Starting soldier import process...'))

        # Define indices of columns that MUST have a value.
        # Based on our Excel template: first_name, last_name, father_name, national_id, birth_date, birth_place, dispatch_date, current_unit
        required_columns_indices = [0, 1, 2, 3, 5, 6, 14, 16] 

        # Iterate over all rows in the sheet, skipping the header row (min_row=2).
        for row_num, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), 2):
            
            # Skip empty rows entirely
            if not any(row):
                continue

            # --- Data Validation ---
            if not all(row[i] for i in required_columns_indices):
                self.stdout.write(self.style.WARNING(f'Skipping row {row_num} due to missing data in one of the required columns.'))
                continue
            
            national_id = str(row[3]).strip()

            # --- Data Extraction and Cleaning ---
            try:
                # Boolean fields conversion (handles '1', 1, 'TRUE', 'True', True, etc.)
                has_drivers_license = str(row[9]).strip().upper() in ['1', 'TRUE', 'YES']
                is_manually_set_non_local = str(row[18]).strip().upper() in ['1', 'TRUE', 'YES']
                
                # Numeric fields with default value of 0 if empty
                distance_from_home_km = int(row[17] or 0)
                used_entitled_leave_previous = int(row[19] or 0)
                used_incentive_leave_previous = int(row[20] or 0)
                used_sick_leave_previous = int(row[21] or 0)

                # Date fields handling
                birth_date_val = row[5]
                dispatch_date_val = row[14]

                if isinstance(birth_date_val, datetime.datetime):
                    birth_date = birth_date_val.date()
                elif isinstance(birth_date_val, str):
                    birth_date = datetime.datetime.strptime(birth_date_val, '%Y-%m-%d').date()
                else: # Assuming it might be a date object already
                    birth_date = birth_date_val

                if isinstance(dispatch_date_val, datetime.datetime):
                    dispatch_date = dispatch_date_val.date()
                elif isinstance(dispatch_date_val, str):
                    dispatch_date = datetime.datetime.strptime(dispatch_date_val, '%Y-%m-%d').date()
                else:
                    dispatch_date = dispatch_date_val

            except (ValueError, TypeError) as e:
                self.stdout.write(self.style.ERROR(f'Skipping row {row_num} due to data format error (e.g., date or number) for soldier {national_id}. Error: {e}'))
                continue

            # Prepare data dictionary for the model
            soldier_data = {
                'first_name': str(row[0]).strip(),
                'last_name': str(row[1]).strip(),
                'father_name': str(row[2]).strip(),
                'shenasnameh_id': str(row[4]).strip() if row[4] else '',
                'birth_date': birth_date,
                'birth_place': str(row[6]).strip(),
                'marital_status': str(row[7]).strip().upper(),
                'education': str(row[8]).strip().upper(),
                'has_drivers_license': has_drivers_license,
                'skills': str(row[10]).strip() if row[10] else None,
                'file_number': str(row[11]).strip() if row[11] else None,
                'status': str(row[12]).strip().upper(),
                'rank': str(row[13]).strip().upper(),
                'dispatch_date': dispatch_date,
                'training_center': str(row[15]).strip() if row[15] else '',
                'current_unit': str(row[16]).strip(),
                'distance_from_home_km': distance_from_home_km,
                'is_manually_set_non_local': is_manually_set_non_local,
                'used_entitled_leave_previous': used_entitled_leave_previous,
                'used_incentive_leave_previous': used_incentive_leave_previous,
                'used_sick_leave_previous': used_sick_leave_previous,
                'home_address': str(row[22]).strip() if row[22] else None,
                'bank_account_number': str(row[23]).strip() if row[23] else None,
            }

            # --- Database Operation ---
            try:
                soldier, created = Soldier.objects.update_or_create(
                    national_id=national_id,
                    defaults=soldier_data
                )

                if created:
                    self.stdout.write(self.style.SUCCESS(f'Row {row_num}: Successfully CREATED soldier {soldier}'))
                else:
                    self.stdout.write(self.style.NOTICE(f'Row {row_num}: Successfully UPDATED soldier {soldier}'))

            except ValidationError as e:
                 self.stdout.write(self.style.ERROR(f'Validation Error on row {row_num} for national ID {national_id}: {e.message_dict}'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'An unexpected error occurred on row {row_num} for national ID {national_id}: {e}'))

        self.stdout.write(self.style.SUCCESS('Data import process finished.'))