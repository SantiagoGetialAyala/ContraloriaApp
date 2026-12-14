import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal
from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie
from .access import can_document, get_case, require_personnel_manager, require_role, visible_cases
from .forms import (
    BASE_FIELDS,
    CaseDataForm,
    DecisionForm,
    PaymentForm,
    PolicyForm,
    RecognitionForm,
    ScaleForm,
    SetupForm,
    UploadForm,
    UserAccessForm,
    UserForm,
    VacationInterruptionForm,
)
from .models import (
    AcuerdoSindical,
    CumplimientoAcuerdo,
    EMPLOYEE_DOC_CATEGORIES,
    KINDS,
    ROLES,
    Case,
    CompensatoryLedgerEntry,
    Dependencia,
    EmployeeDocument,
    Event,
    Holiday,
    LoginAttempt,
    PolicyVersion,
    Profile,
    TravelScale,
)
from . import acuerdos, services, vacations
from .net import client_ip
from .views import KIND_TITLES, ROLE_LABELS, decorate, filtered_cases, record_failure
from .workflows import (
    DOCS,
    FIELDS,
    WORKFLOWS,
    actor_for,
    actor_for_transition,
    completed_stage_keys,
    editable_step,
    role_names,
    stage_label,
    state_display,
    workflow,
)


class FieldSchemaBuilder:
    """Construye de forma orientada a objetos el esquema declarativo de campos para el frontend."""

    @classmethod
    def build(cls, keys, initial_data=None):
        initial_data = initial_data or {}
        scales = None
        schema = []
        for key in keys:
            if key not in FIELDS:
                continue
            definition = FIELDS[key]
            label = definition[0]
            field_type = definition[1]
            choices = []
            if field_type == 'choice' and len(definition) > 2:
                choices = [[c[0], c[1]] for c in definition[2]]
            elif field_type == 'scale':
                if scales is None:
                    scales = [[str(s.pk), str(s)] for s in TravelScale.objects.all()]
                choices = scales
            raw_val = initial_data.get(key)
            if field_type == 'bool':
                val = bool(raw_val) if raw_val is not None else False
            else:
                val = '' if raw_val is None else str(raw_val)
            schema.append({
                'key': key,
                'label': label,
                'type': field_type,
                'choices': choices,
                'value': val,
            })
        return schema


class CaseSerializer:
    """Serializador orientado a objetos para transformar expedientes y su contexto en DTOs JSON."""

    FINANCIAL_KEYS = {
        'start_date', 'end_date', 'days', 'incapacity_number', 'radication_number',
        'epicrisis_radication', 'resolution_number', 'resolution_radication',
        'resolution_date', 'payer_entity', 'requested', 'recognized',
        'employee_paid', 'employee_paid_on', 'employee_payment_ref',
        'finance_notice', 'accounting_reference', 'reconciliation_note',
        'balance_note', 'closure_note',
    }

    @classmethod
    def serialize_totals(cls, case):
        raw = services.totals(case)
        return {k: str(v) for k, v in raw.items()}

    @classmethod
    def serialize_summary(cls, case, user=None):
        decorate(case)
        employment = ''
        cedula = ''
        cargo = ''
        codigo = ''
        grado = ''
        hire_date = ''
        if hasattr(case.owner, 'profile'):
            p = case.owner.profile
            employment = p.get_employment_display()
            cedula = p.cedula or ''
            cargo = p.cargo or ''
            codigo = p.codigo or ''
            grado = p.grado or ''
            hire_date = p.hire_date.isoformat() if p.hire_date else ''
        return {
            'id': str(case.pk),
            'kind': case.kind,
            'kind_display': case.get_kind_display(),
            'reference': case.reference,
            'owner': {
                'id': case.owner_id,
                'username': case.owner.username,
                'full_name': case.owner.get_full_name() or case.owner.username,
                'employment': employment,
                'cedula': cedula,
                'cargo': cargo,
                'codigo': codigo,
                'grado': grado,
                'hire_date': hire_date,
            },
            'department': case.department,
            'stage': case.stage,
            'stage_label': case.stage_label,
            'progress': case.progress,
            'overdue': case.overdue,
            'due_at': case.due_at.isoformat() if case.due_at else None,
            'revision': case.revision,
            'policy_version': case.policy.version,
            'policy_confirmed': case.policy.confirmed,
            'created_at': case.created_at.isoformat(),
            'updated_at': case.updated_at.isoformat(),
            'data': cls.visible_data(case, user),
            'totals': cls.serialize_totals(case),
            'compensatory': services.compensatory_summary(case) if case.kind == 'compensatorio' else None,
        }

    @classmethod
    def visible_data(cls, case, user):
        if case.kind == 'incapacidad' and user and case.owner_id != user.pk and 'talento' not in role_names(user):
            return {key: value for key, value in case.data.items() if key in cls.FINANCIAL_KEYS}
        return case.data

    @classmethod
    def serialize_detail(cls, request, case):
        summary = cls.serialize_summary(case, request.user)
        user = request.user
        step = editable_step(case)
        if step:
            step['role_labels'] = [ROLE_LABELS.get(r, r) for r in step['roles']]
        can_edit = actor_for(user, case) or actor_for_transition(user, case)
        keys = BASE_FIELDS[case.kind] if step and step['key'] == 'borrador' else (step['fields'] if step else [])
        steps = workflow(case)
        completed = completed_stage_keys(case)
        serialized_steps = []
        for i, s in enumerate(steps):
            serialized_steps.append({
                'key': s['key'],
                'label': s['label'],
                'done': s['key'] in completed,
                'current': bool(step and s['key'] == step['key'] and case.stage not in services.TERMINAL),
                'role_labels': [ROLE_LABELS.get(r, r) for r in s['roles']],
            })

        roles = role_names(user)
        full = case.owner_id == user.pk or ('talento' in roles if case.kind == 'incapacidad' else bool(roles & {'talento', 'juridica', 'secretaria', 'autoridad', 'control'}))
        values = []
        for k, v in case.data.items():
            if k not in FIELDS or (not full and case.kind == 'incapacidad' and k not in cls.FINANCIAL_KEYS) or v == '' or v is None:
                continue
            definition = FIELDS[k]
            display_val = v
            if definition[1] == 'choice':
                display_val = dict(definition[2]).get(v, v)
            elif isinstance(v, bool):
                display_val = 'Sí' if v else 'No'
            values.append({'key': k, 'label': definition[0], 'value': str(display_val)})

        documents = []
        for d in case.documents.defer('content').select_related('uploaded_by'):
            if can_document(user, d):
                documents.append({
                    'id': d.pk,
                    'category': d.category,
                    'label': DOCS.get(d.category, d.category),
                    'name': d.name,
                    'size': d.size,
                    'sha256': d.sha256,
                    'uploaded_by': d.uploaded_by.get_full_name() or d.uploaded_by.username,
                    'created_at': d.created_at.isoformat(),
                    'preview_url': reverse('document_preview', args=[d.pk]),
                    'download_url': reverse('document_download', args=[d.pk]),
                })

        upload_cats = [
            {'key': c, 'label': DOCS.get(c, c)}
            for c in services.upload_categories(user, case)
        ]

        treasury_ok = services.treasury_allowed(user, case)
        payment_options = None
        if treasury_ok:
            pay_kinds = (
                [['recuperacion', 'Recuperación de recobro']]
                if case.kind == 'incapacidad'
                else [['desembolso', 'Desembolso de viáticos'], ['reintegro', 'Reintegro de viáticos']]
            )
            valid_cats = [x[0] for x in pay_kinds]
            evidences = [
                {
                    'id': d.pk,
                    'category': d.category,
                    'label': f"{DOCS.get(d.category, d.category)} · {d.name} · {d.created_at:%d/%m/%Y %H:%M}",
                }
                for d in case.documents.filter(category__in=valid_cats).defer('content')
            ]
            payment_options = {'kinds': pay_kinds, 'evidences': evidences}

        financial_entries = [
            {
                'id': e.pk,
                'kind': e.kind,
                'kind_display': e.get_kind_display(),
                'amount': str(e.amount),
                'paid_on': e.paid_on.isoformat(),
                'reference': e.reference,
                'actor': e.actor.get_full_name() or e.actor.username,
                'evidence_id': e.evidence_id,
                'download_url': reverse('document_download', args=[e.evidence_id]),
            }
            for e in case.financial_entries.select_related('actor').all()
        ]

        ledger_entries = []
        if case.kind == 'compensatorio':
            for entry in case.owner.compensatory_ledger.select_related('case', 'actor'):
                ledger_entries.append({
                    'id': entry.pk,
                    'kind': entry.kind,
                    'kind_display': entry.get_kind_display(),
                    'effective_on': entry.effective_on.isoformat(),
                    'minutes': entry.minutes,
                    'rule_reference': entry.rule_reference,
                    'case_id': str(entry.case_id),
                    'case_reference': entry.case.reference,
                    'actor': entry.actor.get_full_name() or entry.actor.username,
                })

        can_recognize = case.kind == 'incapacidad' and 'talento' in roles and case.stage in {'transcripcion', 'comprobante'}
        recognition_docs = []
        if can_recognize:
            recognition_docs = [
                {'id': d.pk, 'label': f"{d.name} · {d.created_at:%d/%m/%Y %H:%M}"}
                for d in case.documents.filter(category='reconocimiento').defer('content')
            ]

        vacation_data = None
        if case.kind == 'vacaciones':
            periods, problem = [], None
            try:
                for row in vacations.period_summary(case.owner):
                    periods.append({
                        'number': row['period'].number,
                        'label': row['period'].label,
                        'balance': row['balance'],
                        'reserved': row['reserved'],
                        'prescribes_on': row['prescribes_on'].isoformat(),
                        'prescribed': row['prescribed'],
                    })
            except ValidationError as exc:
                problem = ' '.join(exc.messages)
            can_interrupt = services.can_interrupt_vacation(user, case)
            suspension_desde = vacations.fecha_minima_suspension(case).isoformat() if can_interrupt else None
            interruption_docs = []
            if can_interrupt:
                interruption_docs = [
                    {'id': d.pk, 'label': f"{d.name} · {d.created_at:%d/%m/%Y %H:%M}"}
                    for d in case.documents.filter(category='novedad_vacaciones').defer('content')
                ]
            vacation_data = {
                'periods': periods,
                'problem': problem,
                'entries': [
                    {
                        'id': entry.pk,
                        'kind': entry.kind,
                        'kind_display': entry.get_kind_display(),
                        'effective_on': entry.effective_on.isoformat(),
                        'days': entry.days,
                        'period_label': entry.period.label,
                        'actor': entry.actor.get_full_name() or entry.actor.username,
                    }
                    for entry in case.vacation_entries.select_related('period', 'actor')
                ],
                'can_interrupt': can_interrupt,
                'interruption_documents': interruption_docs,
                'suspension_desde': suspension_desde,
                'owner_id': case.owner_id,
            }

        events_qs = case.events.select_related('actor').order_by('-created_at', '-id')
        if request.GET.get('history') != 'all':
            events_qs = events_qs.exclude(action__in=[
                'Expediente consultado', 'Documento visualizado', 'Documento descargado',
                'Acceso documental rechazado', 'Operación rechazada',
            ])
        event_page = Paginator(events_qs, 30).get_page(request.GET.get('history_page'))
        events_data = {
            'page': event_page.number,
            'num_pages': event_page.paginator.num_pages,
            'has_previous': event_page.has_previous(),
            'has_next': event_page.has_next(),
            'total': event_page.paginator.count,
            'items': [
                {
                    'id': e.pk,
                    'action': e.action,
                    'actor': (e.actor.get_full_name() or e.actor.username) if e.actor else 'Acceso sin autenticar',
                    'created_at': e.created_at.isoformat(),
                    'before': state_display(case, e.before),
                    'after': state_display(case, e.after),
                    'note': e.note if full else '',
                    'details': e.details if full else None,
                }
                for e in event_page.object_list
            ],
        }

        return {
            **summary,
            'correction_fields': case.correction_fields,
            'can_edit': can_edit,
            'can_return': bool(can_edit and case.stage not in {'borrador', 'correccion'} and step and 'owner' not in step['roles']),
            'can_reject': bool(can_edit and case.stage in {'revision', 'revision_soportes'}),
            'full_access': full,
            'treasury_allowed': treasury_ok,
            'can_recognize': can_recognize,
            'step': step,
            'steps': serialized_steps,
            'fields_schema': FieldSchemaBuilder.build(keys, case.data) if can_edit else [],
            'required_documents': [DOCS[d] for d in step['docs']] if step else [],
            'upload_categories': upload_cats,
            'documents': documents,
            'values': values,
            'financial_entries': financial_entries,
            'payment_options': payment_options,
            'recognition_documents': recognition_docs,
            'ledger_entries': ledger_entries,
            'vacation': vacation_data,
            'events': events_data,
        }


