from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count, Q

from enrollments.models import Enrollment

from .models import Employee


class EnrollmentInline(admin.TabularInline):
    # Назначения, связанные с текущим сотрудником
    model = Enrollment
    fields = ("course", "deadline", "status", "lessons_completed")
    readonly_fields = ("course", "deadline")
    extra = 0
    can_delete = False
    show_change_link = True


@admin.register(Employee)
class EmployeeAdmin(UserAdmin):
    """Сотрудник — пользовательская модель, поэтому панель наследует UserAdmin.

    Так в админке остаются штатные блоки «Права» и «Группы», смена пароля
    и хеширование при создании учётной записи; собственные поля сервиса
    обучения добавлены отдельным блоком.
    """

    list_display = (
        "username",
        "full_name",
        "department",
        "is_staff",
        "active_enrollments_count",
    )
    list_display_links = ("username",)
    search_fields = ("username", "full_name", "department", "email")
    list_filter = ("department", "is_staff", "is_superuser", "groups")
    ordering = ("full_name",)
    list_per_page = 10
    inlines = (EnrollmentInline,)
    fieldsets = UserAdmin.fieldsets + (
        ("Профиль сотрудника", {"fields": ("full_name", "department")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль сотрудника", {"fields": ("full_name", "department", "email")}),
    )

    @admin.display(description="Активные назначения")
    def active_enrollments_count(self, obj: Employee) -> int:
        return obj.active_count

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .annotate(
                active_count=Count(
                    "enrollments",
                    filter=Q(enrollments__status=Enrollment.Status.ACTIVE),
                )
            )
        )
