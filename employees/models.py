from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse


class Employee(AbstractUser):
    """Сотрудник сервиса обучения — пользовательская модель проекта.

    Наследует AbstractUser: получает имя пользователя, пароль, почту,
    признаки is_active/is_staff/is_superuser, группы и разрешения Django,
    а собственные поля добавляет к ним. Модель указана в настройке
    AUTH_USER_MODEL, поэтому используется всей подсистемой аутентификации.
    """

    full_name = models.CharField(
        max_length=200,
        verbose_name="ФИО",
    )
    department = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Отдел",
    )

    class Meta(AbstractUser.Meta):
        ordering = ["full_name"]
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"

    def __str__(self) -> str:
        return self.full_name or self.username

    def get_absolute_url(self) -> str:
        return reverse("employees:profile")

    @property
    def display_name(self) -> str:
        """Подпись для карточек и шапки сайта."""
        if self.full_name and self.department:
            return f"{self.full_name} ({self.department})"
        return self.full_name or self.username
