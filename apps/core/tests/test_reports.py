import io

from django.urls import reverse
from openpyxl import Workbook, load_workbook

from apps.students.models import Student

from .base import Base


class ReportTests(Base):
    def setUp(self):
        for i in range(1, 4):
            self.enroll(self.student(i), self.sec_b)

    def test_excel_exports_with_institutional_header_and_data(self):
        self.login(self.admin)
        for kind in ("estudiantes", "docentes", "matriculas", "asistencia", "evaluaciones", "academico", "institucional"):
            r = self.client.get(f"/reportes/descargar/{kind}.xlsx")
            self.assertEqual(r.status_code, 200, kind)
            self.assertIn("spreadsheetml", r["Content-Type"])
        r = self.client.get("/reportes/descargar/estudiantes.xlsx")
        ws = load_workbook(io.BytesIO(r.content)).active
        self.assertIn("GLORIOSO", ws["A1"].value.upper())
        self.assertEqual(ws.max_row, 4 + 3)
        self.assertIsNotNone(ws.auto_filter.ref)

    def test_pdf_exports_are_valid_pdfs(self):
        self.login(self.director)
        for kind in ("estudiantes", "docentes", "matriculas", "asistencia", "evaluaciones", "academico", "institucional"):
            r = self.client.get(f"/reportes/descargar/{kind}.pdf")
            self.assertEqual(r.status_code, 200, kind)
            self.assertTrue(r.content.startswith(b"%PDF"), kind)
        s = Student.objects.first()
        self.assertTrue(self.client.get(reverse("reports:student_ficha", args=[s.pk])).content.startswith(b"%PDF"))
        e = s.enrollments.first()
        self.assertTrue(self.client.get(reverse("reports:enrollment_ficha", args=[e.pk])).content.startswith(b"%PDF"))

    def test_filter_by_section(self):
        self.enroll(self.student(9), self.sec_a)
        self.login(self.admin)
        r = self.client.get("/reportes/descargar/estudiantes.xlsx", {"section": self.sec_a.pk})
        ws = load_workbook(io.BytesIO(r.content)).active
        self.assertEqual(ws.max_row, 4 + 1)

    def _xlsx(self, rows):
        wb = Workbook(); ws = wb.active
        ws.append(["tipo_documento", "documento", "nombres", "apellido_paterno", "apellido_materno", "fecha_nacimiento", "sexo"])
        for r in rows:
            ws.append(r)
        b = io.BytesIO(); wb.save(b); b.seek(0); b.name = "x.xlsx"
        return b

    def test_import_preview_confirm_and_transaction(self):
        self.login(self.staff)
        good = self._xlsx([["DNI", "11111111", "Ana", "Perez", "Luna", "01/02/2016", "F"],
                           ["DNI", "22222222", "Beto", "Rios", "", "03/04/2015", "M"]])
        r = self.client.post(reverse("reports:import_students"), {"file": good})
        self.assertContains(r, "Filas válidas: 2")
        self.assertEqual(Student.objects.filter(doc_number__in=["11111111", "22222222"]).count(), 0)  # nada guardado aún
        self.client.post(reverse("reports:import_students"), {"step": "confirm"})
        self.assertEqual(Student.objects.filter(doc_number__in=["11111111", "22222222"]).count(), 2)

    def test_import_detects_errors_and_duplicates_and_blocks_confirm(self):
        self.login(self.staff)
        bad = self._xlsx([["DNI", "123", "Ana", "Perez", "", "01/02/2016", "F"],
                          ["OTRO", "DEMO-0001", "Dup", "Licado", "", "01/02/2016", "M"],
                          ["DNI", "33333333", "Ok", "Fila", "", "mañana", "M"]])
        r = self.client.post(reverse("reports:import_students"), {"file": bad})
        self.assertContains(r, "3 fila(s) con errores")
        self.assertContains(r, "duplicado")
        before = Student.objects.count()
        self.client.post(reverse("reports:import_students"), {"step": "confirm"})
        self.assertEqual(Student.objects.count(), before)

    def test_import_rejects_missing_columns_and_non_excel(self):
        self.login(self.staff)
        wb = Workbook(); wb.active.append(["documento"]); b = io.BytesIO(); wb.save(b); b.seek(0); b.name = "x.xlsx"
        r = self.client.post(reverse("reports:import_students"), {"file": b}, follow=True)
        self.assertContains(r, "Faltan columnas")
        from django.core.files.uploadedfile import SimpleUploadedFile
        r = self.client.post(reverse("reports:import_students"), {"file": SimpleUploadedFile("a.xlsx", b"no es excel")}, follow=True)
        self.assertContains(r, "no es un Excel")
