"""Report calculations: attendance summaries, daily status lists and chart data."""
import calendar
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, Q
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import Attendance, AttendanceReport, Employee, Holiday

WEEKEND_DAYS = (5, 6)        # Monday is 0, so 5 and 6 are Saturday and Sunday
MAX_CUSTOM_DAYS = 366        # longest custom report
ZERO = Decimal('0.00')

SUMMARY_HEADERS = ['Employee ID', 'Name', 'Department', 'Working days', 'Present', 'Late',
                   'Half day', 'Absent', 'Leave', 'Hours', 'Overtime', 'Attendance %']
DAILY_HEADERS = ['Employee ID', 'Name', 'Department', 'Status',
                 'Check in', 'Check out', 'Hours', 'Overtime']


# ---------- small helpers ----------

def safe_date(value):
    try:
        return parse_date(value or '')
    except ValueError:
        return None


def weekend_names():
    return ' and '.join(calendar.day_name[day] for day in WEEKEND_DAYS)


def full_name(employee):
    return employee.user.get_full_name() or employee.user.username


def dept_name(employee):
    return employee.department.name if employee.department else '-'


def _clock(moment):
    return timezone.localtime(moment).strftime('%I:%M %p') if moment else ''


def _rate(attended, expected):
    if expected <= 0:
        return None
    return round(min(attended * 100 / expected, 100), 1)


# ---------- period and filters ----------

def parse_period(params):
    """Report type, start and end date from request parameters (safe defaults)."""
    today = timezone.localdate()
    rtype = params.get('type')
    if rtype not in dict(AttendanceReport.REPORT_TYPE):
        rtype = 'monthly'

    if rtype == 'daily':
        start = end = safe_date(params.get('date')) or today
    elif rtype == 'weekly':
        anchor = safe_date(params.get('date')) or today
        start = anchor - timedelta(days=anchor.weekday())
        end = start + timedelta(days=6)
    elif rtype == 'monthly':
        try:
            year, month = map(int, params.get('month', '').split('-'))
            start = date(year, month, 1)
        except ValueError:
            start = today.replace(day=1)
        end = date(start.year, start.month, calendar.monthrange(start.year, start.month)[1])
    else:
        start = safe_date(params.get('date_from')) or today.replace(day=1)
        end = safe_date(params.get('date_to')) or today
        if end < start:
            start, end = end, start
        end = min(end, start + timedelta(days=MAX_CUSTOM_DAYS - 1))
    return rtype, start, end


def period_label(rtype, start, end):
    if rtype == 'daily':
        return start.strftime('%d-%m-%Y (%A)')
    if rtype == 'monthly':
        return start.strftime('%B %Y')
    if rtype == 'weekly':
        return f'Week {start:%d-%m-%Y} to {end:%d-%m-%Y}'
    return f'{start:%d-%m-%Y} to {end:%d-%m-%Y}'


