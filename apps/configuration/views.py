import io
from datetime import datetime

from django.contrib import messages
from django.core.management import call_command
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import UpdateView
from django.urls import reverse_lazy

from apps.accounts.roles import ADMIN_ONLY
from apps.audit.services import log_action
from apps.core.forms import StyledModelForm
from apps.core.mixins import RoleRequiredMixin

from .models import Institution


class InstitutionForm(StyledModelForm):
    class Meta:
        model = Institution
        fields = "__all__"


class InstitutionUpdateView(RoleRequiredMixin, UpdateView):
    roles = ADMIN_ONLY
    form_class = InstitutionForm
    template_name = "core/form.html"
    success_url = reverse_lazy("configuration:institution")
    extra_context = {"title": "Configuración institucional"}

    def get_object(self, queryset=None):
        return Institution.get()

    def form_valid(self, form):
        messages.success(self.request, "Configuración guardada.")
        return super().form_valid(form)


class BackupView(RoleRequiredMixin, View):
    """Copia de seguridad lógica (JSON). Para restaurar: `python manage.py loaddata archivo.json`."""
    roles = ADMIN_ONLY

    def get(self, request):
        return render(request, "configuration/backup.html")

    def post(self, request):
        buf = io.StringIO()
        call_command("dumpdata", exclude=["contenttypes", "auth.permission", "sessions", "admin.logentry"],
                     indent=1, stdout=buf)
        log_action(request.user, "BACKUP", None, "Copia de seguridad descargada")
        resp = HttpResponse(buf.getvalue(), content_type="application/json")
        resp["Content-Disposition"] = f'attachment; filename="respaldo_glorioso_{datetime.now():%Y%m%d_%H%M}.json"'
        return resp
