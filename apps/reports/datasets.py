"""Cada reporte devuelve (título, subtítulo, encabezados, filas). Los mismos datos alimentan PDF y Excel."""
import calendar

from django.db.models import Count, Q
from django.utils import timezone

from apps.academics.models import Area, Period, Section
from apps.attendance.models import Attendance
from apps.core.permissions import current_year
from apps.enrollment.models import Enrollment
from apps.evaluations.models import AreaConclusion, Evaluation
from apps.students.models import Student
from apps.teachers.models import Teacher


def _fmt(d):
    return d.strftime("%d/%m/%Y") if d else ""


def _section(params):
    sid = params.get("section")
    return Section.objects.select_related("grade", "academic_year").filter(pk=sid).first() if sid else None


def _enrollments(params):
    qs = Enrollment.objects.select_related("student", "section__grade", "academic_year")
    year = params.get("year") or (current_year().pk if current_year() else None)
    if year:
        qs = qs.filter(academic_year_id=year)
    if params.get("grade"):
        qs = qs.filter(section__grade_id=params["grade"])
    if params.get("section"):
        qs = qs.filter(section_id=params["section"])
    return qs.order_by("section__grade__number", "section__letter", "student__paternal_surname", "student__first_name")


def students(params):
    rows = [[i, e.student.doc_number, e.student.full_name, e.student.get_sex_display(), _fmt(e.student.birth_date),
             e.student.age, e.section.label, e.get_status_display()]
            for i, e in enumerate(_enrollments(params), 1)]
    return ("Nómina de estudiantes", _subtitle(params), ["N.º", "Documento", "Apellidos y nombres", "Sexo",
            "Nacimiento", "Edad", "Grado/Sección", "Estado"], rows)


def teachers(params):
    qs = Teacher.objects.active().order_by("paternal_surname", "first_name")
    rows = [[i, t.doc_number, t.full_name, t.get_staff_type_display(), t.position, t.specialty, t.phone,
             t.get_employment_status_display()] for i, t in enumerate(qs, 1)]
    return ("Directorio de docentes y personal", "", ["N.º", "Documento", "Apellidos y nombres", "Tipo", "Cargo",
            "Especialidad", "Teléfono", "Estado"], rows)


def enrollments(params):
    rows = [[i, e.academic_year.year, e.student.doc_number, e.student.full_name, e.section.label,
             e.get_enrollment_type_display(), e.get_status_display(), _fmt(e.enrolled_on)]
            for i, e in enumerate(_enrollments(params), 1)]
    return ("Reporte de matrículas", _subtitle(params), ["N.º", "Año", "Documento", "Estudiante", "Sección",
            "Tipo", "Estado", "Fecha"], rows)


def attendance(params):
    from datetime import date
    today = timezone.localdate()
    year = int(params.get("y") or today.year)
    month = int(params.get("month") or today.month)
    enrs = list(_enrollments(params).filter(status="ACTIVA"))
    att = Attendance.objects.filter(enrollment__in=enrs, date__year=year, date__month=month) \
        .values("enrollment").annotate(p=Count("id", filter=Q(status="P")), t=Count("id", filter=Q(status="T")),
                                       f=Count("id", filter=Q(status="F")), j=Count("id", filter=Q(status="J")))
    m = {a["enrollment"]: a for a in att}
    rows = []
    for i, e in enumerate(enrs, 1):
        a = m.get(e.pk, {"p": 0, "t": 0, "f": 0, "j": 0})
        tot = a["p"] + a["t"] + a["f"] + a["j"]
        pct = f"{(a['p'] + a['t']) * 100 / tot:.1f}%" if tot else "—"
        rows.append([i, e.student.full_name, e.section.label, a["p"], a["t"], a["f"], a["j"], pct])
    return (f"Asistencia mensual — {month:02d}/{year}", _subtitle(params),
            ["N.º", "Estudiante", "Sección", "Asistió", "Tardanza", "Faltó", "Justificada", "% asistencia"], rows)