class BaseApiView(View):
    """Clase base orientada a objetos para todas las vistas de la API JSON."""

    require_authentication = True
    required_role = None

    def parse_body(self, request):
        if request.content_type and 'application/json' in request.content_type:
            try:
                body = json.loads(request.body.decode('utf-8') or '{}')
                if not isinstance(body, dict):
                    raise ValidationError('El cuerpo JSON debe ser un objeto.')
                return body
            except (json.JSONDecodeError, UnicodeDecodeError):
                raise ValidationError('El cuerpo JSON de la solicitud no es válido.')
        return request.POST.dict()

    def json_success(self, data=None, message=None, status=200):
        payload = {'ok': True}
        if message:
            payload['message'] = message
        if data is not None:
            payload['data'] = data
        return JsonResponse(payload, status=status)

    def json_error(self, errors, field_errors=None, status=400):
        if isinstance(errors, str):
            errors = [errors]
        return JsonResponse(
            {
                'ok': False,
                'errors': list(errors),
                'field_errors': field_errors or {},
            },
            status=status,
        )

    def format_form_errors(self, form):
        general = [str(e) for e in form.non_field_errors()]
        fields = {}
        for name, errs in form.errors.items():
            if name == '__all__':
                continue
            fields[name] = [str(e) for e in errs]
            label = form.fields[name].label if name in form.fields and form.fields[name].label else name
            for err in errs:
                general.append(f'{label}: {err}')
        if not general:
            general = ['Verifique los datos ingresados en el formulario.']
        return general, fields

    def dispatch(self, request, *args, **kwargs):
        try:
            if self.require_authentication and not request.user.is_authenticated:
                return self.json_error('Sesión requerida. Ingrese nuevamente.', status=401)
            if self.required_role:
                require_role(request.user, self.required_role)
            return super().dispatch(request, *args, **kwargs)
        except ValidationError as exc:
            record_failure(request, exc, getattr(self, 'current_case', None))
            return self.json_error(exc.messages, status=400)
        except PermissionDenied as exc:
            record_failure(request, exc, getattr(self, 'current_case', None))
            msg = str(exc) or 'Su usuario no tiene permisos para realizar esta acción.'
            return self.json_error(msg, status=403)
        except Http404:
            return self.json_error('No encontramos el recurso solicitado.', status=404)


@method_decorator(ensure_csrf_cookie, name='dispatch')
class SessionApiView(BaseApiView):
    """Devuelve el estado actual de la sesión, usuario y permisos de navegación."""

    require_authentication = False

    def get(self, request):
        needs_setup = not User.objects.exists()
        if not request.user.is_authenticated:
            return self.json_success({
                'authenticated': False,
                'needs_setup': needs_setup,
                'user': None,
            })
        user = request.user
        roles = role_names(user)
        department = user.profile.department if hasattr(user, 'profile') else ''
        employment = user.profile.get_employment_display() if hasattr(user, 'profile') else ''
        return self.json_success({
            'authenticated': True,
            'needs_setup': False,
            'user': {
                'id': user.pk,
                'username': user.username,
                'full_name': user.get_full_name() or user.username,
                'department': department,
                'employment': employment,
                'roles': sorted(roles),
                'role_labels': [label for key, label in ROLES if key in roles],
                'nav_admin': 'administrador' in roles,
                'nav_authority': 'autoridad' in roles,
                'can_configure': bool(roles & {'autoridad', 'administrador', 'talento', 'presupuesto', 'control'}),
            },
        })


class SetupApiView(BaseApiView):
    """Configuración del primer administrador local."""

    require_authentication = False

    def post(self, request):
        if User.objects.exists():
            return self.json_error('La configuración inicial ya fue realizada.', status=400)
        if settings.PRODUCTION or request.META.get('REMOTE_ADDR') not in {'127.0.0.1', '::1'}:
            raise PermissionDenied('La configuración inicial web solo está disponible localmente.')
        body = self.parse_body(request)
        form = SetupForm(body)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        with transaction.atomic():
            if User.objects.exists():
                return self.json_error('La configuración inicial ya fue realizada.', status=400)
            data = form.cleaned_data
            user = User.objects.create_user(data['username'], password=data['password'], first_name=data['name'])
            services.apply_profile(Profile.objects.create(user=user), data)
            user.groups.add(Group.objects.get_or_create(name='administrador')[0])
            services.audit(None, user, 'Administrador inicial creado')
        login(request, user)
        return self.json_success(message='Administrador creado. Registre los usuarios y asigne sus roles.')


