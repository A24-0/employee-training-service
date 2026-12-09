"""Общие фикстуры проекта.

Фикстуры создают тестовых пользователей, курсы и назначения в тестовой
базе данных pytest-django: каждый тест получает чистую базу, а объекты
создаются только тем тестам, которым они нужны.
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client
from django.utils import timezone

from courses.models import Course
from enrollments.models import Enrollment

User = get_user_model()

DEMO_PASSWORD = "training12345"


@pytest.fixture
def api_client() -> Client:
    """Тестовый клиент Django для проверки HTTP-запросов."""
    return Client()


@pytest.fixture
def user(db):
    """Обычный сотрудник с назначениями."""
    return User.objects.create_user(
        username="ivanov",
        password=DEMO_PASSWORD,
        full_name="Иванов Иван Иванович",
        department="Отдел контроля качества",
        email="ivanov@training.local",
    )


@pytest.fixture
def other_user(db):
    """Второй сотрудник: нужен для проверки разграничения доступа."""
    return User.objects.create_user(
        username="petrova",
        password=DEMO_PASSWORD,
        full_name="Петрова Мария Сергеевна",
        department="Отдел продаж",
        email="petrova@training.local",
    )


@pytest.fixture
def manager(db):
    """Менеджер обучения: состоит в группе с правом отмены чужих назначений."""
    employee = User.objects.create_user(
        username="manager",
        password=DEMO_PASSWORD,
        full_name="Сидоров Пётр Алексеевич",
        department="Учебный центр",
    )
    group, _ = Group.objects.get_or_create(name="Менеджеры обучения")
    group.permissions.add(
        Permission.objects.get(
            content_type__app_label="enrollments",
            codename="cancel_any_enrollment",
        )
    )
    employee.groups.add(group)
    return employee


@pytest.fixture
def auth_client(user) -> Client:
    """Клиент, авторизованный как обычный сотрудник."""
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def manager_client(manager) -> Client:
    """Клиент, авторизованный как менеджер обучения."""
    client = Client()
    client.force_login(manager)
    return client


@pytest.fixture
def python_course(db) -> Course:
    return Course.objects.create(
        title="Основы Python",
        category="Разработка",
        total_lessons=10,
    )


@pytest.fixture
def qa_course(db) -> Course:
    return Course.objects.create(
        title="Тестирование ПО",
        category="Качество",
        total_lessons=4,
    )


@pytest.fixture
def enrollment(user, python_course) -> Enrollment:
    """Активное назначение сотрудника на курс."""
    return Enrollment.objects.create(
        employee=user,
        course=python_course,
        deadline=timezone.localdate() + timedelta(days=10),
        total_questions=10,
    )


@pytest.fixture
def foreign_enrollment(other_user, qa_course) -> Enrollment:
    """Назначение другого сотрудника."""
    return Enrollment.objects.create(
        employee=other_user,
        course=qa_course,
        deadline=timezone.localdate() + timedelta(days=10),
        total_questions=8,
    )
