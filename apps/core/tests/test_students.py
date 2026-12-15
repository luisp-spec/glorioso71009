from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse

from apps.audit.models import AuditLog
from apps.students.models import Student

from .base import Base


class StudentTests(Base):
    def form(self, **kw):
        d = {"doc_type": "DNI", "doc_number": "12345678", "first_name": "Rosa", "paternal_surname": "Quispe",
             "maternal_surname": "Mamani", "birth_date": "2017-04-02", "sex": "F", "address": "", "phone": ""}
        d.update(kw)
        return d

    def test_create_edit_and_audit(self):
        self.login(self.staff)
        r = self.client.post(reverse("students:student_create"), self.form())
        s = Student.objects.get(doc_number="12345678")
        self.assertRedirects(r, reverse("students:student_detail", args=[s.pk]))
        self.client.post(reverse("students:student_edit", args=[s.pk]), self.form(first_name="Rosa María"))
        s.refresh_from_db()
        self.assertEqual(s.first_name, "Rosa María")
        log = AuditLog.objects.filter(action="UPDATE", model_name="students.Student").first()
        self.assertEqual(log.user, self.staff)
        self.assertIn("first_name", log.changes)

    def test_dni_validation_and_duplicates(self):
        self.login(self.staff)
        r = self.client.post(reverse("students:student_create"), self.form(doc_number="123"))
        self.assertContains(r, "8 dígitos")
        self.client.post(reverse("students:student_create"), self.form())
        r = self.client.post(reverse("students:student_create"), self.form())
        self.assertEqual(Student.objects.count(), 1)
        r = self.client.post(reverse("students:student_create"), self.form(doc_number="87654321"))
        self.assertContains(r, "Posible duplicado")

    def test_db_unique_constraint(self):
        self.student(1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Student.objects.create(doc_type="OTRO", doc_number="DEMO-0001", first_name="x", paternal_surname="y",
                                   birth_date=date(2018, 1, 1), sex="M")

    def test_future_birth_date_rejected(self):
        with self.assertRaises(ValidationError):
            Student(doc_type="OTRO", doc_number="Z1", first_name="a", paternal_surname="b",
                    birth_date=date(2999, 1, 1), sex="M").full_clean()

    def test_soft_delete_and_restore(self):
        s = self.student(1)
        self.login(self.staff)
        self.client.post(reverse("students:student_delete", args=[s.pk]))
        s.refresh_from_db()
        self.assertFalse(s.is_active)
        self.assertIsNotNone(s.deleted_at)
        self.client.post(reverse("students:student_restore", args=[s.pk]))
        s.refresh_from_db()
        self.assertTrue(s.is_active)

    def test_search_and_pagination(self):
        for i in range(25):
            self.student(i + 1)
        self.login(self.admin)
        r = self.client.get(reverse("students:student_list"))
        self.assertEqual(len(r.context["object_list"]), 20)
        r = self.client.get(reverse("students:student_list"), {"q": "Apellido7"})
        self.assertEqual(len(r.context["object_list"]), 1)
