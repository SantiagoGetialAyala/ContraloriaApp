"""Configuración de producción: React servido por Django, salud, IP real y respaldos."""
import json
import tempfile
from pathlib import Path
from django.contrib.auth.models import Group, User
from django.test import Client, TestCase, override_settings
from core import spa
from core.management.commands.backup import podar_copias
from core.models import Profile

INDEX = '<!doctype html><html><head><script type="module" src="/assets/app.js"></script></head><body><div id="root">REACT</div></body></html>'


class SpaRoutingTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.dist = tempfile.TemporaryDirectory()
        Path(cls.dist.name, 'index.html').write_text(INDEX, encoding='utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.dist.cleanup()
        super().tearDownClass()

    def setUp(self):
        spa._index_html.cache_clear()
        self.addCleanup(spa._index_html.cache_clear)
        self.override = override_settings(ROOT_URLCONF='talento.urls_spa', FRONTEND_DIST=Path(self.dist.name))
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.user = User.objects.create_user('talento', password='Una-clave-segura-2026')
        Profile.objects.create(user=self.user, department='Talento Humano')
        self.user.groups.add(Group.objects.get_or_create(name='talento')[0])

    def test_react_routes_return_index_without_cache_and_with_csp(self):
        for path in ['/', '/modulos/vacaciones', '/expedientes/2b8c5c1e-1111-4c3a-9a6f-2f2f2f2f2f2f',
                     '/vacaciones/historial/3', '/acuerdos-sindicales', '/configurar', '/ingresar']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertContains(response, 'REACT')
            self.assertEqual(response['Cache-Control'], 'no-store, private')
            self.assertIn("script-src 'self'", response['Content-Security-Policy'])

    def test_api_downloads_and_reports_stay_in_django(self):
        response = self.client.get('/api/session/')
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertFalse(json.loads(response.content)['data']['authenticated'])
        self.client.force_login(self.user)
        report = self.client.get('/modulos/vacaciones/reporte/')
        self.assertEqual(report.status_code, 200)
        self.assertIn('text/csv', report['Content-Type'])
        self.assertEqual(self.client.get('/documentos/999999/descargar/').status_code, 404)
        self.assertEqual(self.client.get('/api/no-existe/').status_code, 404)

    def test_missing_build_returns_clear_message(self):
        with override_settings(FRONTEND_DIST=Path(self.dist.name) / 'no-existe'):
            spa._index_html.cache_clear()
            response = self.client.get('/modulos/vacaciones')
        self.assertEqual(response.status_code, 503)
        self.assertIn('npm run build', response.content.decode())


class HealthAndProxyTests(TestCase):
    def test_health_answers_even_for_unknown_host(self):
        response = Client(HTTP_HOST='10.0.0.7:10000').get('/api/health/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'ok')

    def lock_attempts(self, forwarded_for, intentos=6):
        client = Client(HTTP_X_FORWARDED_FOR=forwarded_for)
        client.get('/api/session/')
        token = client.cookies['csrftoken'].value
        last = None
        for _ in range(intentos):
            last = client.post('/api/auth/login/', json.dumps({'username': 'ana', 'password': 'equivocada'}),
                               content_type='application/json', HTTP_X_CSRFTOKEN=token)
        return last

    def test_login_lockout_uses_real_client_ip_behind_proxy(self):
        User.objects.create_user('ana', password='Una-clave-segura-2026')
        with override_settings(TRUST_FORWARDED_FOR=True):
            self.assertEqual(self.lock_attempts('190.1.1.1, 10.0.0.2').status_code, 429)
            # Otra persona (otra IP) intentando con el mismo usuario no queda bloqueada.
            other = self.lock_attempts('181.2.2.2, 10.0.0.2', intentos=1)
            self.assertEqual(other.status_code, 400, 'El bloqueo no debe extenderse a otras IP')

    def test_forwarded_header_ignored_unless_trusted(self):
        from django.test import RequestFactory
        from core.net import client_ip
        request = RequestFactory().get('/', HTTP_X_FORWARDED_FOR='1.2.3.4', REMOTE_ADDR='10.0.0.9')
        self.assertEqual(client_ip(request), '10.0.0.9')
        with override_settings(TRUST_FORWARDED_FOR=True):
            self.assertEqual(client_ip(request), '1.2.3.4')


class BackupPruningTests(TestCase):
    def test_keeps_only_most_recent_copies(self):
        with tempfile.TemporaryDirectory() as folder:
            nombres = [f'talento-2026120{d}-000000-000000.sqlite3' for d in range(1, 7)]
            for nombre in nombres:
                Path(folder, nombre).write_bytes(b'x')
            borradas = podar_copias(Path(folder), 4)
            self.assertEqual([b.name for b in borradas], nombres[:2])
            self.assertEqual(sorted(p.name for p in Path(folder).iterdir()), nombres[2:])
            self.assertEqual(podar_copias(Path(folder), 0), [])
