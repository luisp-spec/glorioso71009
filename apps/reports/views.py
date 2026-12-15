from django import forms
from django.contrib import messages
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from apps.academics.models import AcademicYear, Area, Grade, Period, Section
from apps.accounts.roles import ENROLL, REPORTS, Role
from apps.audit.services import log_action
from apps.core.mixins import RoleRequiredMixin
from apps.core.permissions import current_year
from apps.enrollment.models import Enrollment
from apps.students.models import Student

from . import datasets, exporters, importer

REPORT_ROLES = REPORTS  # el evaluador externo no exporta información


class ReportCenter(RoleRequiredMixin, View):
    roles = REPORT_ROLES

    def get(self, request):
        return render(request, "reports/center.html", {
            "reports": [(k, v[0]) for k, v in datasets.REPORTS.items()],
            "years": AcademicYear.objects.all(), "grades": Grade.objects.all(),
            "sections": Section.objects.select_related("grade", "academic_year").order_by("-academic_year__year", "grade__number", "letter"),
            "periods": Period.objects.select_related("academic_year"), "areas": Area.objects.all(),
            "current_year": current_year(), "months": range(1, 13)})


class ReportDownload(RoleRequiredMixin, View):
    roles = REPORT_ROLES

    def get(self, request, kind, fmt):
        if kind not in datasets.REPORTS or fmt not in ("pdf", "xlsx"):
            raise Http404
        label, fn, fname = datasets.REPORTS[kind]
        params = {k: v for k, v in request.GET.items() if v}
        title, subtitle, headers, rows = fn(params)
        log_action(request.user, "EXPORT", None, f"{label} ({fmt.upper()}) · {len(rows)} filas")
        if fmt == "xlsx":
            return exporters.excel_response(title, subtitle, headers, rows, fname)
        return exporters.pdf_response(title, subtitle, headers, rows, fname)


class StudentFicha(RoleRequiredMixin, View):
    roles = REPORT_ROLES

    def get(self, request, pk):
        s = get_object_or_404(Student, pk=pk)
        enr = s.enrollments.select_related("section__grade", "academic_year").order_by("-academic_year__year").first()
        blocks = [
            ("Datos del estudiante", [
                ("Apellidos y nombres", s.full_name), ("Documento", f"{s.doc_type} {s.doc_number}"),
                ("Fecha de nacimiento", s.birth_date.strftime("%d/%m/%Y")), ("Edad", f"{s.age} años"),
                ("Sexo", s.get_sex_display()), ("Dirección", s.address), ("Teléfono", s.phone)]),
            ("Matrícula vigente", [
                ("Año escolar", enr.academic_year if enr else ""), ("Grado y sección", enr.section.label if enr else ""),
                ("Tipo de matrícula", enr.get_enrollment_type_display() if enr else ""),
                ("Estado", enr.get_status_display() if enr else ""),
                ("Fecha", enr.enrolled_on.strftime("%d/%m/%Y") if enr else "")]),
            ("Apoderados", [(f"{l.get_relationship_display()}{' (principal)' if l.is_primary else ''}",
                             f"{l.guardian.full_name} · Tel. {l.guardian.phone or '—'}")
                            for l in s.guardian_links.select_related("guardian")] or [("—", "Sin apoderados registrados")]),
        ]
        log_action(request.user, "EXPORT", s, "Ficha del estudiante (PDF)")
        return exporters.ficha_pdf("Ficha del estudiante", blocks, f"ficha_{s.doc_number}")


class EnrollmentFicha(RoleRequiredMixin, View):
    roles = REPORT_ROLES

    def get(self, request, pk):
        e = get_object_or_404(Enrollment.objects.select_related("student", "section__grade", "academic_year"), pk=pk)
        s = e.student
        blocks = [
            ("Estudiante", [("Apellidos y nombres", s.full_name), ("Documento", f"{s.doc_type} {s.doc_number}"),
                            ("Fecha de nacimiento", s.birth_date.strftime("%d/%m/%Y"))]),
            ("Matrícula", [("Año escolar", e.academic_year), ("Grado y sección", e.section.label),
                           ("Tipo", e.get_enrollment_type_display()), ("Estado", e.get_status_display()),
                           ("Fecha de matrícula", e.enrolled_on.strftime("%d/%m/%Y")),
                           ("Procedencia", e.origin_school), ("Observaciones", e.observations)]),
            ("Apoderados", [(l.get_relationship_display(), f"{l.guardian.full_name} · {l.guardian.phone or '—'}")
                            for l in s.guardian_links.select_related("guardian")] or [("—", "Sin apoderados registrados")]),
        ]
        log_action(request.user, "EXPORT", e, "Ficha de matrícula (PDF)")
        return exporters.ficha_pdf("Ficha de matrícula", blocks, f"matricula_{s.doc_number}_{e.academic_year}")


class ImportUpload(forms.Form):
    file = forms.FileField(label="Archivo Excel (.xlsx)")


class ImportStudents(RoleRequiredMixin, View):
    """Paso 1: subir y validar. Paso 2 (confirm): guardar en una transacción."""
    roles = ENROLL

    def get(self, request):
        return render(request, "reports/import.html", {"form": ImportUpload()})

    def post(self, request):
        if request.POST.get("step") == "confirm":
            rows = request.session.pop("import_students", None)
            if not rows:
                messages.error(request, "La sesión de importación expiró. Suba el archivo de nuevo.")
                return redirect("reports:import_students")
            with transaction.atomic():
                created = 0
                for r in rows:
                    if Student.objects.filter(doc_type=r["doc_type"], doc_number=r["doc_number"]).exists():
                        raise ValueError("Duplicado detectado durante la confirmación.")
                    Student.objects.create(**r)
                    created += 1
            log_action(request.user, "IMPORT", None, f"Importación de estudiantes: {created} registros")
            messages.success(request, f"Se importaron {created} estudiantes.")
            return redirect("students:student_list")
        form = ImportUpload(request.POST, request.FILES)
        if not form.is_valid():
            return render(request, "reports/import.html", {"form": form})
        f = request.FILES["file"]
        if f.size > 5 * 1024 * 1024:
            messages.error(request, "El archivo supera 5 MB.")
            return redirect("reports:import_students")
        valid, errors, fatal = importer.parse_students(f)
        if fatal:
            messages.error(request, fatal)
            return redirect("reports:import_students")
        request.session["import_students"] = valid if not errors else None
        return render(request, "reports/import_preview.html", {
            "valid": valid, "errors": errors, "can_confirm": bool(valid) and not errors})


def import_template(request):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "estudiantes"
    ws.append(importer.COLUMNS)
    ws.append(["OTRO", "DEMO-EJ-001", "Nombre Ficticio", "Apellido", "Ejemplo", "15/03/2016", "M"])
    import io
    buf = io.BytesIO()
    wb.save(buf)
    r = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    r["Content-Disposition"] = 'attachment; filename="plantilla_importar_estudiantes.xlsx"'
    return r