class LoginApiView(BaseApiView):
    """Autenticación de usuario con protección por intentos fallidos."""

    require_authentication = False

    def post(self, request):
        if not User.objects.exists():
            return self.json_error('Primero debe configurar el administrador inicial.', status=400)
        body = self.parse_body(request)
        username = str(body.get('username', ''))[:150]
        key = hashlib.sha256((client_ip(request) + '|' + username.casefold()).encode()).hexdigest()
        now = timezone.now()
        attempt = LoginAttempt.objects.filter(key=key).first()
        if attempt and attempt.failures >= 5 and attempt.last_attempt > now - timedelta(minutes=15):
            return self.json_error('Demasiados intentos. Intente nuevamente en 15 minutos.', status=429)
        form = AuthenticationForm(request, data=body)
        if form.is_valid():
            login(request, form.get_user())
            LoginAttempt.objects.filter(key=key).delete()
            services.audit(None, request.user, 'Inicio de sesión')
            return self.json_success(message='Sesión iniciada correctamente.')
        with transaction.atomic():
            attempt, _ = LoginAttempt.objects.get_or_create(key=key, defaults={'last_attempt': now})
            if attempt.last_attempt < now - timedelta(minutes=15):
                attempt.failures = 0
            attempt.failures += 1
            attempt.last_attempt = now
            attempt.save()
        services.audit(None, None, 'Inicio de sesión rechazado', result='rechazado', attempt_key=key)
        return self.json_error('Usuario o contraseña incorrectos.', status=400)


class LogoutApiView(BaseApiView):
    """Cierre de sesión."""

    def post(self, request):
        services.audit(None, request.user, 'Cierre de sesión')
        logout(request)
        return self.json_success(message='Sesión finalizada.')


class PasswordChangeApiView(BaseApiView):
    """Cambio de contraseña de la cuenta activa."""

    def post(self, request):
        body = self.parse_body(request)
        form = PasswordChangeForm(request.user, body)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        user = form.save()
        update_session_auth_hash(request, user)
        services.audit(None, user, 'Contraseña actualizada')
        return self.json_success(message='Contraseña actualizada.')


class DashboardApiView(BaseApiView):
    """Panel general con indicadores, bandeja de trabajo, alertas y resumen financiero."""

    def get(self, request):
        cases = list(filtered_cases(request, None).prefetch_related('financial_entries'))
        stats = {
            'total': len(cases),
            'active': 0,
            'closed': 0,
            'review': 0,
            'overdue': 0,
            'rejected': 0,
            'recovered': Decimal('0'),
            'pending': Decimal('0'),
            'committed': Decimal('0'),
            'executed': Decimal('0'),
            'payments': Decimal('0'),
            'legalizations': 0,
            'approved_trips': 0,
            'inc_review': 0,
            'inc_recoveries': 0,
            'trip_rejected': 0,
            'trip_commissions': 0,
            'trip_paid': 0,
            'comp_pending': 0,
            'comp_authorized': 0,
            'comp_balance': 0,
        }
        tasks, alerts = [], []
        kinds = {
            'incapacidad': {'name': 'Incapacidades', 'count': 0, 'closed': 0},
            'viatico': {'name': 'Viáticos', 'count': 0, 'closed': 0},
            'compensatorio': {'name': 'Compensatorios', 'count': 0, 'closed': 0},
            'vacaciones': {'name': 'Vacaciones', 'count': 0, 'closed': 0},
        }
        for vac_alert in vacations.alerts(request.user, cases):
            vac_case = vac_alert.get('case')
            alerts.append({
                'case_id': str(vac_case.pk) if vac_case else None,
                'reference': vac_case.reference if vac_case else '',
                'label': vac_alert['label'],
                'date': vac_alert['date'].isoformat() if vac_alert.get('date') else '',
            })
        for case in cases:
            decorate(case)
            kinds[case.kind]['count'] += 1
            if case.stage == 'cerrado':
                stats['closed'] += 1
                kinds[case.kind]['closed'] += 1
            elif case.stage == 'rechazado':
                stats['rejected'] += 1
            else:
                stats['active'] += 1
            if case.stage == 'revision':
                stats['review'] += 1
            if case.overdue:
                stats['overdue'] += 1
                alerts.append({
                    'case_id': str(case.pk),
                    'reference': case.reference,
                    'label': 'Plazo de etapa vencido',
                    'date': case.due_at.date().isoformat() if case.due_at else '',
                })
            if case.stage == 'correccion':
                alerts.append({
                    'case_id': str(case.pk),
                    'reference': case.reference,
                    'label': 'Documentación por corregir',
                    'date': case.updated_at.date().isoformat(),
                })
            if actor_for(request.user, case) or actor_for_transition(request.user, case):
                tasks.append(case)
                step = editable_step(case)
                existing = set(case.documents.values_list('category', flat=True))
                missing = [DOCS[k] for k in step['docs'] if k not in existing]
                if missing:
                    alerts.append({
                        'case_id': str(case.pk),
                        'reference': case.reference,
                        'label': 'Faltan documentos: ' + ', '.join(missing),
                        'date': case.updated_at.date().isoformat(),
                    })
            money = services.totals(case)
            if case.kind == 'incapacidad':
                if case.stage == 'revision':
                    stats['inc_review'] += 1
                if money['pending'] > 0:
                    stats['inc_recoveries'] += 1
                stats['recovered'] += money['recovered']
                stats['pending'] += money['pending']
                if case.data.get('start_date') and case.stage not in services.TERMINAL:
                    for milestone in case.policy.config.get('milestones', []):
                        when = date.fromisoformat(case.data['start_date']) + timedelta(days=milestone['day'] - 1)
                        if when <= timezone.localdate() and (case.owner_id == request.user.pk or milestone['role'] in role_names(request.user)):
                            alerts.append({
                                'case_id': str(case.pk),
                                'reference': case.reference,
                                'label': milestone['label'],
                                'date': when.isoformat(),
                            })
            elif case.kind == 'viatico':
                if case.stage == 'rechazado':
                    stats['trip_rejected'] += 1
                if case.stage == 'comision':
                    stats['trip_commissions'] += 1
                if money['paid'] > 0:
                    stats['trip_paid'] += 1
                stats['committed'] += money['committed']
                stats['executed'] += money['executed']
                stats['payments'] += money['paid']
                if any(event.action == 'Etapa completada' and event.before == 'autorizacion' for event in case.workflow_events):
                    stats['approved_trips'] += 1
                if case.stage in {'comision', 'legalizacion', 'revision_legalizacion', 'conciliacion'}:
                    stats['legalizations'] += 1
            elif case.kind == 'compensatorio':
                if case.stage in {'revision_soportes', 'validacion_saldo', 'autorizacion_tiempo', 'autorizacion_compensatorio'}:
                    stats['comp_pending'] += 1
                if case.compensatory_entries.filter(kind='debito').exists():
                    stats['comp_authorized'] += 1

        stats['comp_balance'] = services.compensatory_balance(request.user)['balance']
        latest_policies = {policy.kind: policy for policy in PolicyVersion.objects.order_by('kind', 'version')}
        provisional = any(kind not in latest_policies or not latest_policies[kind].confirmed for kind in WORKFLOWS)
        serialized_stats = {k: str(v) if isinstance(v, Decimal) else v for k, v in stats.items()}
        return self.json_success({
            'today': timezone.localdate().isoformat(),
            'provisional': provisional,
            'task_count': len(tasks),
            'stats': serialized_stats,
            'kinds': kinds,
            'tasks': [CaseSerializer.serialize_summary(c, request.user) for c in tasks[:8]],
            'recent': [CaseSerializer.serialize_summary(c, request.user) for c in cases[:6]],
            'alerts': alerts[:8],
        })


