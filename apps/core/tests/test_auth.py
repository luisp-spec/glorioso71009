from django.urls import reverse

from apps.accounts.models import User

from .base import PW, Base


class RegistrationTests(Base):
    def test_public_registration_creates_visitor_without_system_access(self):
        r = self.client.post(reverse("accounts:register"), {
            "username": "nuevo", "first_name": "N", "last_name": "U", "email": "n@example.invalid",
            "password1": PW, "password2": PW, "role": "SUPERADMIN", "is_superuser": "on", "status": "APROBADO"})
        self.assertRedirects(r, reverse("portal:account"))
        u = User.objects.get(username="nuevo")
        self.assertEqual((u.role, u.is_superuser, u.is_staff), ("VISITANTE", False, False))
        # un visitante NO entra al sistema académico ni a datos de estudiantes
        for name in ("students:student_list", "enrollment:list", "reports:center", "attendance:daily", "audit:list"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
        self.assertRedirects(self.client.get(reverse("core:dashboard")), reverse("portal:account"))
        self.assertEqual(self.client.get(reverse("core:search"), {"q": "ab"}).json(), [])

    def test_visitor_can_request_access_and_admin_assigns_role(self):
        self.client.post(reverse("accounts:register"), {"username": "doc9", "first_name": "D", "last_name": "N",
                         "email": "d@example.invalid", "password1": PW, "password2": PW})
        self.client.post(reverse("portal:request_access"))
        u = User.objects.get(username="doc9")
        self.assertEqual(u.status, "PENDIENTE")
        self.login(self.admin)
        self.client.post(reverse("accounts:user_decision", args=[u.pk]), {"action": "approve", "role": "DOCENTE"})
        u.refresh_from_db()
        self.assertEqual((u.role, u.status), ("DOCENTE", "APROBADO"))

    def test_rejected_access_request_keeps_visitor(self):
        u = User.objects.create_user("vv", password=PW, role="VISITANTE", status="PENDIENTE")
        self.login(self.admin)
        self.client.post(reverse("accounts:user_decision", args=[u.pk]), {"action": "reject"})
        u.refresh_from_db()
        self.assertEqual((u.role, u.status, u.is_active), ("VISITANTE", "APROBADO", True))

    def test_login_ok_and_lockout_after_repeated_failures(self):
        r = self.client.post(reverse("accounts:login"), {"username": "dir1", "password": PW})
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        for _ in range(5):
            self.client.post(reverse("accounts:login"), {"username": "doc1", "password": "mala"})
        r = self.client.post(reverse("accounts:login"), {"username": "doc1", "password": PW})
        self.assertContains(r, "Demasiados intentos")

    def test_admin_approves_with_role_but_never_superadmin(self):
        u = User.objects.create_user("pend2", password=PW, role="SIN_ROL", status="PENDIENTE", is_active=False)
        self.login(self.admin)
        self.client.post(reverse("accounts:user_decision", args=[u.pk]), {"action": "approve", "role": "SUPERADMIN"})
        u.refresh_from_db()
        self.assertEqual(u.status, "PENDIENTE")
        self.client.post(reverse("accounts:user_decision", args=[u.pk]), {"action": "approve", "role": "DOCENTE"})
        u.refresh_from_db()
        self.assertEqual((u.role, u.status, u.is_active), ("DOCENTE", "APROBADO", True))

    def test_non_admin_cannot_manage_users(self):
        u = User.objects.create_user("pend3", password=PW, role="SIN_ROL", status="PENDIENTE", is_active=False)
        for user in (self.director, self.staff, self.teacher_u, self.evaluator):
            self.login(user)
            self.assertEqual(self.client.get(reverse("accounts:user_list")).status_code, 403)
            self.client.post(reverse("accounts:user_decision", args=[u.pk]), {"action": "approve", "role": "DIRECTOR"})
            u.refresh_from_db()
            self.assertEqual(u.status, "PENDIENTE")

    def test_superadmin_cannot_be_modified_from_ui(self):
        self.login(self.admin)
        r = self.client.post(reverse("accounts:user_edit", args=[self.admin.pk]), {
            "first_name": "x", "last_name": "y", "email": "", "role": "DOCENTE", "is_active": "on"})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, "SUPERADMIN")

    def test_role_cannot_be_promoted_by_model_save(self):
        u = User.objects.create_user("x1", password=PW, role="SUPERADMIN", status="APROBADO")
        self.assertEqual(u.role, "SIN_ROL")
