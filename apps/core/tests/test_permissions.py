from django.urls import reverse

from .base import Base


class PermissionTests(Base):
    def test_anonymous_redirected_to_login(self):
        for name in ("core:dashboard", "students:student_list", "reports:center", "attendance:daily"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn("/ingresar/", r["Location"])

    def test_evaluator_is_read_only_and_cannot_export(self):
        self.login(self.evaluator)
        self.assertEqual(self.client.get(reverse("students:student_list")).status_code, 200)
        r = self.client.post(reverse("students:student_create"), {"first_name": "x"})
        self.assertEqual(r.status_code, 302)  # bloqueado por middleware
        self.assertEqual(self.client.get(reverse("reports:center")).status_code, 403)
        self.assertEqual(self.client.get("/reportes/descargar/estudiantes.xlsx").status_code, 403)
        from apps.students.models import Student
        self.assertEqual(Student.objects.count(), 0)

    def test_teacher_sees_only_own_section_students(self):
        mine = self.student(1)
        theirs = self.student(2)
        self.enroll(mine, self.sec_a)
        self.enroll(theirs, self.sec_b)
        self.login(self.teacher_u)
        r = self.client.get(reverse("students:student_list"))
        self.assertContains(r, mine.first_name)
        self.assertNotContains(r, theirs.first_name)
        self.assertEqual(self.client.get(reverse("students:student_detail", args=[theirs.pk])).status_code, 404)

    def test_teacher_cannot_edit_students_or_admin_modules(self):
        s = self.student(1)
        self.enroll(s)
        self.login(self.teacher_u)
        self.assertEqual(self.client.get(reverse("students:student_edit", args=[s.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("enrollment:list")).status_code, 403)
        self.assertEqual(self.client.get(reverse("enrollment:quick")).status_code, 403)
        self.assertEqual(self.client.get(reverse("configuration:institution")).status_code, 403)
        self.assertEqual(self.client.get(reverse("audit:list")).status_code, 403)

    def test_guardian_only_sees_linked_students(self):
        from apps.guardians.models import Guardian, StudentGuardian
        mine, other = self.student(1), self.student(2)
        self.enroll(mine); self.enroll(other)
        g = Guardian.objects.create(user=self.guardian_u, first_name="Pa", paternal_surname="Dre", doc_type="OTRO", doc_number="DEMO-A1")
        StudentGuardian.objects.create(student=mine, guardian=g, relationship="PADRE")
        self.login(self.guardian_u)
        r = self.client.get(reverse("guardians:portal"))
        self.assertContains(r, mine.first_name)
        self.assertNotContains(r, other.first_name)
        self.assertEqual(self.client.get(reverse("students:student_list")).status_code, 403)

    def test_only_superadmin_can_hard_delete(self):
        s = self.student(1)
        self.login(self.staff)
        self.client.post(reverse("students:student_delete", args=[s.pk]), {"hard": "1"})
        s.refresh_from_db()
        self.assertFalse(s.is_active)  # baja lógica, no eliminación
