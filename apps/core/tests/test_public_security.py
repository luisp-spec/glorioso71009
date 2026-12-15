import os

from django.conf import settings
from django.test import override_settings
from django.urls import reverse

from apps.audit.models import AuditLog
from apps.configuration.models import Institution

from .base import PW, Base


class PublicTests(Base):
    def test_public_pages_do_not_expose_private_data(self):
        self.student(1, first_name="SecretoNombre")
        for name in ("virtual_tour:home", "virtual_tour:tour", "accounts:login", "accounts:register"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 200, name)
            self.assertNotContains(r, "SecretoNombre")
        r = self.client.get(reverse("virtual_tour:home"))
        self.assertContains(r, "GLORIOSO")
        self.assertContains(r, "INGRESAR AL SISTEMA")
        self.assertContains(r, "EXPLORAR INSTITUCIÓN")
        self.assertContains(r, "Omitir animación")

    def test_tour_points_api_has_nine_places_and_flags_conceptual(self):
        data = self.client.get(reverse("virtual_tour:points")).json()["points"]
        self.assertEqual(len(data), 9)
        keys = {p["key"] for p in data}
        self.assertEqual(keys, {"fachada", "acceso", "patio", "cancha", "aulas", "direccion", "biblioteca",
                                "sala_profesores", "areas_comunes"})
        self.assertTrue(all(p["conceptual"] for p in data if p["key"] in ("aulas", "direccion", "biblioteca")))

    def test_3d_assets_and_spots_consistent(self):
        js = open(os.path.join(settings.BASE_DIR, "static/js/school3d.js"), encoding="utf-8").read()
        from apps.virtual_tour.models import TourPoint
        for p in TourPoint.objects.all():
            self.assertIn(p.key, js, f"El punto {p.key} no tiene posición 3D")
        self.assertTrue(os.path.exists(os.path.join(settings.BASE_DIR, "static/vendor/three/three.min.js")))

    def test_institution_data_is_configurable_and_not_invented(self):
        inst = Institution.get()
        self.assertEqual((inst.director_name, inst.mission, inst.vision, inst.about), ("", "", "", ""))
        r = self.client.get(reverse("virtual_tour:home"))
        self.assertNotContains(r, "Misión")
        inst.mission = "Misión de prueba"; inst.save()
        self.assertContains(self.client.get(reverse("virtual_tour:home")), "Misión de prueba")

    def test_csrf_enforced_on_login(self):
        from django.test import Client
        c = Client(enforce_csrf_checks=True)
        r = c.post(reverse("accounts:login"), {"username": "admin1", "password": PW})
        self.assertEqual(r.status_code, 403)

    def test_security_headers_and_session_cookie_flags(self):
        r = self.client.get(reverse("virtual_tour:home"))
        self.assertEqual(r["X-Frame-Options"], "DENY")
        self.assertEqual(r["X-Content-Type-Options"], "nosniff")
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)

    def test_uploaded_media_requires_login_and_blocks_traversal(self):
        self.assertEqual(self.client.get("/archivos/students/x.jpg").status_code, 302)
        self.login(self.admin)
        self.assertEqual(self.client.get("/archivos/../manage.py").status_code, 404)
        self.assertEqual(self.client.get("/archivos/students/no-existe.jpg").status_code, 404)

    def test_audit_records_login_logout_failed_and_hides_from_others(self):
        self.client.post(reverse("accounts:login"), {"username": "dir1", "password": "x"})
        self.client.post(reverse("accounts:login"), {"username": "dir1", "password": PW})
        self.client.post(reverse("accounts:logout"))
        acts = set(AuditLog.objects.values_list("action", flat=True))
        self.assertTrue({"LOGIN_FAILED", "LOGIN", "LOGOUT"} <= acts)
        self.login(self.director)
        self.assertEqual(self.client.get(reverse("audit:list")).status_code, 403)

    def test_global_search_respects_role(self):
        a, b = self.student(1, first_name="Buscable"), self.student(2, first_name="Buscable")
        self.enroll(a, self.sec_a); self.enroll(b, self.sec_b)
        self.login(self.teacher_u)
        data = self.client.get(reverse("core:search"), {"q": "Buscable"}).json()
        self.assertEqual(len([d for d in data if d["type"] == "Estudiante"]), 1)
        self.login(self.guardian_u)
        self.assertEqual(self.client.get(reverse("core:search"), {"q": "Buscable"}).json(), [])

    def test_dashboard_for_each_role_and_data_endpoint(self):
        self.enroll(self.student(1))
        for u in (self.admin, self.director, self.staff, self.teacher_u, self.evaluator):
            self.login(u)
            self.assertEqual(self.client.get(reverse("core:dashboard")).status_code, 200, u.username)
            d = self.client.get(reverse("core:dashboard_data")).json()
            self.assertIn("grades", d)
        self.login(self.admin)
        self.assertEqual(self.client.get(reverse("core:dashboard_data")).json()["grades"]["data"], [1])

    def test_every_panel_page_renders_for_superadmin(self):
        self.enroll(self.student(1))
        self.login(self.admin)
        names = ["core:dashboard", "students:student_list", "students:student_create", "guardians:guardian_list",
                 "teachers:teacher_list", "teachers:assignment_list", "enrollment:list", "enrollment:create",
                 "academics:home", "academics:year_list", "academics:period_list", "academics:section_list",
                 "academics:area_list", "academics:competency_list", "academics:section_create",
                 "evaluations:grid", "attendance:daily", "attendance:monthly", "schedules:weekly", "schedules:slot_list",
                 "schedules:event_list", "library:book_list", "library:loan_list", "library:loan_create",
                 "reports:center", "reports:import_students", "accounts:user_list", "accounts:user_create",
                 "audit:list", "configuration:institution", "configuration:backup", "notifications:list"]
        for n in names:
            self.assertEqual(self.client.get(reverse(n)).status_code, 200, n)

    def test_backup_download_is_json_and_admin_only(self):
        self.login(self.admin)
        r = self.client.post(reverse("configuration:backup"))
        self.assertEqual(r["Content-Type"], "application/json")
        import json
        self.assertIsInstance(json.loads(r.content), list)
        self.login(self.director)
        self.assertEqual(self.client.post(reverse("configuration:backup")).status_code, 403)
