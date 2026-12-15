from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView

from apps.academics.models import Grade
from apps.accounts.models import Status
from apps.accounts.roles import ENROLL, Role
from apps.audit.services import log_action
from apps.configuration.models import Institution
from apps.core.crud import crud_urls
from apps.core.forms import StyledModelForm
from apps.core.mixins import RoleRequiredMixin
from apps.notifications.services import notify_superadmins, notify_user
from apps.virtual_tour.models import TourPoint

from .forms import ConsultaForm, PreEnrollmentForm
from .models import Announcement, Consulta, PreEnrollmentRequest

STAFF_WEB = (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF)


class VisitorMixin(LoginRequiredMixin):
    """Páginas para usuarios externos registrados (rol VISITANTE)."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.role != Role.VISITOR:
            messages.info(request, "Esta sección es para visitantes registrados. Usted ya tiene acceso al sistema.")
            return redirect("core:dashboard")
        return super().dispatch(request, *args, **kwargs)


# ---------------- páginas públicas ----------------
class AnnouncementList(ListView):
    template_name = "portal/announcements.html"
    paginate_by = 9

    def get_queryset(self):
        return Announcement.objects.filter(is_published=True)


class AnnouncementDetail(DetailView):
    template_name = "portal/announcement_detail.html"

    def get_queryset(self):
        return Announcement.objects.filter(is_published=True)


def plan(request):
    inst = Institution.get()
    points = TourPoint.objects.all()
    return render(request, "portal/plan.html", {"points": points, "inst": inst,
                                                "has_map": inst.latitude is not None and inst.longitude is not None})


# ---------------- visitante registrado ----------------
class AccountView(VisitorMixin, TemplateView):
    template_name = "portal/account.html"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        u = self.request.user
        ctx.update(consultas=u.consultas.all()[:5], pre=u.preinscripciones.all()[:5],
                   access_pending=u.status == Status.PENDING)
        return ctx


class RequestAccess(VisitorMixin, View):
    def post(self, request):
        u = request.user
        if u.status != Status.PENDING:
            u.status = Status.PENDING
            u.save(update_fields=["status"])
            log_action(u, "ACCESS_REQUEST", u, "Solicitud de acceso al sistema")
            notify_superadmins("Solicitud de acceso al sistema", f"{u.display_name} ({u.username}) solicita acceso.",
                               reverse("accounts:user_list") + "?status=PENDIENTE")
            messages.success(request, "Solicitud enviada. El administrador la revisará y le asignará un rol.")
        return redirect("portal:account")


class ConsultaView(VisitorMixin, CreateView):
    form_class = ConsultaForm
    template_name = "portal/consultas.html"
    success_url = reverse_lazy("portal:consultas")

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["mine"] = self.request.user.consultas.all()
        return ctx

    def form_valid(self, form):
        recent = Consulta.objects.filter(user=self.request.user,
                                         created_at__gte=timezone.now() - timezone.timedelta(hours=1)).count()
        if recent >= 5:
            form.add_error(None, "Ha enviado demasiadas consultas en la última hora. Intente más tarde.")
            return self.form_invalid(form)
        form.instance.user = self.request.user
        resp = super().form_valid(form)
        for u in __import__("apps.accounts.models", fromlist=["User"]).User.objects.filter(role__in=STAFF_WEB, is_active=True):
            notify_user(u, "Nueva consulta web", form.instance.subject, reverse("portal:staff_consultas"))
        messages.success(self.request, "Consulta enviada. Verá la respuesta en esta misma página.")
        return resp


class PreEnrollmentView(VisitorMixin, CreateView):
    form_class = PreEnrollmentForm
    template_name = "portal/preinscripcion.html"
    success_url = reverse_lazy("portal:preinscripcion")

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx["mine"] = self.request.user.preinscripciones.select_related("desired_grade")
        return ctx

    def form_valid(self, form):
        form.instance.user = self.request.user
        resp = super().form_valid(form)
        for u in __import__("apps.accounts.models", fromlist=["User"]).User.objects.filter(role__in=ENROLL, is_active=True):
            notify_user(u, "Nueva pre-inscripción", str(form.instance), reverse("portal:staff_pre"))
        messages.success(self.request, "Solicitud de pre-inscripción enviada. La institución se comunicará con usted. "
                                       "Esto no es una matrícula: el personal debe confirmarla.")
        return resp


# ---------------- panel del personal ----------------
class StaffConsultas(RoleRequiredMixin, View):
    roles = STAFF_WEB

    def get(self, request):
        st = request.GET.get("status", "PENDIENTE")
        qs = Consulta.objects.select_related("user")
        if st in ("PENDIENTE", "RESPONDIDA"):
            qs = qs.filter(status=st)
        return render(request, "portal/staff_consultas.html", {"items": qs[:100], "status": st})

    def post(self, request):
        c = get_object_or_404(Consulta, pk=request.POST.get("id"))
        text = request.POST.get("response", "").strip()
        if text:
            c.response, c.status, c.responded_by, c.responded_at = text[:1500], Consulta.Status.ANSWERED, request.user, timezone.now()
            c.save()
            notify_user(c.user, "Respuesta a su consulta", c.subject, reverse("portal:consultas"))
            log_action(request.user, "UPDATE", c, "Consulta respondida")
            messages.success(request, "Respuesta enviada.")
        return redirect(request.get_full_path())


class StaffPreEnrollments(RoleRequiredMixin, View):
    roles = ENROLL

    def get(self, request):
        st = request.GET.get("status", "PENDIENTE")
        qs = PreEnrollmentRequest.objects.select_related("desired_grade", "user")
        if st in dict(PreEnrollmentRequest.Status.choices):
            qs = qs.filter(status=st)
        return render(request, "portal/staff_pre.html", {"items": qs[:100], "status": st})

    def post(self, request):
        r = get_object_or_404(PreEnrollmentRequest, pk=request.POST.get("id"))
        action = request.POST.get("action")
        if action in ("done", "reject"):
            r.status = PreEnrollmentRequest.Status.DONE if action == "done" else PreEnrollmentRequest.Status.REJECTED
            r.save(update_fields=["status"])
            notify_user(r.user, "Pre-inscripción", f"Su solicitud para {r.child_first_name} fue marcada como: {r.get_status_display()}.",
                        reverse("portal:preinscripcion"))
        return redirect(request.get_full_path())


class AnnouncementForm(StyledModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body", "published_on", "is_published"]


announcement_urls = crud_urls(
    model=Announcement, prefix="announcement", slug="panel/anuncios", title="Anuncios públicos", form_class=AnnouncementForm,
    columns=[("Fecha", "published_on"), ("Título", "title"), ("Publicado", "is_published")],
    view_roles=STAFF_WEB, write_roles=STAFF_WEB, new_label="Nuevo anuncio", search=("title",))
