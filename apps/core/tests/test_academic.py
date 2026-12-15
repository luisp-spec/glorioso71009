from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone

from apps.attendance.models import Attendance
from apps.enrollment.models import Enrollment
from apps.evaluations.models import AreaConclusion, Evaluation
from apps.library.models import Book, Loan

from .base import Base


class EnrollmentTests(Base):
    def test_enrollment_unique_per_year_and_capacity(self):
        s1, s2, s3 = self.student(1), self.student(2), self.student(3)
        self.enroll(s1); self.enroll(s2)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.enroll(s1, self.sec_b)
        e = Enrollment(student=s3, academic_year=self.year, section=self.sec_a, enrolled_on=timezone.localdate())
        with self.assertRaises(ValidationError):
            e.full_clean()  # capacidad = 2

    def test_staff_creates_enrollment_via_view(self):
        s = self.student(1)
        self.login(self.staff)
        r = self.client.post(reverse("enrollment:create"), {
            "student": s.pk, "academic_year": self.year.pk, "section": self.sec_b.pk, "enrollment_type": "NUEVO",
            "status": "ACTIVA", "enrolled_on": timezone.localdate().isoformat(), "origin_school": "", "observations": ""})
        self.assertRedirects(r, reverse("enrollment:list"))
        self.assertEqual(Enrollment.objects.filter(student=s).count(), 1)


class AttendanceTests(Base):
    def test_teacher_registers_own_section_only(self):
        e1 = self.enroll(self.student(1), self.sec_a)
        e2 = self.enroll(self.student(2), self.sec_b)
        self.login(self.teacher_u)
        today = timezone.localdate().isoformat()
        r = self.client.post(reverse("attendance:daily"), {"section": self.sec_a.pk, "date": today,
                                                         f"st_{e1.pk}": "F", f"ob_{e1.pk}": "enfermo"})
        self.assertEqual(Attendance.objects.get(enrollment=e1).status, "F")
        self.client.post(reverse("attendance:daily"), {"section": self.sec_b.pk, "date": today, f"st_{e2.pk}": "F"})
        self.assertFalse(Attendance.objects.filter(enrollment=e2).exists())

    def test_cannot_register_future_and_upsert(self):
        e = self.enroll(self.student(1))
        self.login(self.admin)
        fut = (timezone.localdate() + timezone.timedelta(days=3)).isoformat()
        self.client.post(reverse("attendance:daily"), {"section": self.sec_a.pk, "date": fut, f"st_{e.pk}": "P"})
        self.assertEqual(Attendance.objects.count(), 0)
        today = timezone.localdate().isoformat()
        for st in ("P", "T"):
            self.client.post(reverse("attendance:daily"), {"section": self.sec_a.pk, "date": today, f"st_{e.pk}": st})
        self.assertEqual(Attendance.objects.filter(enrollment=e).count(), 1)
        self.assertEqual(Attendance.objects.get(enrollment=e).status, "T")

    def test_monthly_report_renders(self):
        self.enroll(self.student(1))
        self.login(self.director)
        r = self.client.get(reverse("attendance:monthly"), {"section": self.sec_a.pk})
        self.assertEqual(r.status_code, 200)


class EvaluationTests(Base):
    def test_grid_save_levels_and_conclusion(self):
        e = self.enroll(self.student(1))
        self.login(self.teacher_u)
        data = {"section": self.sec_a.pk, "period": self.period.pk, "area": self.area.pk,
                f"lv_{e.pk}_{self.comp.pk}": "AD", f"cc_{e.pk}": "Muy buen desempeño."}
        self.client.post(reverse("evaluations:grid"), data)
        self.assertEqual(Evaluation.objects.get(enrollment=e).level, "AD")
        self.assertEqual(AreaConclusion.objects.get(enrollment=e).text, "Muy buen desempeño.")
        data[f"lv_{e.pk}_{self.comp.pk}"] = "B"
        self.client.post(reverse("evaluations:grid"), data)
        self.assertEqual(Evaluation.objects.filter(enrollment=e).count(), 1)

    def test_invalid_level_ignored_and_other_teacher_blocked(self):
        e = self.enroll(self.student(1), self.sec_a)
        data = {"section": self.sec_a.pk, "period": self.period.pk, "area": self.area.pk, f"lv_{e.pk}_{self.comp.pk}": "20"}
        self.login(self.teacher_u)
        self.client.post(reverse("evaluations:grid"), data)
        self.assertEqual(Evaluation.objects.count(), 0)
        data[f"lv_{e.pk}_{self.comp.pk}"] = "A"
        self.login(self.other_teacher_u)
        self.client.post(reverse("evaluations:grid"), data)
        self.assertEqual(Evaluation.objects.count(), 0)

    def test_no_numeric_average_field(self):
        names = {f.name for f in Evaluation._meta.get_fields()}
        self.assertFalse({"score", "grade_value", "average", "numeric"} & names)


class LibraryTests(Base):
    def test_loan_availability_and_return(self):
        st = self.student(1)
        b = Book.objects.create(inventory_code="DEMO-L1", title="Libro", copies=1)
        self.login(self.staff)
        data = {"book": b.pk, "student": st.pk, "loaned_at": timezone.localdate().isoformat(),
                "due_date": (timezone.localdate() + timezone.timedelta(days=7)).isoformat(), "notes": ""}
        self.client.post(reverse("library:loan_create"), data)
        self.assertEqual(b.available, 0)
        r = self.client.post(reverse("library:loan_create"), data)
        self.assertContains(r, "No hay ejemplares")
        loan = Loan.objects.get()
        self.client.post(reverse("library:loan_return", args=[loan.pk]))
        self.assertEqual(b.available, 1)