class CaseModuleApiView(BaseApiView):
    """Listado filtrado/paginado por módulo y creación de nuevos borradores."""

    TITLES = KIND_TITLES
    CREATE_TITLES = {
        'incapacidad': 'Nueva incapacidad',
        'viatico': 'Nueva comisión',
        'compensatorio': 'Nuevo registro de tiempo trabajado',
        'vacaciones': 'Nueva solicitud de vacaciones',
    }

    def validate_kind(self, kind):
        if kind not in WORKFLOWS:
            raise Http404

    @staticmethod
    def dias_sugeridos(user):
        """Días que propone el formulario: lo disponible en el periodo más antiguo, máximo 15."""
        try:
            for row in vacations.period_summary(user):
                libres = row['balance'] - row['reserved']
                if libres > 0 and not row['prescribed']:
                    return min(vacations.DAYS_PER_PERIOD, libres)
        except ValidationError:
            pass
        return vacations.DAYS_PER_PERIOD

    def get(self, request, kind):
        self.validate_kind(kind)
        if request.GET.get('schema') == '1':
            initial = {'business_days': self.dias_sugeridos(request.user)} if kind == 'vacaciones' else None
            return self.json_success({
                'kind': kind,
                'title': self.CREATE_TITLES[kind],
                'fields_schema': FieldSchemaBuilder.build(BASE_FIELDS[kind], initial),
            })
        queryset = filtered_cases(request, kind)
        page_obj = Paginator(queryset, 15).get_page(request.GET.get('page'))
        states = [[s['key'], s['label']] for s in WORKFLOWS[kind]] + [
            ['correccion', 'En corrección'],
            ['cerrado', 'Cerrado'],
            ['rechazado', 'Rechazado'],
        ]
        query = request.GET.copy()
        query.pop('page', None)
        query_str = query.urlencode()
        report_url = reverse('report', args=[kind]) + (f'?{query_str}' if query_str else '')
        return self.json_success({
            'kind': kind,
            'title': self.TITLES[kind],
            'count': queryset.count(),
            'states': states,
            'report_url': report_url,
            'page': page_obj.number,
            'num_pages': page_obj.paginator.num_pages,
            'has_previous': page_obj.has_previous(),
            'has_next': page_obj.has_next(),
            'cases': [CaseSerializer.serialize_summary(c, request.user) for c in page_obj.object_list],
            'fields_schema': FieldSchemaBuilder.build(BASE_FIELDS[kind]),
        })

    def post(self, request, kind):
        self.validate_kind(kind)
        body = self.parse_body(request)
        body.setdefault('revision', 1)
        form = CaseDataForm(body, keys=BASE_FIELDS[kind])
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        case = services.create_case(request.user, kind, form.cleaned_data)
        return self.json_success(
            {'case': CaseSerializer.serialize_detail(request, case)},
            message='Borrador guardado. Adjunte los soportes para enviarlo a revisión.',
            status=201,
        )


