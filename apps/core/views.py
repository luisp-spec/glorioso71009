import mimetypes

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils._os import safe_join
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.roles import Role

from .permissions import current_year, sections_for


@login_required
def dashboard(request):
    from apps.attendance.models import Attendance
    from apps.configuration.models import Institution  # noqa
    from apps.enrollment.models import Enrollment
    from apps.evaluations.models import Evaluation
    from apps.schedules.models import Event
    from apps.students.models import Student
    from apps.teachers.models import Teacher
    from apps.academics.models import Section

    if request.user.role == Role.GUARDIAN:
        from django.shortcuts import redirect
        return redirect("guardians:portal")
    if request.user.role == Role.VISITOR:
        from django.shortcuts import redirect
        return redirect("portal:account")
    if request.user.role in (Role.NONE,):
        return render(request, "core/no_role.html")

    year = current_year()
    today = timezone.localdate()
    enr = Enrollment.objects.filter(academic_year=year, status="ACTIVA") if year else Enrollment.objects.none()
    sections = sections_for(request.user, year)
    if request.user.role == Role.TEACHER:
        enr = enr.filter(section__in=sections)
    att_today = Attendance.objects.filter(date=today, enrollment__in=enr)
    present = att_today.filter(status__in=["P", "T"]).count()
    absent = att_today.filter(status__in=["F", "J"]).count()
    registered = att_today.count()
    stats = {
        "students": Student.objects.active().count() if request.user.role != Role.TEACHER
        else enr.values("student").distinct().count(),
        "teachers": Teacher.objects.active().filter(staff_type="DOCENTE").count(),
        "sections": sections.count(),
        "enrollments": enr.count(),
        "present": present, "absent": absent,
        "att_pct": round(present * 100 / registered, 1) if registered else None,
        "registered": registered,
    }
    events = Event.objects.filter(date__gte=today).order_by("date")[:5]
    from apps.audit.models import AuditLog
    recent = AuditLog.objects.select_related("user").order_by("-created_at")[:8] \
        if request.user.role in (Role.SUPERADMIN, Role.DIRECTOR) else []
    alerts = []
    if year is None:
        alerts.append("No hay año académico configurado. Cree uno en Gestión académica.")
    elif request.user.role in (Role.SUPERADMIN, Role.STAFF, Role.DIRECTOR):
        full = [s for s in Section.objects.filter(academic_year=year)
                if s.enrollments.filter(status="ACTIVA").count() >= s.capacity]
        if full:
            alerts.append(f"{len(full)} sección(es) alcanzaron su capacidad máxima.")
    if request.user.is_superadmin:
        from apps.accounts.models import Status, User
        n = User.objects.filter(status=Status.PENDING).count()
        if n:
            alerts.append(f"{n} solicitud(es) de acceso pendientes de aprobación.")
    return render(request, "core/dashboard.html", {
        "stats": stats, "events": events, "recent": recent, "alerts": alerts, "year": year,
    })


@login_required
def dashboard_data(request):
    """Datos reales para los gráficos (consultas a la base de datos)."""
    from datetime import timedelta
    from apps.attendance.models import Attendance
    from apps.enrollment.models import Enrollment
    from apps.evaluations.models import Evaluation

    year = current_year()
    enr = Enrollment.objects.filter(academic_year=year, status="ACTIVA") if year else Enrollment.objects.none()
    sections = sections_for(request.user, year)
    if request.user.role == Role.TEACHER:
        enr = enr.filter(section__in=sections)
    by_grade = enr.values("section__grade__number").annotate(n=Count("id")).order_by("section__grade__number")
    by_section = enr.values("section__grade__number", "section__letter").annotate(n=Count("id")) \
        .order_by("section__grade__number", "section__letter")
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    att = Attendance.objects.filter(date__in=days, enrollment__in=enr).values("date") \
        .annotate(total=Count("id"), ok=Count("id", filter=Q(status__in=["P", "T"])))
    att_map = {a["date"]: a for a in att}
    series = []
    for d in days:
        a = att_map.get(d)
        series.append(round(a["ok"] * 100 / a["total"], 1) if a and a["total"] else None)
    levels = Evaluation.objects.filter(enrollment__in=enr).values("level").annotate(n=Count("id"))
    lv = {x["level"]: x["n"] for x in levels}
    return JsonResponse({
        "grades": {"labels": [f"{g['section__grade__number']}°" for g in by_grade],
                   "data": [g["n"] for g in by_grade]},
        "sections": {"labels": [f"{s['section__grade__number']}°{s['section__letter']}" for s in by_section],
                     "data": [s["n"] for s in by_section]},
        "attendance": {"labels": [d.strftime("%d/%m") for d in days], "data": series},
        "levels": {"labels": ["AD", "A", "B", "C"], "data": [lv.get(k, 0) for k in ["AD", "A", "B", "C"]]},
    })


@login_required
def protected_media(request, path):
    """Los archivos subidos (fotos de menores, etc.) solo se entregan a usuarios con sesión."""
    if request.user.role in (Role.NONE, Role.VISITOR):
        raise Http404
    try:
        full = safe_join(settings.MEDIA_ROOT, path)
    except Exception:
        raise Http404
    import os
    if not os.path.isfile(full):
        raise Http404
    ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
    resp = FileResponse(open(full, "rb"), content_type=ctype)
    resp["Cache-Control"] = "private, max-age=3600"
    return resp


class GlobalSearchAPI(APIView):
    """Buscador global (DRF): estudiantes, docentes y libros según el rol."""

    def get(self, request):
        q = request.GET.get("q", "").strip()
        out = []
        if len(q) < 2 or request.user.role in (Role.NONE, Role.GUARDIAN):
            return Response(out)
        from apps.students.models import Student
        from apps.teachers.models import Teacher
        from apps.library.models import Book
        from django.urls import reverse
        sq = Student.objects.active().filter(
            Q(first_name__icontains=q) | Q(paternal_surname__icontains=q)
            | Q(maternal_surname__icontains=q) | Q(doc_number__icontains=q))
        if request.user.role == Role.TEACHER:
            sq = sq.filter(enrollments__section__in=sections_for(request.user)).distinct()
        for s in sq[:6]:
            out.append({"type": "Estudiante", "label": s.full_name, "sub": s.doc_number,
                        "url": reverse("students:student_detail", args=[s.pk])})
        if request.user.role in (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.EVALUATOR):
            for t in Teacher.objects.active().filter(
                    Q(first_name__icontains=q) | Q(paternal_surname__icontains=q))[:4]:
                out.append({"type": "Personal", "label": t.full_name, "sub": t.get_staff_type_display(),
                            "url": reverse("teachers:teacher_edit", args=[t.pk])})
        for b in Book.objects.filter(Q(title__icontains=q) | Q(author__icontains=q))[:4]:
            out.append({"type": "Libro", "label": b.title, "sub": b.author,
                        "url": reverse("library:book_list") + f"?q={b.title}"})
        return Response(out)


def error_403(request, exception=None):
    return render(request, "403.html", status=403)
