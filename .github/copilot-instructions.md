# Copilot Instructions for the Vazife Project

This document provides guidance for AI coding agents to effectively contribute to the Vazife project.

## Project Overview

This is a Django-based web application designed to manage soldiers' information, including their service details, leave requests, and other related data. The project is named "vazife," which is Persian for "duty" or "service." A key feature is its use of the Jalali (Persian) calendar for date-related fields.

The core functionality is encapsulated within the `soldiers` Django app.

## Key Technologies

- **Backend:** Django
- **Database:** PostgreSQL is used for the database, as configured in `vazife_project/settings.py`.
- **Dates:** `django-jalali-date` is used for handling Persian calendar dates.
- **Excel Data:** `openpyxl` is used for reading data from `.xlsx` files, specifically for initial data population.
- **Static Files:** `whitenoise` is used for serving static files in production.

## Development Setup

1.  **Install Dependencies:** Install the required Python packages from `requirements.txt`:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Database Configuration:** The project is configured to use a PostgreSQL database named `vazife` with the user `vazife_user`. Ensure you have a running PostgreSQL server with this database and user created. The configuration can be found in `vazife_project/settings.py`.

3.  **Run Migrations:** Apply the database migrations to set up the schema:
    ```bash
    python manage.py migrate
    ```

## Running the Application

To run the development server, use the standard Django `runserver` command:

```bash
python manage.py runserver
```

Alternatively, the `start server.bat` script can be used on Windows.

## Data Management

The project includes custom management commands for populating the database.

-   **Import Soldiers:** To import soldier data from an Excel file, use the `import_soldiers` command. The data is expected to be in `soldiers_data.xlsx`.
    ```bash
    python manage.py import_soldiers
    ```
    This command is defined in `soldiers/management/commands/import_soldiers.py`.

-   **Populate Holidays:** To populate the database with holidays, use the `populate_holidays` command.
    ```bash
    python manage.py populate_holidays
    ```
    This command is defined in `soldiers/management/commands/populate_holidays.py`.

## Core Application: `soldiers`

The `soldiers` app is the main component of this project.

-   **Models:** Key models are defined in `soldiers/models.py`, including `Soldier`, `Leave`, `Holiday`, and `SystemConfiguration`. These models are central to the application's logic.
-   **Views:** Views for handling soldier-related requests are in `soldiers/views.py`.
-   **URLs:** URL patterns for the `soldiers` app are defined in `soldiers/urls.py`.
-   **Templates:** Templates are located in `soldiers/templates/soldiers/`.

When working on this project, pay close attention to the use of the Jalali calendar and the custom management commands for data handling.