class CaseDetailApiView(BaseApiView):
    """Consulta detallada de un expediente."""

    def get(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        services.audit(case, request.user, 'Expediente consultado', before=case.stage, after=case.stage)
        return self.json_success(CaseSerializer.serialize_detail(request, case))


class CaseSaveApiView(BaseApiView):
    """Guardado de datos de la etapa activa del expediente."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        step = editable_step(case)
        if not step:
            raise PermissionDenied('Esta etapa no admite edición de datos.')
        keys = BASE_FIELDS[case.kind] if step['key'] == 'borrador' else step['fields']
        body = self.parse_body(request)
        form = CaseDataForm(body, keys=keys)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            record_failure(request, ValidationError('Datos rechazados: ' + ', '.join(form.errors)), case)
            return self.json_error(errors, field_errors, status=400)
        updated = services.save_data(request.user, case.pk, form.cleaned_data['revision'], form.cleaned_data)
        return self.json_success(
            CaseSerializer.serialize_detail(request, updated),
            message='Datos guardados.',
        )


class CaseDecisionApiView(BaseApiView):
    """Ejecución de transiciones de estado (advance, return, reject, note)."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        body = self.parse_body(request)
        form = DecisionForm(body)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        updated = services.transition(request.user, case.pk, d['revision'], d['action'], d['note'])
        return self.json_success(
            CaseSerializer.serialize_detail(request, updated),
            message='Actuación registrada.',
        )


class CaseUploadApiView(BaseApiView):
    """Incorporación de documentos soporte al expediente."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        form = UploadForm(request.POST, request.FILES, categories=services.upload_categories(request.user, case))
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            record_failure(request, ValidationError('Documento rechazado: ' + ', '.join(form.errors)), case)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        services.upload(request.user, case.pk, d['revision'], d['category'], d['file'])
        case.refresh_from_db()
        return self.json_success(
            CaseSerializer.serialize_detail(request, case),
            message='Documento incorporado al expediente.',
        )


class CasePaymentApiView(BaseApiView):
    """Registro de movimientos financieros (recuperación, desembolso, reintegro)."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        body = self.parse_body(request)
        form = PaymentForm(body, case=case)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            record_failure(request, ValidationError('Movimiento rechazado: ' + ', '.join(form.errors)), case)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        services.record_payment(request.user, case.pk, d['revision'], d)
        case.refresh_from_db()
        return self.json_success(
            CaseSerializer.serialize_detail(request, case),
            message='Movimiento financiero registrado.',
        )


class CaseRecognitionApiView(BaseApiView):
    """Registro de reconocimiento adicional en recobro de incapacidades."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        body = self.parse_body(request)
        form = RecognitionForm(body, case=case)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            record_failure(request, ValidationError('Reconocimiento rechazado: valores o soporte no válidos.'), case)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        updated = services.additional_recognition(
            request.user,
            case.pk,
            d['revision'],
            d['recognized'],
            d['note'],
            d['document_id'].pk,
        )
        return self.json_success(
            CaseSerializer.serialize_detail(request, updated),
            message='Reconocimiento actualizado.',
        )


class CaseVacationInterruptionApiView(BaseApiView):
    """Registro de suspensión o aplazamiento de vacaciones concedidas."""

    def post(self, request, case_id):
        case = get_case(request.user, case_id)
        self.current_case = case
        body = self.parse_body(request)
        form = VacationInterruptionForm(body, request.FILES, case=case)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            record_failure(request, ValidationError('Suspensión de vacaciones rechazada: ' + ', '.join(form.errors)), case)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        if d.get('file'):
            updated = services.suspend_vacation_with_file(
                request.user, case.pk, d['revision'], d['on_date'], d['reason'], d['file'], d['acto_numero'], d['acto_fecha'],
            )
        else:
            updated = services.interrupt_vacation(
                request.user, case.pk, d['revision'], 'suspension', d['on_date'], d['reason'], d['document_id'].pk,
                d['acto_numero'], d['acto_fecha'],
            )
        return self.json_success(
            CaseSerializer.serialize_detail(request, updated),
            message='Vacaciones suspendidas. Los días no disfrutados volvieron al periodo.',
        )


class VacationHistoryApiView(BaseApiView):
    """Historial de vacaciones de un funcionario: periodos, salidas, suspensiones y días pendientes."""

    def get(self, request, user_id):
        employee = get_object_or_404(User.objects.select_related('profile'), pk=user_id)
        if not vacations.puede_ver_historial(request.user, employee):
            raise PermissionDenied('Solo el funcionario, su jefe y Talento Humano pueden ver este historial.')
        profile = getattr(employee, 'profile', None)
        try:
            periodos = vacations.historial(employee)
            problema = ''
        except ValidationError as exc:
            periodos, problema = [], ' '.join(exc.messages)
        return self.json_success({
            'persona': {
                'id': employee.pk,
                'nombre': employee.get_full_name() or employee.username,
                'dependencia': profile.department if profile else '',
                'cargo': profile.cargo if profile else '',
                'ingreso': profile.hire_date.isoformat() if profile and profile.hire_date else '',
            },
            'hoy': timezone.localdate().isoformat(),
            'minimo_primera_salida': vacations.DIAS_MINIMOS_PRIMERA_SALIDA,
            'problema': problema,
            'periodos': periodos,
            'pendientes_total': sum(p['pendientes'] for p in periodos if not p['prescrito']),
        })


class VacationPreviewApiView(BaseApiView):
    def get(self, request):
        try:
            start = date.fromisoformat(request.GET.get('start', ''))
            days = int(request.GET.get('days', ''))
        except (ValueError, TypeError):
            raise ValidationError('Indique una fecha válida y la cantidad de días hábiles.')
        if not 1 <= days <= 15:
            raise ValidationError('Indique entre 1 y 15 días hábiles.')
        end = vacations.add_business_days(start, days)
        return self.json_success({
            'end': end.isoformat(),
            'return_date': vacations.next_business_day(end).isoformat(),
        })


class VacationDashboardApiView(BaseApiView):
    """Panel integral y calendario anual/mensual de Gestión de Vacaciones."""

    def get(self, request):
        today = timezone.localdate()
        try:
            year = int(request.GET.get('year') or today.year)
        except (TypeError, ValueError):
            year = today.year
        year = max(2020, min(2035, year))

        if not Holiday.objects.filter(date__year=year).exists():
            vacations.load_holidays(year)
        if not Holiday.objects.filter(date__year=year + 1).exists():
            vacations.load_holidays(year + 1)

        holidays = [
            {'date': h.date.isoformat(), 'name': h.name}
            for h in Holiday.objects.filter(date__year__in=[year, year + 1]).order_by('date')
        ]

        roles = role_names(request.user)
        can_manage_all = bool(roles & {'talento', 'autoridad', 'control', 'secretaria', 'administrador'})
        is_talento = 'talento' in roles

        visible_vac_cases = list(
            visible_cases(request.user)
            .filter(kind='vacaciones')
            .exclude(stage='rechazado')
            .select_related('owner', 'owner__profile', 'policy')
            .order_by('data__start_date', '-created_at')
        )

        employees_qs = User.objects.filter(is_active=True).select_related('profile', 'profile__dependencia').order_by('first_name', 'username')
        if not can_manage_all:
            user_dept = getattr(getattr(request.user, 'profile', None), 'department', '')
            employees_qs = employees_qs.filter(
                Q(pk=request.user.pk)
                | Q(profile__dependencia__jefe=request.user)
                | (Q(profile__department=user_dept) if user_dept else Q(pk=request.user.pk))
            )

        employees_data = []
        emp_period_map = {}
        dependencias_set = set()

        for d in Dependencia.objects.order_by('name'):
            if d.name:
                dependencias_set.add(d.name)

        for emp in employees_qs:
            prof = getattr(emp, 'profile', None)
            dept_name = (prof.department if prof else '') or 'General'
            dependencias_set.add(dept_name)
            employment = prof.employment if prof else 'funcionario'
            cargo = (prof.cargo if prof and prof.cargo else (prof.get_employment_display() if prof else 'Funcionario'))
            hire_date_str = prof.hire_date.isoformat() if (prof and prof.hire_date) else ''
            periods_list = []
            total_balance = 0
            problem = None
            if employment == 'funcionario':
                try:
                    for row in vacations.period_summary(emp, today):
                        p_obj = row['period']
                        bal = row['balance']
                        if not row['prescribed'] and bal > 0:
                            total_balance += bal
                        periods_list.append({
                            'number': p_obj.number,
                            'label': p_obj.label,
                            'service_from': p_obj.service_from.isoformat(),
                            'service_to': p_obj.service_to.isoformat(),
                            'balance': bal,
                            'reserved': row['reserved'],
                            'prescribes_on': row['prescribes_on'].isoformat(),
                            'prescribed': row['prescribed'],
                        })
                except ValidationError as exc:
                    problem = ' '.join(exc.messages)

            emp_info = {
                'id': emp.pk,
                'username': emp.username,
                'name': emp.get_full_name() or emp.username,
                'role': cargo,
                'dept': dept_name,
                'employment': employment,
                'hire_date': hire_date_str,
                'total_balance': total_balance,
                'periods': periods_list,
                'problem': problem,
            }
            employees_data.append(emp_info)
            emp_period_map[emp.pk] = emp_info

        schedule_items = []
        granted_count = 0
        in_progress_count = 0

        for case in visible_vac_cases:
            decorate(case)
            data = case.data or {}
            if data.get('interruption_kind') == 'aplazamiento':
                continue
            start_str = data.get('start_date') or ''
            end_str = data.get('end_date') or start_str
            if start_str and not (start_str.startswith(str(year)) or end_str.startswith(str(year))):
                continue

            if case.stage in {'disfrute', 'cerrado'}:
                granted_count += 1
                status_code = 'suspendida' if data.get('interruption_kind') == 'suspension' else 'concedida'
            else:
                in_progress_count += 1
                status_code = 'en_tramite'

            emp_info = emp_period_map.get(case.owner_id, {})
            prof = getattr(case.owner, 'profile', None)
            cargo = (prof.cargo if prof and prof.cargo else (prof.get_employment_display() if prof else 'Funcionario'))
            dept_name = case.department or (prof.department if prof else 'General')
            dependencias_set.add(dept_name)

            schedule_items.append({
                'id': str(case.pk),
                'case_id': str(case.pk),
                'reference': case.reference,
                'employee_id': case.owner_id,
                'name': case.owner.get_full_name() or case.owner.username,
                'role': cargo,
                'dept': dept_name,
                'start': start_str,
                'end': end_str,
                'return_date': data.get('return_date') or '',
                'business_days': int(data.get('business_days') or 15),
                'calendar_days': int(data.get('days') or 0),
                'stage': case.stage,
                'stage_label': case.stage_label,
                'status': status_code,
                'period_label': data.get('period_label') or 'Periodo por asignar',
                'balance_days': emp_info.get('total_balance', 15),
            })

        own_info = emp_period_map.get(request.user.pk)
        own_balance = own_info['total_balance'] if own_info else 0

        services.audit(None, request.user, 'Panel de gestión de vacaciones consultado', year=year, count=len(schedule_items))
        return self.json_success({
            'today': today.isoformat(),
            'year': year,
            'can_manage_all': can_manage_all,
            'is_talento': is_talento,
            'dependencias': sorted(d for d in dependencias_set if d),
            'holidays': holidays,
            'schedule': schedule_items,
            'employees': employees_data,
            'stats': {
                'total_cases': len(schedule_items),
                'granted_count': granted_count,
                'in_progress_count': in_progress_count,
                'own_balance': own_balance,
            },
        })

    def post(self, request):
        body = self.parse_body(request)
        action = body.get('action')
        if action == 'initial_balance':
            employee = get_object_or_404(User, pk=int(body.get('employee_id') or 0))
            period_number = int(body.get('period_number') or 1)
            days = int(body.get('days') or 0)
            note = str(body.get('note') or '').strip()
            services.register_initial_vacation_days(request.user, employee, period_number, days, note)
            return self.json_success(message='Saldo inicial de vacaciones registrado.')
        elif action == 'save_holiday':
            roles = role_names(request.user)
            if not roles & {'talento', 'autoridad', 'administrador'}:
                raise PermissionDenied('Solo Talento Humano puede gestionar el calendario de festivos.')
            raw_date = str(body.get('date') or '').strip()
            name = str(body.get('name') or '').strip()
            if not raw_date or not name:
                raise ValidationError('Indique la fecha y el nombre del día festivo.')
            h_date = date.fromisoformat(raw_date)
            holiday, _ = Holiday.objects.update_or_create(date=h_date, defaults={'name': name})
            services.audit(None, request.user, 'Festivo registrado o actualizado', date=h_date.isoformat(), name=holiday.name)
            return self.json_success(message=f'Festivo «{holiday.name}» guardado para el {h_date.isoformat()}.')
        elif action == 'load_year_holidays':
            roles = role_names(request.user)
            if not roles & {'talento', 'autoridad', 'administrador'}:
                raise PermissionDenied('Solo Talento Humano puede precargar festivos oficiales.')
            target_year = int(body.get('year') or timezone.localdate().year)
            created = vacations.load_holidays(target_year)
            services.audit(None, request.user, 'Festivos anuales precargados', year=target_year, created=created)
            return self.json_success(message=f'Festivos de Colombia para {target_year} verificados ({created} nuevos).')
        return self.json_error('Acción de vacaciones desconocida.', status=400)


class CompensatoryCalendarApiView(BaseApiView):
    """Consulta del calendario de compensatorios autorizados y saldos personales."""

    def get(self, request):
        visible = visible_cases(request.user).filter(kind='compensatorio')
        entries = list(
            CompensatoryLedgerEntry.objects.filter(kind='debito', case__in=visible)
            .select_related('employee', 'case', 'actor')
        )
        entries.sort(
            key=lambda entry: (
                entry.case.data.get('request_start_date', ''),
                entry.employee.get_full_name() or entry.employee.username,
            )
        )
        services.audit(None, request.user, 'Calendario de compensatorios consultado', count=len(entries))
        return self.json_success({
            'today': timezone.localdate().isoformat(),
            'own_balance': services.compensatory_balance(request.user),
            'entries': [
                {
                    'id': e.pk,
                    'request_start_date': e.case.data.get('request_start_date', ''),
                    'request_end_date': e.case.data.get('request_end_date', ''),
                    'employee': e.employee.get_full_name() or e.employee.username,
                    'minutes': e.minutes,
                    'department': e.case.department,
                    'case_id': str(e.case_id),
                    'case_reference': e.case.reference,
                    'actor': e.actor.get_full_name() or e.actor.username,
                    'created_at': e.created_at.isoformat(),
                }
                for e in entries
            ],
        })


class ProcedureApiView(BaseApiView):
    """Matriz técnica de procedimientos, etapas, campos y documentos."""

    def get(self, request):
        modules = []
        titles = KIND_TITLES
        for kind, stages in WORKFLOWS.items():
            policy = PolicyVersion.objects.filter(kind=kind).order_by('-version').first()
            if policy:
                stages = workflow(Case(kind=kind, policy=policy))
            serialized_stages = []
            for idx, s in enumerate(stages, start=1):
                serialized_stages.append({
                    'number': idx,
                    'key': s['key'],
                    'label': s['label'],
                    'roles': [ROLE_LABELS.get(r, r) for r in s['roles']],
                    'fields': [FIELDS[k][0] for k in s['fields'] if k in FIELDS],
                    'docs': [DOCS[d] for d in s['docs'] if d in DOCS],
                })
            modules.append({
                'kind': kind,
                'title': titles[kind],
                'confirmed': bool(policy and policy.confirmed),
                'version': policy.version if policy else None,
                'stages': serialized_stages,
            })
        return self.json_success({'modules': modules})


class ConfigurationApiView(BaseApiView):
    """Consulta y registro de versiones normativas y escalas de viáticos."""

    def check_view_permission(self, user):
        roles = role_names(user)
        if not roles & {'autoridad', 'administrador', 'talento', 'presupuesto', 'control'}:
            raise PermissionDenied('No tiene permisos para consultar parámetros normativos.')
        return 'autoridad' in roles

    def get(self, request):
        can_approve = self.check_view_permission(request.user)
        policies = [
            {
                'id': p.pk,
                'kind': p.kind,
                'kind_display': p.get_kind_display(),
                'version': p.version,
                'confirmed': p.confirmed,
                'source': p.source,
                'source_pages': p.source_pages,
                'approval_reference': p.approval_reference,
                'config': p.config,
                'created_by': (p.created_by.get_full_name() or p.created_by.username) if p.created_by else '',
                'created_at': p.created_at.isoformat(),
            }
            for p in PolicyVersion.objects.select_related('created_by')
        ]
        scales = [
            {
                'id': s.pk,
                'name': s.name,
                'category': s.category,
                'destination': s.destination,
                'valid_from': s.valid_from.isoformat(),
                'valid_until': s.valid_until.isoformat(),
                'overnight_rate': str(s.overnight_rate),
                'day_rate': str(s.day_rate),
                'source': s.source,
                'approval_reference': s.approval_reference,
                'approved_by': s.approved_by.get_full_name() or s.approved_by.username,
                'created_at': s.created_at.isoformat(),
            }
            for s in TravelScale.objects.select_related('approved_by')
        ]
        return self.json_success({
            'can_approve': can_approve,
            'kinds': [[k, label] for k, label in KINDS],
            'policies': policies,
            'scales': scales,
        })

    def post(self, request):
        require_role(request.user, 'autoridad')
        body = self.parse_body(request)
        form_type = body.get('form_type')
        if form_type == 'scale':
            form = ScaleForm(body)
            if not form.is_valid():
                errors, field_errors = self.format_form_errors(form)
                return self.json_error(errors, field_errors, status=400)
            with transaction.atomic():
                scale = form.save(commit=False)
                scale.approved_by = request.user
                scale.save()
                services.audit(
                    None,
                    request.user,
                    'Escala versionada registrada',
                    scale_id=scale.pk,
                    source=scale.source,
                    approval_reference=scale.approval_reference,
                )
            return self.json_success(message='Escala registrada. Sus valores permanecerán inmutables.', status=201)
        elif form_type == 'policy':
            if isinstance(body.get('config'), dict):
                body = {**body, 'config': json.dumps(body['config'])}
            form = PolicyForm(body)
            if not form.is_valid():
                errors, field_errors = self.format_form_errors(form)
                return self.json_error(errors, field_errors, status=400)
            with transaction.atomic():
                d = form.cleaned_data
                latest = PolicyVersion.objects.filter(kind=d['kind']).first()
                policy = PolicyVersion.objects.create(
                    **d,
                    version=latest.version + 1 if latest else 1,
                    created_by=request.user,
                )
                services.audit(
                    None,
                    request.user,
                    'Versión de procedimiento aprobada',
                    policy_id=policy.pk,
                    kind=policy.kind,
                    version=policy.version,
                    approval_reference=policy.approval_reference,
                )
            return self.json_success(message='Versión aprobada. Se aplicará a nuevos expedientes.', status=201)
        return self.json_error('Formulario desconocido.', status=400)


class UsersApiView(BaseApiView):
    """Administración del directorio de usuarios y creación de cuentas."""

    required_role = 'administrador'

    def get(self, request):
        users_list = []
        for u in User.objects.select_related('profile', 'profile__dependencia').prefetch_related('groups').order_by('username'):
            profile = getattr(u, 'profile', None)
            dependencia = getattr(profile, 'dependencia', None)
            users_list.append({
                'id': u.pk,
                'username': u.username,
                'full_name': u.get_full_name() or u.username,
                'department': profile.department if profile else '',
                'employment': profile.employment if profile else 'funcionario',
                'employment_display': profile.get_employment_display() if profile else 'Funcionario',
                'cedula': (profile.cedula or '') if profile else '',
                'cargo': profile.cargo if profile else '',
                'codigo': profile.codigo if profile else '',
                'grado': profile.grado if profile else '',
                'hire_date': profile.hire_date.isoformat() if (profile and profile.hire_date) else '',
                'is_jefe': bool(dependencia and dependencia.jefe_id == u.pk),
                'is_active': u.is_active,
                'roles': [g.name for g in u.groups.all()],
            })
        return self.json_success({
            'users': users_list,
            'available_roles': [[k, label] for k, label in ROLES],
            'employments': [['funcionario', 'Funcionario'], ['contratista', 'Contratista']],
        })

    def post(self, request):
        body = self.parse_body(request)
        form = UserForm(body)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        with transaction.atomic():
            d = form.cleaned_data
            user = User.objects.create_user(d['username'], password=d['password'], first_name=d['name'])
            services.apply_profile(Profile.objects.create(user=user), d)
            user.groups.set([Group.objects.get_or_create(name=r)[0] for r in d['roles']])
            services.audit(None, request.user, 'Usuario creado', target_user=user.pk, roles=d['roles'])
        return self.json_success(message='Usuario creado.', status=201)


class UserAccessApiView(BaseApiView):
    """Actualización de roles, estado activo, datos laborales y contraseña de un usuario."""

    required_role = 'administrador'

    def post(self, request, user_id):
        target_user = get_object_or_404(User, pk=user_id)
        body = self.parse_body(request)
        form = UserAccessForm(body, user=target_user)
        if not form.is_valid():
            errors, field_errors = self.format_form_errors(form)
            return self.json_error(errors, field_errors, status=400)
        d = form.cleaned_data
        with transaction.atomic():
            if (
                (not d['active'] or 'administrador' not in d['roles'])
                and 'administrador' in role_names(target_user)
                and not User.objects.filter(is_active=True, groups__name='administrador').exclude(pk=target_user.pk).exists()
            ):
                return self.json_error('Debe conservar al menos un administrador activo.', status=400)
            target_user.is_active = d['active']
            if d['password']:
                target_user.set_password(d['password'])
            target_user.save()
            profile = Profile.objects.filter(user=target_user).select_related('dependencia').first() or Profile(user=target_user, department='')
            d['department'] = d.get('department') or profile.department
            d['employment'] = d.get('employment') or profile.employment
            if d['department']:
                services.apply_profile(profile, d)
            target_user.groups.set([Group.objects.get_or_create(name=r)[0] for r in d['roles']])
            services.audit(
                None,
                request.user,
                'Permisos de usuario actualizados',
                target_user=target_user.pk,
                roles=d['roles'],
                active=d['active'],
                password_reset=bool(d['password']),
            )
        return self.json_success(message='Acceso actualizado.')


class AuditApiView(BaseApiView):
    """Consulta paginada de la bitácora de auditoría del sistema."""

    required_role = 'administrador'

    def get(self, request):
        events_qs = Event.objects.select_related('actor', 'case').order_by('-created_at', '-id')
        page_obj = Paginator(events_qs, 50).get_page(request.GET.get('page'))
        return self.json_success({
            'page': page_obj.number,
            'num_pages': page_obj.paginator.num_pages,
            'has_previous': page_obj.has_previous(),
            'has_next': page_obj.has_next(),
            'events': [
                {
                    'id': e.pk,
                    'created_at': e.created_at.isoformat(),
                    'actor': (e.actor.get_full_name() or e.actor.username) if e.actor else 'Sin autenticar',
                    'action': e.action,
                    'case_id': str(e.case_id) if e.case_id else None,
                    'case_reference': e.case.reference if e.case else 'Sistema',
                    'result': e.details.get('result', 'validado') if isinstance(e.details, dict) else 'validado',
                }
                for e in page_obj.object_list
            ],
        })


class EmployeeProfileSerializer:
    """Serializador para personas, sus perfiles institucionales y sus documentos de hoja de vida."""

    CATEGORY_LABELS = dict(EMPLOYEE_DOC_CATEGORIES)
    ROLE_LABELS_MAP = dict(ROLES)

    @classmethod
    def serialize_document(cls, doc):
        return {
            'id': doc.pk,
            'category': doc.category,
            'category_label': cls.CATEGORY_LABELS.get(doc.category, doc.category),
            'title': doc.title or cls.CATEGORY_LABELS.get(doc.category, doc.name),
            'notes': doc.notes or '',
            'name': doc.name,
            'content_type': doc.content_type,
            'size': doc.size,
            'sha256': doc.sha256,
            'uploaded_by': doc.uploaded_by.get_full_name() or doc.uploaded_by.username,
            'created_at': doc.created_at.isoformat(),
            'preview_url': reverse('employee_document_preview', args=[doc.pk]),
            'download_url': reverse('employee_document_download', args=[doc.pk]),
        }

    @classmethod
    def serialize_person(cls, user, docs=None):
        profile = getattr(user, 'profile', None)
        dependencia = getattr(profile, 'dependencia', None)
        roles = [g.name for g in user.groups.all()]
        if docs is None:
            docs = list(user.employee_documents.defer('content').select_related('uploaded_by'))
        hojas_vida = [d for d in docs if d.category == 'hoja_vida']
        latest_hv = cls.serialize_document(hojas_vida[0]) if hojas_vida else None
        return {
            'id': user.pk,
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'department': profile.department if profile else '',
            'employment': profile.employment if profile else 'funcionario',
            'employment_display': profile.get_employment_display() if profile else 'Funcionario',
            'cedula': (profile.cedula or '') if profile else '',
            'cargo': profile.cargo if profile else '',
            'codigo': profile.codigo if profile else '',
            'grado': profile.grado if profile else '',
            'hire_date': profile.hire_date.isoformat() if (profile and profile.hire_date) else '',
            'phone': getattr(profile, 'phone', '') if profile else '',
            'institutional_email': getattr(profile, 'institutional_email', '') if profile else '',
            'profession': getattr(profile, 'profession', '') if profile else '',
            'bio': getattr(profile, 'bio', '') if profile else '',
            'birth_date': profile.birth_date.isoformat() if (profile and profile.birth_date) else '',
            'is_jefe': bool(dependencia and dependencia.jefe_id == user.pk),
            'is_active': user.is_active,
            'roles': roles,
            'role_labels': [cls.ROLE_LABELS_MAP.get(r, r) for r in roles],
            'hoja_vida_count': len(hojas_vida),
            'documents_count': len(docs),
            'latest_hoja_vida': latest_hv,
        }


def parse_birth_date(raw):
    """Fecha de nacimiento opcional: ISO, en el pasado y con una edad laboral razonable."""
    raw = (raw or '').strip()
    if not raw:
        return None
    try:
        value = date.fromisoformat(raw)
    except ValueError:
        raise ValidationError('La fecha de nacimiento no es válida.')
    today = timezone.localdate()
    if value >= today or value.year < today.year - 100:
        raise ValidationError('Revise la fecha de nacimiento.')
    return value


class PersonnelApiView(BaseApiView):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            try:
                require_personnel_manager(request.user)
            except PermissionDenied as exc:
                return self.json_error(str(exc), status=403)
        return super().dispatch(request, *args, **kwargs)


class HojasDeVidaListApiView(PersonnelApiView):
    """Directorio de personas y creación de usuarios con su expediente de Hoja de Vida."""

    def get(self, request):
        from django.db.models import Prefetch
        docs_prefetch = Prefetch(
            'employee_documents',
            queryset=EmployeeDocument.objects.defer('content').select_related('uploaded_by'),
        )
        users_qs = (
            User.objects.select_related('profile', 'profile__dependencia')
            .prefetch_related('groups', docs_prefetch)
            .order_by('first_name', 'username')
        )
        people = [
            EmployeeProfileSerializer.serialize_person(u, list(u.employee_documents.all()))
            for u in users_qs
        ]
        dependencias = list(Dependencia.objects.filter(active=True).values_list('name', flat=True))
        return self.json_success({
            'people': people,
            'dependencias': dependencias,
            'available_roles': [[k, label] for k, label in ROLES],
            'employments': [['funcionario', 'Funcionario'], ['contratista', 'Contratista']],
            'document_categories': [[k, label] for k, label in EMPLOYEE_DOC_CATEGORIES],
        })

    def post(self, request):
        require_role(request.user, 'administrador')
        body = self.parse_body(request)
        name = (body.get('name') or '').strip()[:150]
        username = (body.get('username') or '').strip()[:150]
        department = (body.get('department') or '').strip()[:160]
        employment = (body.get('employment') or 'funcionario').strip()
        cedula = (body.get('cedula') or '').strip() or None
        cargo = (body.get('cargo') or '').strip()[:120]
        codigo = (body.get('codigo') or '').strip()[:10]
        grado = (body.get('grado') or '').strip()[:10]
        hire_date_raw = (body.get('hire_date') or '').strip()
        phone = (body.get('phone') or '').strip()[:40]
        institutional_email = (body.get('institutional_email') or '').strip()[:160]
        profession = (body.get('profession') or '').strip()[:160]
        bio = (body.get('bio') or '').strip()[:5000]
        password = body.get('password') or ''
        is_jefe_raw = body.get('is_jefe')
        is_jefe = is_jefe_raw in (True, 'true', 'True', '1', 'on')

        roles = body.get('roles')
        if isinstance(roles, str):
            try:
                roles = json.loads(roles)
            except json.JSONDecodeError:
                roles = [r.strip() for r in roles.split(',') if r.strip()]
        if not roles or not isinstance(roles, list):
            roles = ['solicitante']
        valid_role_keys = {k for k, _ in ROLES}
        roles = [r for r in roles if r in valid_role_keys] or ['solicitante']

        if not name:
            return self.json_error('El nombre completo de la persona es obligatorio.', status=400)
        if not username:
            return self.json_error('El nombre de usuario es obligatorio.', status=400)
        if not department:
            return self.json_error('La dependencia es obligatoria.', status=400)
        try:
            User._meta.get_field('username').run_validators(username)
        except ValidationError as exc:
            return self.json_error(exc.messages, status=400)
        if User.objects.filter(username__iexact=username).exists():
            return self.json_error('Ese nombre de usuario ya está registrado.', status=400)
        validate_password(password, User(username=username, first_name=name))
        if cedula:
            if not cedula.isdigit() or not (5 <= len(cedula) <= 15):
                return self.json_error('Escriba la cédula solo con números (entre 5 y 15 dígitos).', status=400)
            if Profile.objects.filter(cedula=cedula).exists():
                return self.json_error('Otra persona ya tiene registrada esa cédula.', status=400)

        hire_date = None
        if hire_date_raw:
            try:
                hire_date = date.fromisoformat(hire_date_raw)
            except ValueError:
                return self.json_error('La fecha de ingreso no tiene un formato válido.', status=400)
            if hire_date > timezone.localdate():
                return self.json_error('La fecha de ingreso no puede ser futura.', status=400)

        birth_date = parse_birth_date(body.get('birth_date'))

        uploaded_file = request.FILES.get('file')
        doc_category = (body.get('doc_category') or 'hoja_vida').strip()
        doc_title = (body.get('doc_title') or '').strip()
        doc_notes = (body.get('doc_notes') or '').strip()

        with transaction.atomic():
            new_user = User.objects.create_user(username, password=password, first_name=name)
            profile = Profile.objects.create(user=new_user, department=department)
            services.apply_profile(profile, {
                'department': department,
                'employment': employment if employment in {'funcionario', 'contratista'} else 'funcionario',
                'cedula': cedula,
                'cargo': cargo,
                'codigo': codigo,
                'grado': grado,
                'hire_date': hire_date,
                'birth_date': birth_date,
                'phone': phone,
                'institutional_email': institutional_email,
                'profession': profession,
                'bio': bio,
                'is_jefe': is_jefe,
            })
            new_user.groups.set([Group.objects.get_or_create(name=r)[0] for r in roles])
            services.audit(
                None,
                request.user,
                'Persona creada en Hojas de Vida',
                target_user=new_user.pk,
                roles=roles,
            )
            if uploaded_file:
                services.upload_employee_document(
                    request.user,
                    new_user,
                    doc_category,
                    uploaded_file,
                    title=doc_title or f'Hoja de Vida · {name}',
                    notes=doc_notes,
                )

        return self.json_success(
            data={'user_id': new_user.pk},
            message=f'Persona "{name}" creada correctamente.',
            status=201,
        )


class HojaDeVidaDetailApiView(PersonnelApiView):
    """Detalle completo de la hoja de vida de una persona, sus datos laborales y todos sus documentos."""

    def get(self, request, user_id):
        target_user = get_object_or_404(
            User.objects.select_related('profile', 'profile__dependencia').prefetch_related('groups'),
            pk=user_id,
        )
        docs = list(target_user.employee_documents.defer('content').select_related('uploaded_by'))
        serialized_docs = [EmployeeProfileSerializer.serialize_document(d) for d in docs]
        person = EmployeeProfileSerializer.serialize_person(target_user, docs)
        dependencias = list(Dependencia.objects.filter(active=True).values_list('name', flat=True))
        return self.json_success({
            'person': person,
            'documents': serialized_docs,
            'dependencias': dependencias,
            'available_roles': [[k, label] for k, label in ROLES],
            'employments': [['funcionario', 'Funcionario'], ['contratista', 'Contratista']],
            'document_categories': [[k, label] for k, label in EMPLOYEE_DOC_CATEGORIES],
        })

    def post(self, request, user_id):
        target_user = get_object_or_404(
            User.objects.select_related('profile', 'profile__dependencia').prefetch_related('groups'),
            pk=user_id,
        )
        body = self.parse_body(request)
        if 'administrador' not in role_names(request.user):
            if any(key in body for key in ('roles', 'is_active', 'password')):
                raise PermissionDenied('Solo Administración puede cambiar el acceso, los roles o la contraseña.')
        profile = getattr(target_user, 'profile', None) or Profile(user=target_user, department='')

        name = (body.get('full_name') or body.get('name') or target_user.first_name or target_user.username).strip()[:150]
        department = (body.get('department') or profile.department or '').strip()[:160]
        if not department:
            return self.json_error('La dependencia es obligatoria.', status=400)

        employment = (body.get('employment') or profile.employment or 'funcionario').strip()
        cedula = (body.get('cedula') or '').strip() or None
        if cedula:
            if not cedula.isdigit() or not (5 <= len(cedula) <= 15):
                return self.json_error('Escriba la cédula solo con números (entre 5 y 15 dígitos).', status=400)
            if Profile.objects.filter(cedula=cedula).exclude(user=target_user).exists():
                return self.json_error('Otra persona ya tiene registrada esa cédula.', status=400)

        hire_date = profile.hire_date
        if 'hire_date' in body:
            hire_date_raw = (body.get('hire_date') or '').strip()
            if hire_date_raw:
                try:
                    hire_date = date.fromisoformat(hire_date_raw)
                except ValueError:
                    return self.json_error('La fecha de ingreso no es válida.', status=400)
                if hire_date > timezone.localdate():
                    return self.json_error('La fecha de ingreso no puede ser futura.', status=400)
            else:
                hire_date = None

        birth_date = parse_birth_date(body.get('birth_date')) if 'birth_date' in body else profile.birth_date

        roles = body.get('roles')
        if roles is not None:
            if isinstance(roles, str):
                try:
                    roles = json.loads(roles)
                except json.JSONDecodeError:
                    roles = [r.strip() for r in roles.split(',') if r.strip()]
            valid_role_keys = {k for k, _ in ROLES}
            roles = [r for r in roles if r in valid_role_keys] or ['solicitante']

        active = body.get('is_active', target_user.is_active)
        if isinstance(active, str):
            active = active in ('true', 'True', '1', 'on')

        is_jefe = body.get('is_jefe')
        if is_jefe is not None and isinstance(is_jefe, str):
            is_jefe = is_jefe in ('true', 'True', '1', 'on')

        new_password = body.get('password') or ''
        if new_password:
            validate_password(new_password, target_user)

        with transaction.atomic():
            if (
                (not active or (roles is not None and 'administrador' not in roles))
                and 'administrador' in role_names(target_user)
                and not User.objects.filter(is_active=True, groups__name='administrador').exclude(pk=target_user.pk).exists()
            ):
                return self.json_error('Debe conservar al menos un administrador activo.', status=400)

            target_user.first_name = name
            target_user.is_active = bool(active)
            if new_password:
                target_user.set_password(new_password)
            target_user.save()

            profile_data = {
                'department': department,
                'employment': employment if employment in {'funcionario', 'contratista'} else 'funcionario',
                'cedula': cedula,
                'cargo': (body.get('cargo') if 'cargo' in body else profile.cargo or '').strip()[:120],
                'codigo': (body.get('codigo') if 'codigo' in body else profile.codigo or '').strip()[:10],
                'grado': (body.get('grado') if 'grado' in body else profile.grado or '').strip()[:10],
                'hire_date': hire_date,
                'birth_date': birth_date,
                'phone': (body.get('phone') if 'phone' in body else getattr(profile, 'phone', '') or '').strip()[:40],
                'institutional_email': (body.get('institutional_email') if 'institutional_email' in body else getattr(profile, 'institutional_email', '') or '').strip()[:160],
                'profession': (body.get('profession') if 'profession' in body else getattr(profile, 'profession', '') or '').strip()[:160],
                'bio': (body.get('bio') if 'bio' in body else getattr(profile, 'bio', '') or '').strip()[:5000],
            }
            if is_jefe is not None:
                profile_data['is_jefe'] = bool(is_jefe)
            services.apply_profile(profile, profile_data)

            if roles is not None:
                target_user.groups.set([Group.objects.get_or_create(name=r)[0] for r in roles])

            services.audit(
                None,
                request.user,
                'Ficha de hoja de vida actualizada',
                target_user=target_user.pk,
            )

        docs = list(target_user.employee_documents.defer('content').select_related('uploaded_by'))
        return self.json_success(
            data={'person': EmployeeProfileSerializer.serialize_person(target_user, docs)},
            message='Datos de la hoja de vida actualizados correctamente.',
        )


class HojaDeVidaDocumentUploadApiView(PersonnelApiView):
    """Carga de hojas de vida y documentos soporte dentro del perfil de una persona."""

    def post(self, request, user_id):
        target_user = get_object_or_404(User, pk=user_id)
        uploaded_file = request.FILES.get('file')
        category = (request.POST.get('category') or 'hoja_vida').strip()
        title = (request.POST.get('title') or '').strip()
        notes = (request.POST.get('notes') or '').strip()
        doc = services.upload_employee_document(
            request.user,
            target_user,
            category,
            uploaded_file,
            title=title,
            notes=notes,
        )
        return self.json_success(
            data=EmployeeProfileSerializer.serialize_document(doc),
            message='Documento incorporado a la hoja de vida.',
            status=201,
        )


class HojaDeVidaDocumentDeleteApiView(PersonnelApiView):
    """Elimina un documento o versión del expediente de hoja de vida de una persona."""

    def post(self, request, user_id, document_id):
        target_user = get_object_or_404(User, pk=user_id)
        doc = get_object_or_404(EmployeeDocument.objects.defer('content'), pk=document_id, employee=target_user)
        doc_title = doc.title or doc.name
        doc_cat = doc.category
        with transaction.atomic():
            doc.delete()
            services.audit(
                None,
                request.user,
                'Documento de hoja de vida eliminado',
                note=doc_title,
                employee_id=target_user.pk,
                category=doc_cat,
            )
        return self.json_success(message='Documento eliminado de la hoja de vida.')


# --- Acuerdos sindicales -------------------------------------------------------------------------

class AcuerdosSindicalesApiView(BaseApiView):
    """Tablero de acuerdos: puntos, estado de seguimiento, alertas y próximos beneficios de un año."""

    def get(self, request):
        try:
            anio = int(request.GET.get('anio') or timezone.localdate().year)
        except ValueError:
            raise ValidationError('El año no es válido.')
        if not 2015 <= anio <= timezone.localdate().year + 1:
            raise ValidationError('Elija un año entre 2015 y el próximo año.')
        return self.json_success(data=acuerdos.tablero(request.user, anio))


class CumplimientoCreateApiView(BaseApiView):
    def post(self, request):
        body = self.parse_body(request)
        c = acuerdos.crear_cumplimiento(request.user, body.get('punto_id'), body)
        return self.json_success(data={'id': c.pk}, message='Registro guardado.', status=201)


class CumplimientoUpdateApiView(BaseApiView):
    def post(self, request, cumplimiento_id):
        get_object_or_404(CumplimientoAcuerdo, pk=cumplimiento_id)
        acuerdos.actualizar_cumplimiento(request.user, cumplimiento_id, self.parse_body(request))
        return self.json_success(message='Registro actualizado. El cambio quedó en el historial.')


class CumplimientoEvidenciaApiView(BaseApiView):
    def post(self, request, cumplimiento_id):
        get_object_or_404(CumplimientoAcuerdo, pk=cumplimiento_id)
        ev = acuerdos.adjuntar_evidencia(
            request.user, request.FILES.get('file'), request.POST.get('tipo', ''),
            request.POST.get('titulo', ''), cumplimiento_id=cumplimiento_id,
        )
        return self.json_success(data=acuerdos.serializar_evidencia(ev), message='Documento adjuntado.', status=201)


class AcuerdoDocumentoApiView(BaseApiView):
    def post(self, request, acuerdo_id):
        get_object_or_404(AcuerdoSindical, pk=acuerdo_id)
        ev = acuerdos.adjuntar_evidencia(
            request.user, request.FILES.get('file'), request.POST.get('tipo', 'acuerdo_firmado'),
            request.POST.get('titulo', ''), acuerdo_id=acuerdo_id,
        )
        return self.json_success(data=acuerdos.serializar_evidencia(ev), message='Documento del acuerdo adjuntado.', status=201)