def evaluations(params):
    period = Period.objects.filter(pk=params.get("period")).first()
    area = Area.objects.filter(pk=params.get("area")).first()
    enrs = list(_enrollments(params).filter(status="ACTIVA"))
    comps = list(area.competencies.all()) if area else list(
        Area.objects.prefetch_related("competencies").first().competencies.all()) if Area.objects.exists() else []
    ev = Evaluation.objects.filter(enrollment__in=enrs, competency__in=comps)
    if period:
        ev = ev.filter(period=period)
    m = {(e.enrollment_id, e.competency_id): e.level for e in ev}
    headers = ["N.º", "Estudiante", "Sección"] + [f"C{i}" for i, _ in enumerate(comps, 1)]
    rows = [[i, e.student.full_name, e.section.label] + [m.get((e.pk, c.pk), "") for c in comps]
            for i, e in enumerate(enrs, 1)]
    legend = " | ".join(f"C{i}: {c.name}" for i, c in enumerate(comps, 1))
    sub = f"{area or ''} · {period or 'Todos los periodos'}".strip(" ·")
    return ("Registro de evaluaciones por competencias", f"{sub}  —  {legend}"[:600], headers, rows)


def academic(params):
    """Resumen: distribución de niveles de logro por área (conteos, sin promedios numéricos)."""
    enrs = _enrollments(params)
    period = params.get("period")
    qs = Evaluation.objects.filter(enrollment__in=enrs)
    if period:
        qs = qs.filter(period_id=period)
    data = qs.values("competency__area__name", "level").annotate(n=Count("id"))
    areas = {}
    for d in data:
        areas.setdefault(d["competency__area__name"], {})[d["level"]] = d["n"]
    rows = [[a, v.get("AD", 0), v.get("A", 0), v.get("B", 0), v.get("C", 0), sum(v.values())]
            for a, v in sorted(areas.items())]
    return ("Reporte académico — niveles de logro por área", _subtitle(params),
            ["Área curricular", "AD", "A", "B", "C", "Total registros"], rows)


def institutional(params):
    year = current_year()
    enr = Enrollment.objects.filter(academic_year=year, status="ACTIVA") if year else Enrollment.objects.none()
    rows = [["Año escolar vigente", str(year or "—")],
            ["Estudiantes activos", Student.objects.active().count()],
            ["Matrículas activas del año", enr.count()],
            ["Docentes activos", Teacher.objects.active().filter(staff_type="DOCENTE").count()],
            ["Personal total activo", Teacher.objects.active().count()],
            ["Secciones del año", Section.objects.filter(academic_year=year).count() if year else 0]]
    for g in enr.values("section__grade__number").annotate(n=Count("id")).order_by("section__grade__number"):
        rows.append([f"Matriculados en {g['section__grade__number']}° grado", g["n"]])
    return ("Estadísticas institucionales", f"Generado el {_fmt(timezone.localdate())}", ["Indicador", "Valor"], rows)


def _subtitle(params):
    sec = _section(params)
    parts = []
    y = params.get("year") or (current_year().pk if current_year() else None)
    if y:
        from apps.academics.models import AcademicYear
        yy = AcademicYear.objects.filter(pk=y).first()
        parts.append(f"Año {yy}" if yy else "")
    if sec:
        parts.append(f"Sección {sec.label}")
    return " · ".join(p for p in parts if p)


REPORTS = {
    "estudiantes": ("Nómina de estudiantes", students, "estudiantes"),
    "docentes": ("Directorio de docentes y personal", teachers, "docentes"),
    "matriculas": ("Reporte de matrículas", enrollments, "matriculas"),
    "asistencia": ("Asistencia mensual", attendance, "asistencias"),
    "evaluaciones": ("Evaluaciones por competencias", evaluations, "evaluaciones"),
    "academico": ("Reporte académico (niveles de logro)", academic, "reportes_academicos"),
    "institucional": ("Estadísticas institucionales", institutional, "estadisticas"),
}
