from django.contrib import admin

from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("full_name", "doc_type", "doc_number", "birth_date", "is_active")
    search_fields = ("first_name", "paternal_surname", "maternal_surname", "doc_number")