def filter_employees(department_id='', q=''):
    employees = (Employee.objects.filter(is_active=True)
                 .select_related('user', 'department').order_by('employee_id'))
    if str(department_id).isdigit():
        employees = employees.filter(department_id=department_id)
    q = (q or '').strip()
    if q:
        employees = employees.filter(
            Q(employee_id__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
        )
    return employees


def holiday_dates(start, end):
    days = set()
    for holiday in Holiday.objects.filter(Q(is_annual=True) | Q(date__range=(start, end))):
        if holiday.is_annual:
            for year in range(start.year, end.year + 1):
                try:
                    when = date(year, holiday.date.month, holiday.date.day)
                except ValueError:          # 29 February in a non-leap year
                    continue
                if start <= when <= end:
                    days.add(when)
        elif start <= holiday.date <= end:
            days.add(holiday.date)
    return days


# ---------- summary report (weekly, monthly, custom) ----------

def summary_rows(start, end, employees):
    employees = list(employees)
    today = timezone.localdate()
    holidays = holiday_dates(start, end)

    records = defaultdict(dict)
    for record in Attendance.objects.filter(date__range=(start, end), employee__in=employees):
        records[record.employee_id][record.date] = record

    rows = []
    for employee in employees:
        recs = records.get(employee.pk, {})
        row = {'employee': employee, 'name': full_name(employee),
               'present': 0, 'late': 0, 'half_day': 0, 'absent': 0, 'leave': 0,
               'working_days': 0, 'hours': ZERO, 'overtime': ZERO}
        leave_on_working_days = 0

        day = max(start, employee.hire_date)
        last = min(end, today)
        while day <= last:
            record = recs.get(day)
            working = day.weekday() not in WEEKEND_DAYS and day not in holidays
            if record is None:
                if working and day < today:      # today is still in progress
                    row['absent'] += 1
                    row['working_days'] += 1
            else:
                if working:
                    row['working_days'] += 1
                if record.status == 'leave':
                    row['leave'] += 1
                    if working:
                        leave_on_working_days += 1
                elif record.status == 'absent':
                    row['absent'] += 1
                else:
                    row[record.status] += 1      # present, late or half_day
                row['hours'] += record.work_hours
                row['overtime'] += record.overtime_hours
            day += timedelta(days=1)

        row['attended'] = row['present'] + row['late'] + row['half_day']
        row['expected'] = row['working_days'] - leave_on_working_days
        row['rate'] = _rate(row['attended'], row['expected'])
        rows.append(row)
    return rows


def summary_totals(rows):
    keys = ('working_days', 'present', 'late', 'half_day', 'absent', 'leave', 'attended', 'expected')
    totals = {key: sum(row[key] for row in rows) for key in keys}
    totals['hours'] = sum((row['hours'] for row in rows), ZERO)
    totals['overtime'] = sum((row['overtime'] for row in rows), ZERO)
    totals['employees'] = len(rows)
    totals['rate'] = _rate(totals['attended'], totals['expected'])
    return totals


# ---------- daily report ----------

def daily_rows(day, employees):
    employees = list(employees)
    today = timezone.localdate()
    is_holiday = day in holiday_dates(day, day)
    is_weekend = day.weekday() in WEEKEND_DAYS
    records = {r.employee_id: r for r in
               Attendance.objects.filter(date=day, employee__in=employees)}

    rows = []
    for employee in employees:
        if employee.hire_date > day:
            continue
        record = records.get(employee.pk)
        if record:
            status, label = record.status, record.get_status_display()
        elif day > today:
            status, label = 'none', '-'
        elif is_holiday:
            status, label = 'holiday', 'Holiday'
        elif is_weekend:
            status, label = 'weekend', 'Weekend'
        elif day == today:
            status, label = 'pending', 'Not checked in'
        else:
            status, label = 'absent', 'Absent'
        rows.append({'employee': employee, 'name': full_name(employee),
                     'record': record, 'status': status, 'label': label})
    return rows


def daily_totals(rows):
    totals = {'total': len(rows), 'present': 0, 'late': 0, 'half_day': 0,
              'absent': 0, 'leave': 0, 'other': 0, 'hours': ZERO, 'overtime': ZERO}
    for row in rows:
        key = row['status'] if row['status'] in ('present', 'late', 'half_day', 'absent', 'leave') else 'other'
        totals[key] += 1
        if row['record']:
            totals['hours'] += row['record'].work_hours
            totals['overtime'] += row['record'].overtime_hours
    return totals


def build_report(rtype, start, end, department_id='', q=''):
    employees = list(filter_employees(department_id, q))
    if rtype == 'daily':
        rows = daily_rows(start, employees)
        return {'mode': 'daily', 'rows': rows, 'totals': daily_totals(rows)}
    rows = summary_rows(start, end, employees)
    return {'mode': 'summary', 'rows': rows, 'totals': summary_totals(rows)}


def export_table(report):
    """Headers, body rows and an optional total row, for Excel and PDF."""
    if report['mode'] == 'daily':
        body = []
        for row in report['rows']:
            rec = row['record']
            body.append([
                row['employee'].employee_id, row['name'], dept_name(row['employee']), row['label'],
                _clock(rec.check_in) if rec else '', _clock(rec.check_out) if rec else '',
                float(rec.work_hours) if rec else '', float(rec.overtime_hours) if rec else '',
            ])
        return DAILY_HEADERS, body, None

    body = [[
        r['employee'].employee_id, r['name'], dept_name(r['employee']), r['working_days'],
        r['present'], r['late'], r['half_day'], r['absent'], r['leave'],
        float(r['hours']), float(r['overtime']), r['rate'] if r['rate'] is not None else '',
    ] for r in report['rows']]
    t = report['totals']
    total = ['', 'Total', '', t['working_days'], t['present'], t['late'], t['half_day'],
             t['absent'], t['leave'], float(t['hours']), float(t['overtime']),
             t['rate'] if t['rate'] is not None else '']
    return SUMMARY_HEADERS, body, total


# ---------- dashboard data ----------

def today_stats():
    today = timezone.localdate()
    stats = Attendance.objects.filter(date=today).aggregate(
        checked_in=Count('id', filter=Q(check_in__isnull=False)),
        late=Count('id', filter=Q(status='late')),
        leave=Count('id', filter=Q(status='leave')),
    )
    stats['active'] = Employee.objects.filter(is_active=True).count()
    stats['not_in'] = max(stats['active'] - stats['checked_in'] - stats['leave'], 0)
    return stats


def recent_checkins(limit=8):
    return (Attendance.objects.filter(date=timezone.localdate(), check_in__isnull=False)
            .select_related('employee__user').order_by('-check_in')[:limit])


def trend_data(days=7):
    today = timezone.localdate()
    start = today - timedelta(days=days - 1)
    counts = defaultdict(int)
    for item in (Attendance.objects.filter(date__range=(start, today))
                 .values('date', 'status').annotate(total=Count('id'))):
        counts[(item['date'], item['status'])] = item['total']

    data = {'labels': [], 'present': [], 'late': [], 'half_day': [], 'leave': []}
    for offset in range(days):
        day = start + timedelta(days=offset)
        data['labels'].append(day.strftime('%d %b'))
        for key in ('present', 'late', 'half_day', 'leave'):
            data[key].append(counts[(day, key)])
    return data


def department_rates(rows):
    groups = defaultdict(lambda: [0, 0])
    for row in rows:
        name = row['employee'].department.name if row['employee'].department else 'No department'
        groups[name][0] += row['attended']
        groups[name][1] += row['expected']
    labels = sorted(groups)
    values = [_rate(groups[name][0], groups[name][1]) or 0 for name in labels]
    return labels, values


def next_holiday(today):
    best = None
    for holiday in Holiday.objects.all():
        when = None
        if holiday.is_annual:
            for year in (today.year, today.year + 1):
                try:
                    candidate = date(year, holiday.date.month, holiday.date.day)
                except ValueError:
                    continue
                if candidate >= today:
                    when = candidate
                    break
        elif holiday.date >= today:
            when = holiday.date
        if when and (best is None or when < best['date']):
            best = {'date': when, 'name': holiday.name}
    return best