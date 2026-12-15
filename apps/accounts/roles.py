"""Roles y conjuntos de roles usados para controlar el acceso a cada módulo."""
from django.db import models


class Role(models.TextChoices):
    SUPERADMIN = "SUPERADMIN", "Superadministrador"
    DIRECTOR = "DIRECTOR", "Director"
    TEACHER = "DOCENTE", "Docente"
    STAFF = "ADMINISTRATIVO", "Personal administrativo"
    GUARDIAN = "APODERADO", "Padre o apoderado"
    EVALUATOR = "EVALUADOR", "Evaluador externo (solo consulta)"
    VISITOR = "VISITANTE", "Visitante (usuario externo)"
    NONE = "SIN_ROL", "Sin rol asignado"


# Roles que el administrador puede asignar desde la interfaz (SUPERADMIN nunca).
ASSIGNABLE_ROLES = [r for r in Role.choices if r[0] not in (Role.SUPERADMIN, Role.NONE)]  # incluye VISITANTE

SA = Role.SUPERADMIN
DIR = Role.DIRECTOR
DOC = Role.TEACHER
ADM = Role.STAFF
APO = Role.GUARDIAN
EVA = Role.EVALUATOR
VIS = Role.VISITOR

# Conjuntos reutilizables
ADMIN_ONLY = (SA,)
MANAGE = (SA, ADM)                      # escritura administrativa (biblioteca, horarios, personal)
ENROLL = (SA, DIR, ADM)                 # matrículas y registro de estudiantes/apoderados
VIEW_INSTITUTION = (SA, DIR, ADM, EVA)  # consulta institucional completa
VIEW_WITH_TEACHER = (SA, DIR, ADM, DOC, EVA)
ACADEMIC_WRITE = (SA, DOC)              # asistencia / evaluaciones
REPORTS = (SA, DIR, ADM)                # no incluye al evaluador externo (no exporta)
