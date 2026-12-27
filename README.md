# Employee Attendance System

A complete employee attendance platform built with Django and MySQL: shift management, check-in/check-out, QR and simulated biometric punches, leave management, reports with Excel/PDF export, an analytics dashboard and a REST API.

| **Live site** | https://pranavpwr.pythonanywhere.com |

| Role | Username | Password |
|---|---|---|
| Admin (staff) | demo.admin | Admin@12345 |
| Employee | aarav.mehta | Demo@12345 |
| **Task ID** | PY-EN-003 |
| **Internship** | Remote Python Full Stack Internship |
| **Domain** | Enterprise Attendance |
| **Task link** | https://www.freeinternships.in/blog/ |
| **Live site** | https://pranavpwr.pythonanywhere.com |
| **Demo video** | _add link_ |
| **Blog post** | _add link_ |

## Features

**Admin / staff**
- Employee management: add, edit and delete employees with their login account, search and department filter, profile page with current shift, recent attendance and leave.
- Departments, shifts (including overnight shifts) and shift assignments. A new ongoing shift automatically closes the previous one.
- Attendance records with filters, manual add/edit (hours and overtime are calculated automatically) and today's summary.
- Leave management: review requests (approve/reject), leave types with yearly limits, holidays, leave calendar.
- Reports: daily, weekly, monthly and custom range, filtered by department or employee, exported to Excel and PDF, with saved snapshots.
- Analytics dashboard with Chart.js charts (7-day trend, monthly status mix, attendance % by department).
- QR badges (printable), a webcam QR scanner page, biometric enrolment (fingerprint and face IDs) and a device simulator.

**Employees**
- Check in / check out with optional GPS location, monthly summary and personal QR code.
- Apply for leave, see balances per leave type, cancel requests, personal leave calendar.
- Notifications for check-ins, check-outs and leave decisions.

## Business rules

| Rule | Value |
|---|---|
| Late mark | Check-in more than 15 minutes after the shift start |
| Work hours | Check-out minus check-in; the shift break is deducted after 4 hours |
| Overtime | Hours beyond the shift's paid hours |
| Half day | Less than half of the scheduled hours |
| Working days | Monday to Friday, minus holidays |
| Absent | A past working day with no record |
| Leave balance | Approved and pending days count against the yearly limit; a limit of 0 means no limit |
| Approved leave | The days are marked "On Leave" in attendance |

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 4.2, Django REST Framework |
| Database | MySQL 8.4 (PyMySQL driver), Django ORM |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript, Chart.js |
| Reports | openpyxl (Excel), ReportLab (PDF) |
| QR codes | qrcode (generation), html5-qrcode (scanner) |

## Screenshots

### Desktop
| | |
|---|---|
| ![Login](screenshots/01-login.png) | ![Dashboard](screenshots/02-dashboard-admin.png) |
| ![Employees](screenshots/03-employees.png) | ![Attendance records](screenshots/04-attendance-records.png) |
| ![QR badges](screenshots/05-qr-badges.png) | ![Leave requests](screenshots/06-leave-requests.png) |
| ![Leave calendar](screenshots/07-leave-calendar.png) | ![Report](screenshots/08-report.png) |
| ![Device simulator](screenshots/09-device-simulator.png) | |

### Mobile
| | | |
|---|---|---|
| ![Dashboard](screenshots/10-mobile-dashboard.png) | ![Check in](screenshots/11-mobile-attendance.png) | ![Menu](screenshots/12-mobile-menu.png) |

## Database design

| Table | Purpose |
|---|---|
| `auth_user` | Login accounts (Django built-in) |
| `Department` | Departments |
| `Employee` | Profile linked one-to-one to a user; department, hire date, fingerprint ID, face ID, QR code |
| `Shift` | Start time, end time, break minutes |
| `EmployeeShift` | Which employee works which shift, and for which dates |
| `Attendance` | One record per employee per day: check-in/out, status, hours, overtime, method, location |
| `LeaveType` | Leave types and days per year |
| `LeaveRequest` | Leave requests with status and approver |
| `Holiday` | Public and company holidays (can repeat yearly) |
| `AttendanceReport` | Saved report snapshots |
| `Notification` | Messages for employees |

Main relationships: a Department has many Employees; an Employee has many EmployeeShifts, Attendance records, LeaveRequests and Notifications; a LeaveType has many LeaveRequests. `Attendance` is unique per (employee, date). The full schema is in `attendance_app/models.py`.

## Project structure

