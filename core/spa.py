"""Entrega la interfaz en React compilada (Front_Contraloria/dist) desde el mismo servidor.

Los archivos con huella en el nombre (/assets/…) los sirve WhiteNoise con caché larga; esta vista
solo devuelve index.html, que nunca se guarda en caché para que cada despliegue se vea de inmediato.
"""
from functools import lru_cache
from django.conf import settings
from django.http import HttpResponse

# Igual de estricta que la del resto de la aplicación, más lo que necesita la interfaz compilada:
# fuentes locales, imágenes en data:/blob: y estilos en línea que React aplica a algunos elementos.
SPA_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'; "
    "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)


@lru_cache(maxsize=1)
def _index_html():
    return (settings.FRONTEND_DIST / 'index.html').read_text(encoding='utf-8')


def index(request, *args, **kwargs):
    try:
        html = _index_html()
    except FileNotFoundError:
        return HttpResponse('La interfaz no está compilada. Ejecute «npm run build» en Front_Contraloria.',
                            status=503, content_type='text/plain; charset=utf-8')
    response = HttpResponse(html, content_type='text/html; charset=utf-8')
    response['Content-Security-Policy'] = SPA_CSP
    return response


def _error_page(title, text, status):
    """Página de error mínima: en producción no existen las rutas de la interfaz antigua de Django."""
    html = (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{title}</title></head>'
        '<body style="font-family:system-ui,sans-serif;max-width:40rem;margin:4rem auto;padding:0 1rem;font-size:18px;line-height:1.6">'
        f'<h1>{title}</h1><p>{text}</p><p><a href="/">Volver al inicio</a></p></body></html>'
    )
    response = HttpResponse(html, status=status, content_type='text/html; charset=utf-8')
    response['Content-Security-Policy'] = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
    return response


def forbidden(request, exception=None):
    return _error_page('Acceso restringido', 'Su usuario no tiene permiso para ver este documento o esta página.', 403)


def not_found(request, exception=None):
    return _error_page('No encontramos lo que busca', 'El documento o la página no existe, o fue movido.', 404)
