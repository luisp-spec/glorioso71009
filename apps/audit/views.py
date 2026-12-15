from django.views.generic import ListView

from apps.accounts.roles import ADMIN_ONLY
from apps.core.mixins import RoleRequiredMixin

from .models import AuditLog


class AuditListView(RoleRequiredMixin, ListView):
    roles = ADMIN_ONLY
    model = AuditLog
    template_name = "audit/list.html"
    paginate_by = 30

    def get_queryset(self):
        qs = AuditLog.objects.select_related("user")
        a = self.request.GET.get("action")
        q = self.request.GET.get("q", "").strip()
        if a:
            qs = qs.filter(action=a)
        if q:
            qs = qs.filter(object_repr__icontains=q) | qs.filter(user__username__icontains=q)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["actions"] = AuditLog.objects.values_list("action", flat=True).distinct().order_by("action")
        ctx["action"] = self.request.GET.get("action", "")
        ctx["q"] = self.request.GET.get("q", "")
        return ctx
