from apps.configuration.models import Institution


def panel(request):
    ctx = {"institution": Institution.get()}
    u = getattr(request, "user", None)
    if u is not None and u.is_authenticated:
        from apps.notifications.models import Notification
        ctx["unread_notifications"] = Notification.objects.filter(user=u, is_read=False).count()
        if u.is_superadmin:
            from apps.accounts.models import Status, User
            ctx["pending_users"] = User.objects.filter(status=Status.PENDING).count()
    return ctx
