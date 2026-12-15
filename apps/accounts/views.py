from django.contrib import messages
from django.contrib.auth import login, views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from apps.audit.services import log_action
from apps.core.mixins import RoleRequiredMixin
from apps.notifications.services import notify_superadmins, notify_user

from .forms import RegistrationForm, ThrottledAuthenticationForm, UserCreateForm, UserEditForm
from .models import Status, User
from .roles import ADMIN_ONLY, ASSIGNABLE_ROLES, Role


class LoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = ThrottledAuthenticationForm
    redirect_authenticated_user = True


class LogoutView(auth_views.LogoutView):
    pass


class RegisterView(CreateView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("portal:account")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(None, "REGISTER", self.object, f"Nuevo usuario externo: {self.object.username}")
        login(self.request, self.object, backend="django.contrib.auth.backends.AllowAllUsersModelBackend")
        return response


def register_done(request):
    return render(request, "accounts/register_done.html")


class UserListView(RoleRequiredMixin, ListView):
    roles = ADMIN_ONLY
    model = User
    template_name = "accounts/user_list.html"
    paginate_by = 20

    def get_queryset(self):
        qs = User.objects.order_by("-date_joined")
        status = self.request.GET.get("status")
        q = self.request.GET.get("q", "").strip()
        if status:
            qs = qs.filter(status=status)
        if q:
            qs = qs.filter(username__icontains=q) | qs.filter(last_name__icontains=q)
        return qs

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        ctx.update(
            statuses=Status.choices, roles=ASSIGNABLE_ROLES,
            current_status=self.request.GET.get("status", ""), q=self.request.GET.get("q", ""),
            pending_count=User.objects.filter(status=Status.PENDING).count(),
        )
        return ctx


class UserCreateView(RoleRequiredMixin, CreateView):
    roles = ADMIN_ONLY
    form_class = UserCreateForm
    template_name = "core/form.html"
    success_url = reverse_lazy("accounts:user_list")
    extra_context = {"title": "Nuevo usuario", "back_url": reverse_lazy("accounts:user_list")}

    def form_valid(self, form):
        messages.success(self.request, "Usuario creado.")
        return super().form_valid(form)


class UserEditView(RoleRequiredMixin, UpdateView):
    roles = ADMIN_ONLY
    model = User
    form_class = UserEditForm
    template_name = "core/form.html"
    success_url = reverse_lazy("accounts:user_list")
    extra_context = {"title": "Editar usuario", "back_url": reverse_lazy("accounts:user_list")}

    def dispatch(self, request, *args, **kwargs):
        target = get_object_or_404(User, pk=kwargs["pk"])
        # Ningún usuario puede modificar los privilegios de un superadministrador (ni los propios).
        if target.is_superuser or target.role == Role.SUPERADMIN or target.pk == request.user.pk:
            if request.user.is_authenticated:
                messages.error(request, "Las cuentas de superadministrador no se pueden modificar desde la interfaz.")
                return redirect("accounts:user_list")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, "Usuario actualizado.")
        return super().form_valid(form)


class UserDecisionView(RoleRequiredMixin, View):
    """Aprueba (asignando rol) o rechaza una solicitud de registro."""
    roles = ADMIN_ONLY

    def post(self, request, pk):
        target = get_object_or_404(User, pk=pk)
        if target.is_superuser or target.pk == request.user.pk:
            return HttpResponseForbidden("Operación no permitida.")
        action = request.POST.get("action")
        if action == "approve":
            role = request.POST.get("role")
            if role not in dict(ASSIGNABLE_ROLES):
                messages.error(request, "Seleccione un rol válido.")
                return redirect("accounts:user_list")
            target.role, target.status, target.is_active = role, Status.APPROVED, True
            target.save()
            log_action(request.user, "APPROVE", target, f"Aprobado con rol {role}")
            notify_user(target, "Acceso aprobado", "Su cuenta fue aprobada. Ya puede ingresar al sistema.")
            messages.success(request, f"{target.username} aprobado como {target.get_role_display()}.")
        elif action == "reject":
            if target.role == Role.VISITOR:   # solicitud de acceso rechazada: sigue siendo visitante
                target.status = Status.APPROVED
                target.save()
                notify_user(target, "Solicitud de acceso", "Su solicitud de acceso al sistema no fue aprobada.")
            else:
                target.status, target.is_active, target.role = Status.REJECTED, False, Role.NONE
                target.save()
            log_action(request.user, "REJECT", target, "Solicitud rechazada")
            messages.info(request, f"Solicitud de {target.username} rechazada.")
        elif action == "toggle":
            target.is_active = not target.is_active
            target.save(update_fields=["is_active"])
            log_action(request.user, "UPDATE", target, f"is_active={target.is_active}")
        return redirect("accounts:user_list")
