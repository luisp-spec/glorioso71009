def notify_user(user, title, message, url=""):
    from .models import Notification
    return Notification.objects.create(user=user, title=title, message=message, url=str(url))


def notify_superadmins(title, message, url=""):
    from apps.accounts.models import User
    for u in User.objects.filter(is_superuser=True, is_active=True):
        notify_user(u, title, message, url)
