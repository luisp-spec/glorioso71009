from django.contrib import messages
from django.http import HttpResponseForbidden
from django.shortcuts import redirect

SAFE = {"GET", "HEAD", "OPTIONS"}


class ReadOnlyRoleMiddleware:
    """El evaluador externo es un rol de solo consulta: se bloquea cualquier método que escriba."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = getattr(request, "user", None)
        if (u is not None and u.is_authenticated and getattr(u, "is_readonly", False)
                and request.method not in SAFE and not request.path.endswith("/salir/")):
            messages.warning(request, "Cuenta de demostración: solo tiene permiso de consulta.")
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return HttpResponseForbidden("Solo lectura")
            return redirect(request.META.get("HTTP_REFERER") or "core:dashboard")
        return self.get_response(request)