```
attendance/            Project settings and main URLs
attendance_app/
  models.py            Database schema
  services.py          Attendance rules (shifts, late, hours, overtime)
  leave_services.py    Leave balances, approval, cancellation
  report_services.py   Report and dashboard calculations
  biometric_services.py  Shared logic for biometric/QR punches
  api.py, api_urls.py  REST API and device endpoint
  *_views.py, *_urls.py, *_forms.py   Pages for each module
  templates/           HTML templates (Bootstrap 5)
  management/commands/ seed_demo and enroll_demo
  tests.py, test_api.py  Automated tests
screenshots/           Screenshots used in this README
database.sql           MySQL dump with demo data
```

## Setup (Windows, PowerShell)

**Requirements:** Python 3.12, MySQL Server 8.x, Git.

**1. Get the code and install packages**

```powershell
git clone https://github.com/pranavpwr-2006/Employee-attendance-system.git
cd Employee-attendance-system
python -m venv venv
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
venv\Scripts\activate
python -m pip install -r requirements.txt
```

**2. Create the database** (run in MySQL Workbench or the mysql client)

```sql
CREATE DATABASE attendance_db CHARACTER SET utf8mb4;
CREATE USER 'attendance_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON attendance_db.* TO 'attendance_user'@'localhost';
GRANT ALL PRIVILEGES ON test_attendance_db.* TO 'attendance_user'@'localhost';
```

**3. Add your database password**

```powershell
copy attendance\db_password.example.py attendance\db_password.py
```

Open `attendance\db_password.py` and set `DB_PASSWORD` to the password from step 2. This file is ignored by Git.

**4. Load the data. Choose one:**

*Option A: fresh database with demo data*

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo
python manage.py enroll_demo
```

*Option B: import the included dump.* In MySQL Workbench use **Server > Data Import > Import from Self-Contained File**, choose `database.sql` and `attendance_db` as the target schema. Or from Command Prompt (not PowerShell): `mysql -u attendance_user -p attendance_db < database.sql`

**5. Start the server**

```powershell
$env:BIOMETRIC_DEVICE_KEY = 'demo-device-key-123'
python manage.py runserver
```

Open http://127.0.0.1:8000/

If you see an error about a missing `cryptography` package, run `python -m pip install cryptography`.

## Demo logins (local demo data)

| Role | Username | Password |
|---|---|---|
| Admin (staff) | Pranav.pwr | Admin@12345 |
| Employee | aarav.mehta | Demo@12345 |

The admin account has no employee profile, so use an employee login to try check-in and leave requests.

## Biometric device API

Real fingerprint scanners and face-recognition services need hardware, so this project includes a **simulated device**: the page *Attendance > Biometrics > Device simulator* sends scans exactly like a device would. A real device uses the same endpoint:

```bash
curl -X POST http://127.0.0.1:8000/api/device/punch/ \
  -H "X-Device-Key: demo-device-key-123" \
  -H "Content-Type: application/json" \
  -d '{"method":"fingerprint","identifier":"FP-EMP001","device_id":"gate-1"}'
```

`method` is `fingerprint`, `face` or `qr`. Each valid scan toggles check-in and check-out; a repeated scan within 60 seconds is ignored. Replies: 200 recorded, 400 bad request, 401 wrong key, 404 unknown identifier, 409 duplicate or already complete, 503 key not configured. The endpoint is rate-limited.

## REST API

Log in first (session authentication). The browsable API is at `/api/`.

| Endpoint | Access |
|---|---|
| `GET /api/employees/` | Staff only. Filters: `q`, `department`, `is_active` |
| `GET /api/attendance/` | Staff: everyone. Employees: own records. Filters: `employee`, `status`, `date_from`, `date_to` |
| `GET /api/leave-requests/` | Same scoping. Filters: `employee`, `status` |
| `GET /api/me/` | Own profile and today's attendance |
| `GET /api/summary/today/` | Staff only |

Biometric IDs and QR codes are never returned by the API, only yes/no flags.

## Tests

```powershell
python manage.py test attendance_app
```

## Security notes

Staff-only pages return 403 for employees; passwords are hashed and validated; forms use CSRF protection; the database password and the device key stay out of Git; the device endpoint needs a secret key and is rate-limited.

## Limitations

- Fingerprint and face recognition are simulated with enrolled IDs; no hardware is connected.
- Working days are Monday to Friday. Change `WEEKEND_DAYS` in `report_services.py` if your office works Saturdays.
- Leave counts every calendar day, including weekends.