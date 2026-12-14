"""Utilidades de red: la IP real del usuario cuando la aplicación está detrás de un proxy."""
from django.conf import settings


def client_ip(request):
    """IP del usuario. Detrás del proxy de Render todas las peticiones llegan desde la IP del proxy,
    y el bloqueo por intentos fallidos terminaría afectando a todos los que usan el mismo usuario.
    Render coloca la IP real del cliente como primera entrada de X-Forwarded-For.
    Solo se confía en esa cabecera si TALENTO_TRUST_FORWARDED_FOR=1."""
    if getattr(settings, 'TRUST_FORWARDED_FOR', False):
        forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
        first = forwarded.split(',')[0].strip()
        if first:
            return first
    return request.META.get('REMOTE_ADDR', '')
