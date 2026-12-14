from django.urls import path
from core import api, views

# Rutas que usa la interfaz en React: API JSON, descargas protegidas y reportes CSV.
# Se comparten con talento/urls_spa.py, que es la configuración de producción.
api_urlpatterns = [
    path('modulos/<str:kind>/reporte/', views.report, name='report'),
    path('documentos/<int:document_id>/ver/', views.document_download, {'preview': True}, name='document_preview'),
    path('documentos/<int:document_id>/descargar/', views.document_download, name='document_download'),
    path('documentos/hoja-vida/<int:document_id>/ver/', views.employee_document_download, {'preview': True}, name='employee_document_preview'),
    path('documentos/hoja-vida/<int:document_id>/descargar/', views.employee_document_download, name='employee_document_download'),
    path('documentos/acuerdos/<int:evidencia_id>/ver/', views.evidencia_sindical_download, {'preview': True}, name='evidencia_sindical_preview'),
    path('documentos/acuerdos/<int:evidencia_id>/descargar/', views.evidencia_sindical_download, name='evidencia_sindical_download'),
    # Endpoints orientados a objetos (API JSON para Front_Contraloria)
    path('api/session/', api.SessionApiView.as_view(), name='api_session'),
    path('api/auth/setup/', api.SetupApiView.as_view(), name='api_setup'),
    path('api/auth/login/', api.LoginApiView.as_view(), name='api_login'),
    path('api/auth/logout/', api.LogoutApiView.as_view(), name='api_logout'),
    path('api/auth/password/', api.PasswordChangeApiView.as_view(), name='api_password_change'),
    path('api/dashboard/', api.DashboardApiView.as_view(), name='api_dashboard'),
    path('api/cases/<str:kind>/', api.CaseModuleApiView.as_view(), name='api_case_module'),
    path('api/cases/detail/<uuid:case_id>/', api.CaseDetailApiView.as_view(), name='api_case_detail'),
    path('api/cases/detail/<uuid:case_id>/save/', api.CaseSaveApiView.as_view(), name='api_case_save'),
    path('api/cases/detail/<uuid:case_id>/decision/', api.CaseDecisionApiView.as_view(), name='api_case_decision'),
    path('api/cases/detail/<uuid:case_id>/upload/', api.CaseUploadApiView.as_view(), name='api_case_upload'),
    path('api/cases/detail/<uuid:case_id>/payment/', api.CasePaymentApiView.as_view(), name='api_case_payment'),
    path('api/cases/detail/<uuid:case_id>/recognition/', api.CaseRecognitionApiView.as_view(), name='api_case_recognition'),
    path('api/cases/detail/<uuid:case_id>/vacation-interruption/', api.CaseVacationInterruptionApiView.as_view(), name='api_case_vacation_interruption'),
    path('api/vacaciones/dashboard/', api.VacationDashboardApiView.as_view(), name='api_vacation_dashboard'),
    path('api/vacaciones/preview/', api.VacationPreviewApiView.as_view(), name='api_vacation_preview'),
    path('api/vacaciones/historial/<int:user_id>/', api.VacationHistoryApiView.as_view(), name='api_vacation_history'),
    path('api/compensatorios/calendar/', api.CompensatoryCalendarApiView.as_view(), name='api_compensatory_calendar'),
    path('api/procedures/', api.ProcedureApiView.as_view(), name='api_procedures'),
    path('api/configuration/', api.ConfigurationApiView.as_view(), name='api_configuration'),
    path('api/users/', api.UsersApiView.as_view(), name='api_users'),
    path('api/users/<int:user_id>/', api.UserAccessApiView.as_view(), name='api_user_access'),
    path('api/audit/', api.AuditApiView.as_view(), name='api_audit'),
    path('api/hojas-de-vida/', api.HojasDeVidaListApiView.as_view(), name='api_hojas_vida_list'),
    path('api/hojas-de-vida/<int:user_id>/', api.HojaDeVidaDetailApiView.as_view(), name='api_hoja_vida_detail'),
    path('api/hojas-de-vida/<int:user_id>/documentos/', api.HojaDeVidaDocumentUploadApiView.as_view(), name='api_hoja_vida_upload'),
    path('api/hojas-de-vida/<int:user_id>/documentos/<int:document_id>/eliminar/', api.HojaDeVidaDocumentDeleteApiView.as_view(), name='api_hoja_vida_delete_doc'),
    path('api/acuerdos-sindicales/', api.AcuerdosSindicalesApiView.as_view(), name='api_acuerdos'),
    path('api/acuerdos-sindicales/cumplimientos/', api.CumplimientoCreateApiView.as_view(), name='api_cumplimiento_create'),
    path('api/acuerdos-sindicales/cumplimientos/<int:cumplimiento_id>/', api.CumplimientoUpdateApiView.as_view(), name='api_cumplimiento_update'),
    path('api/acuerdos-sindicales/cumplimientos/<int:cumplimiento_id>/evidencias/', api.CumplimientoEvidenciaApiView.as_view(), name='api_cumplimiento_evidencia'),
    path('api/acuerdos-sindicales/<int:acuerdo_id>/documentos/', api.AcuerdoDocumentoApiView.as_view(), name='api_acuerdo_documento'),
]

# Interfaz anterior en plantillas de Django. Solo se usa en desarrollo y en las pruebas;
# en producción la interfaz oficial es React (ver talento/urls_spa.py).
legacy_urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('configurar/', views.setup, name='setup'),
    path('ingresar/', views.sign_in, name='login'),
    path('salir/', views.sign_out, name='logout'),
    path('cuenta/clave/', views.password_change, name='password_change'),
    path('modulos/<str:kind>/', views.case_list, name='case_list'),
    path('modulos/<str:kind>/nuevo/', views.case_create, name='case_create'),
    path('compensatorios/calendario/', views.compensatory_calendar, name='compensatory_calendar'),
    path('expedientes/<uuid:case_id>/', views.case_detail, name='case_detail'),
    path('expedientes/<uuid:case_id>/guardar/', views.case_save, name='case_save'),
    path('expedientes/<uuid:case_id>/actuar/', views.case_decision, name='case_decision'),
    path('expedientes/<uuid:case_id>/documentos/', views.case_upload, name='case_upload'),
    path('expedientes/<uuid:case_id>/movimientos/', views.case_payment, name='case_payment'),
    path('expedientes/<uuid:case_id>/reconocimiento/', views.case_recognition, name='case_recognition'),
    path('expedientes/<uuid:case_id>/novedad-vacaciones/', views.case_vacation_interruption, name='case_vacation_interruption'),
    path('administracion/usuarios/', views.users, name='users'),
    path('administracion/usuarios/<int:user_id>/', views.user_access, name='user_access'),
    path('administracion/auditoria/', views.audit_log, name='audit'),
    path('parametros/', views.configuration, name='configuration'),
    path('procedimientos/', views.procedure, name='procedure'),
]

urlpatterns = legacy_urlpatterns + api_urlpatterns
handler403 = views.forbidden
handler404 = views.not_found
