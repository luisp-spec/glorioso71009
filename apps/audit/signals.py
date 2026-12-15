"""Auditoría automática de altas, modificaciones y bajas en los modelos sensibles."""
from django.apps import apps as django_apps
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import post_delete, post_save, pre_save
from django.forms.models import model_to_dict

from .services import log_action

TRACKED = [
    "students.Student", "guardians.Guardian", "guardians.StudentGuardian", "teachers.Teacher",
    "teachers.TeachingAssignment", "enrollment.Enrollment", "academics.AcademicYear",
    "academics.Section", "academics.Period", "library.Book", "library.Loan",
    "configuration.Institution", "accounts.User", "portal.Announcement", "portal.PreEnrollmentRequest", "portal.Consulta",
]
SKIP_FIELDS = {"updated_at", "created_at", "password", "last_login"}


def _snapshot(instance):
    data = model_to_dict(instance)
    return {k: str(v) for k, v in data.items() if k not in SKIP_FIELDS}


def _pre_save(sender, instance, **kw):
    instance._audit_old = None
    if instance.pk:
        old = sender.objects.filter(pk=instance.pk).first()
        if old:
            instance._audit_old = _snapshot(old)


def _post_save(sender, instance, created, **kw):
    if created:
        log_action(None, "CREATE", instance)
        return
    old = getattr(instance, "_audit_old", None) or {}
    new = _snapshot(instance)
    diff = {k: {"antes": old.get(k), "despues": v} for k, v in new.items() if old.get(k) != v}
    if diff:
        log_action(None, "UPDATE", instance, changes=diff)


def _post_delete(sender, instance, **kw):
    log_action(None, "DELETE", instance)


def _login(sender, request, user, **kw):
    log_action(user, "LOGIN", user, "Inicio de sesión")


def _logout(sender, request, user, **kw):
    if user:
        log_action(user, "LOGOUT", user, "Cierre de sesión")


def _failed(sender, credentials, request=None, **kw):
    log_action(None, "LOGIN_FAILED", None, f"Intento fallido: {credentials.get('username', '')}"[:300])


def connect():
    for label in TRACKED:
        model = django_apps.get_model(label)
        pre_save.connect(_pre_save, sender=model, weak=False, dispatch_uid=f"a-pre-{label}")
        post_save.connect(_post_save, sender=model, weak=False, dispatch_uid=f"a-post-{label}")
        post_delete.connect(_post_delete, sender=model, weak=False, dispatch_uid=f"a-del-{label}")
    user_logged_in.connect(_login, dispatch_uid="a-login")
    user_logged_out.connect(_logout, dispatch_uid="a-logout")
    user_login_failed.connect(_failed, dispatch_uid="a-failed")


connect()
