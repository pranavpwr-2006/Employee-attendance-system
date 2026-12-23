from django.urls import path

from . import report_views as v

urlpatterns = [
    path('', v.ReportView.as_view(), name='report'),
    path('export/excel/', v.ReportExportView.as_view(fmt='excel'), name='report_excel'),
    path('export/pdf/', v.ReportExportView.as_view(fmt='pdf'), name='report_pdf'),
    path('save/', v.ReportSaveView.as_view(), name='report_save'),
    path('saved/', v.SavedReportListView.as_view(), name='report_saved'),
    path('saved/delete/', v.SavedReportDeleteView.as_view(), name='report_saved_delete'),
]