"""Тесты пользовательской модели, регистрации, входа и профиля."""

from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

User = get_user_model()
PASSWORD = "training12345"

# Тесты обращаются к базе: контекстные процессоры и формы читают данные
pytestmark = pytest.mark.django_db


def test_user_model_is_custom():
    assert settings.AUTH_USER_MODEL == "employees.Employee"
    assert issubclass(User, get_user_model())


def test_user_str_returns_full_name(user):
    assert str(user) == "Иванов Иван Иванович"


def test_password_is_hashed(user):
    # Пароль хранится в виде хеша, а не открытым текстом
    assert user.password != PASSWORD
    assert user.check_password(PASSWORD)
    assert user.password.startswith(("pbkdf2_", "argon2", "scrypt", "bcrypt"))


def test_custom_fields_exist(user):
    assert user.full_name == "Иванов Иван Иванович"
    assert user.department == "Отдел контроля качества"
    assert user.is_active is True
    assert user.is_staff is False


def test_group_and_permissions(manager):
    assert Group.objects.filter(name="Менеджеры обучения").exists()
    assert manager.has_perm("enrollments.cancel_any_enrollment")


def test_regular_user_has_no_manager_permission(user):
    assert not user.has_perm("enrollments.cancel_any_enrollment")


def test_registration_creates_user(db, api_client):
    response = api_client.post(
        reverse("employees:register"),
        {
            "username": "newbie",
            "full_name": "Новиков Николай Николаевич",
            "department": "Отдел продаж",
            "email": "newbie@training.local",
            "password1": "djangoTraining2026",
            "password2": "djangoTraining2026",
        },
    )
    assert response.status_code == 302
    assert response.url == reverse("employees:register_done")
    created = User.objects.get(username="newbie")
    assert created.check_password("djangoTraining2026")
    assert created.full_name == "Новиков Николай Николаевич"


def test_registration_rejects_single_word_name(db, api_client):
    response = api_client.post(
        reverse("employees:register"),
        {
            "username": "newbie2",
            "full_name": "Николай",
            "department": "Отдел продаж",
            "email": "newbie2@training.local",
            "password1": "djangoTraining2026",
            "password2": "djangoTraining2026",
        },
    )
    assert response.status_code == 200
    assert "фамилию и имя" in response.content.decode()
    assert not User.objects.filter(username="newbie2").exists()


def test_registration_rejects_duplicate_email(db, api_client, user):
    response = api_client.post(
        reverse("employees:register"),
        {
            "username": "newbie3",
            "full_name": "Новиков Николай Николаевич",
            "department": "Отдел продаж",
            "email": user.email,
            "password1": "djangoTraining2026",
            "password2": "djangoTraining2026",
        },
    )
    assert response.status_code == 200
    assert "уже зарегистрирован" in response.content.decode()


def test_registration_rejects_password_mismatch(db, api_client):
    response = api_client.post(
        reverse("employees:register"),
        {
            "username": "newbie4",
            "full_name": "Новиков Николай Николаевич",
            "email": "newbie4@training.local",
            "password1": "djangoTraining2026",
            "password2": "djangoTraining2027",
        },
    )
    assert response.status_code == 200
    assert not User.objects.filter(username="newbie4").exists()


def test_login_page_is_available(api_client):
    response = api_client.get(reverse("employees:login"))
    assert response.status_code == 200
    assert "Вход" in response.content.decode()


def test_login_with_valid_credentials(db, api_client, user):
    response = api_client.post(
        reverse("employees:login"),
        {"username": "ivanov", "password": PASSWORD},
    )
    assert response.status_code == 302
    assert response.url == reverse(settings.LOGIN_REDIRECT_URL)


def test_login_with_invalid_credentials(db, api_client, user):
    response = api_client.post(
        reverse("employees:login"),
        {"username": "ivanov", "password": "wrong-password"},
    )
    assert response.status_code == 200
    assert "Неверное имя пользователя или пароль" in response.content.decode()


def test_logout_requires_post_and_ends_session(auth_client):
    response = auth_client.post(reverse("employees:logout"))
    assert response.status_code == 302
    assert auth_client.get(reverse("employees:profile")).status_code == 302


def test_profile_shows_current_user(auth_client, user):
    response = auth_client.get(reverse("employees:profile"))
    assert response.status_code == 200
    assert response.context["employee"] == user
    assert "Иванов Иван Иванович" in response.content.decode()


def test_profile_edit_updates_own_data(auth_client, user):
    response = auth_client.post(
        reverse("employees:profile_edit"),
        {
            "full_name": "Иванов Иван Петрович",
            "department": "Отдел обучения",
            "email": "ivanov2@training.local",
            "first_name": "Иван",
            "last_name": "Иванов",
        },
    )
    user.refresh_from_db()
    assert response.status_code == 302
    assert user.full_name == "Иванов Иван Петрович"
    assert user.department == "Отдел обучения"


def test_profile_edit_rejects_duplicate_email(auth_client, user, other_user):
    response = auth_client.post(
        reverse("employees:profile_edit"),
        {
            "full_name": user.full_name,
            "department": user.department,
            "email": other_user.email,
            "first_name": "",
            "last_name": "",
        },
    )
    assert response.status_code == 200
    assert "уже зарегистрирован" in response.content.decode()


def test_password_change_updates_password(auth_client, user):
    response = auth_client.post(
        reverse("employees:password_change"),
        {
            "old_password": PASSWORD,
            "new_password1": "djangoTraining2027",
            "new_password2": "djangoTraining2027",
        },
    )
    user.refresh_from_db()
    assert response.status_code == 302
    assert user.check_password("djangoTraining2027")


def test_password_reset_writes_email_to_file(db, api_client, user, tmp_path, settings):
    # Файловый почтовый бэкенд сохраняет письмо в каталог EMAIL_FILE_PATH
    settings.EMAIL_FILE_PATH = str(tmp_path)
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    response = api_client.post(
        reverse("employees:password_reset"), {"email": user.email}
    )
    assert response.status_code == 302
    letters = list(Path(tmp_path).glob("*.log"))
    assert len(letters) == 1
    text = letters[0].read_text(encoding="utf-8")
    assert "password/reset" in text
