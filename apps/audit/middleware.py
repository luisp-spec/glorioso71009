import threading

_local = threading.local()


def current_user():
    return getattr(_local, "user", None)


def current_ip():
    return getattr(_local, "ip", None)


class CurrentRequestMiddleware:
    """Guarda usuario e IP de la petición actual para que la auditoría sepa quién hizo el cambio."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _local.user = getattr(request, "user", None)
        _local.ip = request.META.get("REMOTE_ADDR")
        try:
            return self.get_response(request)
        finally:
            _local.user = None
            _local.ip = None
