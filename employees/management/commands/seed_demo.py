"""Демонстрационные данные сервиса обучения.

Команда создаёт пользователей-сотрудников, курсы и назначения, а также
группу «Менеджеры обучения» с разрешениями. Повторный запуск не дублирует
записи: используются get_or_create и update_or_create по идентификаторам.
"""

from datetime import date

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from courses.models import Course
from employees.models import Employee
from enrollments.models import Enrollment

DEMO_PASSWORD = "training12345"

EMPLOYEES = [
    (1, "ivanov", "Иванов Иван Иванович", "Отдел контроля качества", "ivanov@training.local"),
    (2, "petrova", "Петрова Мария Сергеевна", "Отдел продаж", "petrova@training.local"),
    (3, "sidorov", "Сидоров Пётр Алексеевич", "Отдел продаж", "sidorov@training.local"),
]

COURSES = [
    (1, "Основы Python", "Разработка", 10, "Синтаксис, типы данных и первые программы."),
    (2, "Информационная безопасность", "Безопасность", 6, "Пароли, фишинг и работа с данными."),
    (3, "Деловая переписка", "Коммуникации", 8, "Письма, протоколы и деловой этикет."),
    (4, "Цифровая грамотность", "Базовые навыки", 12, "Файлы, таблицы и онлайн-сервисы."),
]

# (id, employee_id, course_id, deadline, lessons_completed,
#  total_questions, correct_answers, status)
ENROLLMENTS = [
    (1, 1, 1, date(2026, 12, 31), 10, 10, 9, "completed"),
    (2, 2, 2, date(2026, 11, 15), 3, 10, 6, "active"),
    (3, 1, 3, date(2026, 10, 1), 2, 10, 5, "cancelled"),
    (4, 2, 1, date(2026, 11, 30), 6, 10, 7, "active"),
    (5, 3, 2, date(2026, 12, 15), 6, 10, 9, "completed"),
    (6, 1, 2, date(2026, 10, 15), 4, 10, 6, "active"),
    (7, 3, 3, date(2027, 6, 1), 0, 10, 0, "active"),
]


class Command(BaseCommand):
    help = "Создаёт демонстрационные данные: сотрудников-пользователей, курсы, назначения"

    def handle(self, *args, **options):
        for pk, username, full_name, department, email in EMPLOYEES:
            employee, created = Employee.objects.get_or_create(
                username=username,
                defaults={
                    "id": pk,
                    "full_name": full_name,
                    "department": department,
                    "email": email,
                },
            )
            if created:
                employee.set_password(DEMO_PASSWORD)
                employee.save()
            self.stdout.write(f"сотрудник {username}: {'создан' if created else 'уже есть'}")

        for pk, title, category, lessons, description in COURSES:
            course, created = Course.objects.get_or_create(
                title=title,
                defaults={
                    "id": pk,
                    "category": category,
                    "total_lessons": lessons,
                    "description": description,
                },
            )
            if not created and not course.slug:
                course.save()
            self.stdout.write(f"курс «{title}»: {'создан' if created else 'уже есть'}")

        for (pk, employee_id, course_id, deadline, lessons,
             total_questions, correct_answers, status) in ENROLLMENTS:
            Enrollment.objects.update_or_create(
                pk=pk,
                defaults={
                    "employee_id": employee_id,
                    "course_id": course_id,
                    "deadline": deadline,
                    "lessons_completed": lessons,
                    "total_questions": total_questions,
                    "correct_answers": correct_answers,
                    "status": status,
                },
            )
        self.stdout.write(f"назначений в базе: {Enrollment.objects.count()}")

        group, _ = Group.objects.get_or_create(name="Менеджеры обучения")
        permissions = Permission.objects.filter(
            content_type__app_label="enrollments",
            codename__in=[
                "view_enrollment",
                "change_enrollment",
                "cancel_any_enrollment",
            ],
        )
        group.permissions.set(permissions)
        self.stdout.write(
            f"группа «{group.name}»: разрешений {group.permissions.count()}"
        )

        admin, created = Employee.objects.get_or_create(
            username="admin",
            defaults={
                "full_name": "Администратор сервиса",
                "department": "Учебный центр",
                "email": "admin@training.local",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("admin12345")
            admin.save()
        admin.groups.add(group)
        self.stdout.write("готово: логины ivanov / petrova / sidorov, пароль " + DEMO_PASSWORD)
