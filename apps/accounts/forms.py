from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.cache import cache

from apps.core.forms import StyledFormMixin

from .models import Status, User
from .roles import ASSIGNABLE_ROLES


def _client_ip(request):
    return (request.META.get("REMOTE_ADDR") or "") if request else ""


class ThrottledAuthenticationForm(StyledFormMixin, AuthenticationForm):
    """Login con límite de intentos (por usuario + IP) y mensajes claros para cuentas pendientes."""

    def _key(self, username):
        from django.conf import settings  # noqa
        return f"login-fail:{_client_ip(self.request)}:{(username or '').lower()}"

    def clean(self):
        from django.conf import settings
        username = self.data.get("username", "")
        key = self._key(username)
        if cache.get(key, 0) >= settings.LOGIN_MAX_ATTEMPTS:
            raise forms.ValidationError(
                "Demasiados intentos fallidos. Espere unos minutos antes de volver a intentar.",
                code="locked",
            )
        try:
            return super().clean()
        except forms.ValidationError:
            try:
                cache.add(key, 0, settings.LOGIN_LOCK_SECONDS)
                cache.incr(key)
            except ValueError:
                cache.set(key, 1, settings.LOGIN_LOCK_SECONDS)
            raise

    def confirm_login_allowed(self, user):
        if user.status == Status.PENDING and user.role != "VISITANTE":
            raise forms.ValidationError(
                "Su registro está pendiente de aprobación por el administrador.", code="pending")
        if user.status == Status.REJECTED:
            raise forms.ValidationError("Su solicitud de acceso fue rechazada.", code="rejected")
        if not user.is_active:
            raise forms.ValidationError("Esta cuenta está desactivada.", code="inactive")


class RegistrationForm(StyledFormMixin, UserCreationForm):
    """Registro público de usuarios externos. NO incluye rol ni estado: siempre se crea como
    VISITANTE (sin acceso al sistema). Para obtener acceso debe solicitarlo y el administrador asignar el rol."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ("first_name", "last_name", "email"):
            self.fields[f].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "VISITANTE"
        user.status = Status.APPROVED
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class UserCreateForm(StyledFormMixin, UserCreationForm):
    role = forms.ChoiceField(label="Rol", choices=ASSIGNABLE_ROLES)

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data["role"]
        user.status = Status.APPROVED
        user.is_active = True
        if commit:
            user.save()
        return user


class UserEditForm(StyledFormMixin, forms.ModelForm):
    role = forms.ChoiceField(label="Rol", choices=ASSIGNABLE_ROLES)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "role", "is_active")
