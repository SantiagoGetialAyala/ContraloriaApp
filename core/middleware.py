from django.http import HttpResponse


class HealthCheckMiddleware:
    """Responde /api/health/ antes de validar el dominio o redirigir a HTTPS.

    Render revisa periódicamente esta dirección desde su red interna; si fallara por el dominio o
    por la redirección, reiniciaría el servicio sin motivo.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == '/api/health/':
            return HttpResponse('ok', content_type='text/plain')
        return self.get_response(request)


class PrivateResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith('/static/'):
            response['Cache-Control'] = 'no-store, private'
        response.setdefault('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        response['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        return response
