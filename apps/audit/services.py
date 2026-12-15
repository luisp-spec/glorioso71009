from .middleware import current_ip, current_user
from .models import AuditLog


def log_action(user, action, obj=None, detail="", changes=None):
    user = user or current_user()
    if user is not None and not getattr(user, "is_authenticated", False):
        user = None
    AuditLog.objects.create(
        user=user, action=action,
        model_name=obj._meta.label if obj is not None else "",
        object_id=str(getattr(obj, "pk", "") or ""),
        object_repr=str(obj)[:250] if obj is not None else "",
        detail=detail[:300], changes=changes or {}, ip=current_ip(),
    )
