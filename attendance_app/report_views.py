from urllib.parse import urlencode
from xml.sax.saxutils import escape

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Max, Sum
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import ListView, TemplateView

from . import report_services as rs
from .mixins import StaffRequiredMixin
from .models import AttendanceReport

KEEP = ('type', 'date', 'month', 'date_from', 'date_to', 'department', 'q')


def report_url(data):
    query = urlencode({key: data[key] for key in KEEP if data.get(key)})
    return reverse('report') + (f'?{query}' if query else '')


def excel_response(title, headers, body, total, filename):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Attendance'
    sheet.append([title])
    sheet['A1'].font = Font(bold=True, size=14)
    sheet.append([])
    sheet.append(headers)
    for cell in sheet[3]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='212529')
    for row in body:
        sheet.append(row)
    if total:
        sheet.append(total)
        for cell in sheet[sheet.max_row]:
            cell.font = Font(bold=True)

    # Keep text that starts with "=" as plain text instead of a formula
    for row in sheet.iter_rows(min_row=4):
        for cell in row:
            if isinstance(cell.value, str) and cell.value.startswith('='):
                cell.data_type = 's'

    for index, header in enumerate(headers, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = 26 if index in (2, 3) else max(12, len(header) + 3)
    sheet.freeze_panes = 'A4'

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
    workbook.save(response)
    return response


def pdf_response(title, headers, body, total, filename):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    def cell(value):
        if isinstance(value, float):
            return f'{value:.2f}'
        return '' if value is None else str(value)

    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
    document = SimpleDocTemplate(response, pagesize=landscape(A4), title=title,
                                 leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()

    data = [headers] + [[cell(v) for v in row] for row in body]
    if total:
        data.append([cell(v) for v in total])
    table = Table(data, repeatRows=1)
    style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.25, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f1f3f5')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]
    if total:
        style.append(('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'))
    table.setStyle(TableStyle(style))

    generated = timezone.localtime().strftime('%d-%m-%Y %I:%M %p')
    document.build([
        Paragraph(escape(title), styles['Title']),
        Paragraph(f'Generated on {generated}', styles['Normal']),
        Spacer(1, 12),
        table,
    ])
    return response


class ReportView(StaffRequiredMixin, TemplateView):
    template_name = 'attendance/report.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET
        today = timezone.localdate()
        rtype, start, end = rs.parse_period(params)
        report = rs.build_report(rtype, start, end, params.get('department', ''), params.get('q', ''))
        custom = rtype == 'custom'

        from .models import Department
        context.update({
            'report': report,
            'rtype': rtype,
            'types': AttendanceReport.REPORT_TYPE,
            'label': rs.period_label(rtype, start, end),
            'departments': Department.objects.order_by('name'),
            'department': params.get('department', ''),
            'q': params.get('q', ''),
            'date_value': rs.safe_date(params.get('date')) or today,
            'month_value': (start if rtype == 'monthly' else today).strftime('%Y-%m'),
            'date_from': start if custom else today.replace(day=1),
            'date_to': end if custom else today,
            'querystring': params.urlencode(),
            'hidden': [(key, params.get(key)) for key in KEEP if params.get(key)],
            'weekend': rs.weekend_names(),
        })
        return context


class ReportExportView(StaffRequiredMixin, View):
    fmt = None      # 'excel' or 'pdf', set in the URL

    def get(self, request):
        params = request.GET
        rtype, start, end = rs.parse_period(params)
        report = rs.build_report(rtype, start, end, params.get('department', ''), params.get('q', ''))
        headers, body, total = rs.export_table(report)
        title = f'Attendance report - {rs.period_label(rtype, start, end)}'
        filename = f'attendance_{rtype}_{start:%Y%m%d}_{end:%Y%m%d}'
        if self.fmt == 'excel':
            return excel_response(title, headers, body, total, filename)
        return pdf_response(title, headers, body, total, filename)


class ReportSaveView(StaffRequiredMixin, View):
    """Stores the numbers of the current report as AttendanceReport rows."""

    def post(self, request):
        data = request.POST
        rtype, start, end = rs.parse_period(data)
        employees = list(rs.filter_employees(data.get('department', ''), data.get('q', '')))
        rows = rs.summary_rows(start, end, employees)

        with transaction.atomic():
            AttendanceReport.objects.filter(
                report_type=rtype, start_date=start, end_date=end, employee__in=employees).delete()
            AttendanceReport.objects.bulk_create([
                AttendanceReport(
                    employee=r['employee'], report_type=rtype, start_date=start, end_date=end,
                    total_days=r['working_days'], present_days=r['present'], absent_days=r['absent'],
                    late_days=r['late'], half_days=r['half_day'], leave_days=r['leave'],
                    total_work_hours=r['hours'], total_overtime=r['overtime'],
                ) for r in rows
            ])
        messages.success(request, f'Saved a snapshot for {len(rows)} employee(s).')
        return redirect(report_url(data))


class SavedReportListView(StaffRequiredMixin, ListView):
    template_name = 'attendance/report_saved.html'
    context_object_name = 'snapshots'
    paginate_by = 20

    def get_queryset(self):
        return (AttendanceReport.objects.values('report_type', 'start_date', 'end_date')
                .annotate(employees=Count('id'), hours=Sum('total_work_hours'),
                          generated=Max('generated_at'))
                .order_by('-generated'))


class SavedReportDeleteView(StaffRequiredMixin, View):
    def post(self, request):
        rtype = request.POST.get('report_type')
        start = rs.safe_date(request.POST.get('start_date'))
        end = rs.safe_date(request.POST.get('end_date'))
        if start and end and rtype in dict(AttendanceReport.REPORT_TYPE):
            AttendanceReport.objects.filter(
                report_type=rtype, start_date=start, end_date=end).delete()
            messages.success(request, 'Snapshot deleted.')
        return redirect('report_saved')