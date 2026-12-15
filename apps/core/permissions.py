"""Alcance de datos por rol (qué secciones/estudiantes puede ver cada usuario)."""
from apps.accounts.roles import Role


def current_year():
    from apps.academics.models import AcademicYear
    return AcademicYear.objects.filter(is_current=True).first() or AcademicYear.objects.order_by("-year").first()


def sections_for(user, year=None):
    """Secciones que el usuario puede consultar/registrar."""
    from apps.academics.models import Section
    year = year or current_year()
    qs = Section.objects.select_related("grade", "academic_year")
    if year:
        qs = qs.filter(academic_year=year)
    if user.role == Role.TEACHER:
        qs = qs.filter(assignments__teacher__user=user, assignments__is_active=True).distinct()
    elif user.role in (Role.SUPERADMIN, Role.DIRECTOR, Role.STAFF, Role.EVALUATOR):
        pass
    else:
        qs = qs.none()
    return qs.order_by("grade__number", "letter")
