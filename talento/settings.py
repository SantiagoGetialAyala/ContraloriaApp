import os
import secrets
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get('TALENTO_DATA_DIR', BASE_DIR / 'var'))
PRODUCTION = os.environ.get('TALENTO_PRODUCTION') == '1'
# Protección contra pérdida de datos: en producción la base debe vivir en el disco persistente
# (por ejemplo /var/data en Render). Una ruta relativa o mal escrita la dejaría en una carpeta
# temporal que se borra en cada despliegue.
if PRODUCTION and not DATA_DIR.is_absolute():
    raise RuntimeError(f'TALENTO_DATA_DIR debe ser una ruta absoluta del disco persistente (recibido: {DATA_DIR}).')
DATA_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
if PRODUCTION and not os.environ.get('DJANGO_SECRET_KEY'):
    raise RuntimeError('Defina DJANGO_SECRET_KEY para producción.')
# Exclusively local bootstrap secret, created with restrictive permissions.
secret_file = DATA_DIR / '.secret'
if not os.environ.get('DJANGO_SECRET_KEY') and not secret_file.exists():
    try:
        with open(secret_file, 'x', opener=lambda p, flags: os.open(p, flags, 0o600)) as f:
            f.write(secrets.token_urlsafe(64))
    except FileExistsError:
        pass
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or secret_file.read_text()
DEBUG = not PRODUCTION
# Render publica el nombre del servicio en RENDER_EXTERNAL_HOSTNAME; se agrega solo.
_hosts = [h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',') if h.strip()]
if os.environ.get('RENDER_EXTERNAL_HOSTNAME'):
    _hosts.append(os.environ['RENDER_EXTERNAL_HOSTNAME'])
if PRODUCTION and not _hosts:
    raise RuntimeError('Defina DJANGO_ALLOWED_HOSTS para producción.')
ALLOWED_HOSTS = _hosts or ['localhost', '127.0.0.1', '[::1]', 'testserver']
# Orígenes confiables para CSRF: los mismos dominios, siempre con HTTPS en producción.
CSRF_TRUSTED_ORIGINS = [f'https://{h}' for h in _hosts if h not in {'localhost', '127.0.0.1', '[::1]'}]
# Interfaz en React servida por Django (producción). En desarrollo se usa el servidor de Vite.
SERVE_FRONTEND = os.environ.get('TALENTO_SERVE_FRONTEND') == '1'
FRONTEND_DIST = Path(os.environ.get('TALENTO_FRONTEND_DIST', BASE_DIR / 'Front_Contraloria' / 'dist'))
# Detrás del proxy de Render: confiar en su cabecera de HTTPS y en la IP real del usuario.
TRUST_FORWARDED_FOR = os.environ.get('TALENTO_TRUST_FORWARDED_FOR') == '1'
if TRUST_FORWARDED_FOR:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
INSTALLED_APPS = ['django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles', 'core']
MIDDLEWARE = ['core.middleware.HealthCheckMiddleware', 'django.middleware.security.SecurityMiddleware', 'whitenoise.middleware.WhiteNoiseMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.contrib.messages.middleware.MessageMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware', 'core.middleware.PrivateResponseMiddleware']
ROOT_URLCONF = 'talento.urls_spa' if SERVE_FRONTEND else 'talento.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [], 'APP_DIRS': True, 'OPTIONS': {'context_processors': ['django.template.context_processors.request', 'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages', 'core.context.navigation']}}]
WSGI_APPLICATION = 'talento.wsgi.application'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': DATA_DIR / 'talento.sqlite3', 'OPTIONS': {'timeout': 20, 'transaction_mode': 'IMMEDIATE'}}}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'}, {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}}, {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'}, {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'}]
PASSWORD_HASHERS = ['django.contrib.auth.hashers.ScryptPasswordHasher', 'django.contrib.auth.hashers.PBKDF2PasswordHasher']
LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# WhiteNoise sirve los archivos compilados de React (/assets/…, iconos) con caché larga.
WHITENOISE_ROOT = FRONTEND_DIST if SERVE_FRONTEND and FRONTEND_DIST.exists() else None
# Vite pone una huella en el nombre de cada archivo (index-BQlzgQ2g.js): pueden guardarse un año.
WHITENOISE_IMMUTABLE_FILE_TEST = lambda path, url: url.startswith('/assets/')
LOGIN_URL = '/ingresar/'
LOGIN_REDIRECT_URL = '/'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
CSRF_COOKIE_SAMESITE = 'Strict'
SESSION_COOKIE_AGE = 3600
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_SECURE = PRODUCTION
CSRF_COOKIE_SECURE = PRODUCTION
# TALENTO_SSL_REDIRECT=0 solo para probar la imagen de producción en el propio computador.
SECURE_SSL_REDIRECT = PRODUCTION and os.environ.get('TALENTO_SSL_REDIRECT', '1') == '1'
SECURE_HSTS_SECONDS = 31536000 if PRODUCTION else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = PRODUCTION
SECURE_HSTS_PRELOAD = PRODUCTION
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE = 12 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024
