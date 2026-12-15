from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Exige sesión iniciada y que el rol del usuario esté en `roles`."""
    roles = ()
    raise_exception = False

    def test_func(self):
        u = self.request.user
        return u.is_authenticated and u.status == "APROBADO" and u.is_active and u.role in self.roles

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().handle_no_permission()
