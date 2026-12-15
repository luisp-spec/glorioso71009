from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AppUserAdmin(UserAdmin):
    list_display = ("username", "last_name", "first_name", "role", "status", "is_active")
    list_filter = ("role", "status", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Sistema", {"fields": ("role", "status")}),)
