"""Rutas de producción: Django atiende la API, las descargas y los reportes; el resto es React.

Se activa con TALENTO_SERVE_FRONTEND=1. Las pantallas antiguas en plantillas de Django no se
publican, porque usan las mismas direcciones que la interfaz en React.
"""
from django.urls import re_path
from core import spa
from .urls import api_urlpatterns

urlpatterns = api_urlpatterns + [
    # Cualquier otra dirección (/, /modulos/vacaciones, /expedientes/…) la resuelve React.
    re_path(r'^(?!api/|documentos/|static/|assets/).*$', spa.index, name='spa_index'),
]
handler403 = spa.forbidden
handler404 = spa.not_found
