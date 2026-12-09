"""Тесты представлений курсов: список, поиск, карточка, создание."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from courses.models import Course

# Тесты обращаются к базе: контекстные процессоры и формы читают данные
pytestmark = pytest.mark.django_db

PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_list_shows_courses(api_client, python_course, qa_course):
    response = api_client.get(reverse("courses:list"))
    assert response.status_code == 200
    assert response.context["page_obj"].paginator.count == 2


def test_search_filters_by_title(api_client, python_course, qa_course):
    response = api_client.get(reverse("courses:list"), {"q": "Python"})
    titles = [course.title for course in response.context["page_obj"].object_list]
    assert titles == ["Основы Python"]


def test_search_filters_by_category(api_client, python_course, qa_course):
    response = api_client.get(reverse("courses:list"), {"q": "Качество"})
    titles = [course.title for course in response.context["page_obj"].object_list]
    assert titles == ["Тестирование ПО"]


def test_detail_is_available_by_slug(api_client, python_course):
    response = api_client.get(python_course.get_absolute_url())
    assert response.status_code == 200
    assert response.context["course"] == python_course
    assert "Основы Python" in response.content.decode()


def test_unknown_slug_returns_site_404(api_client):
    response = api_client.get("/courses/no-such-course/")
    assert response.status_code == 404
    assert "404 – страница не найдена" in response.content.decode()


def test_create_course_with_cover(api_client):
    image = SimpleUploadedFile("cover.png", PNG, content_type="image/png")
    response = api_client.post(
        reverse("courses:create"),
        {"title": "Новый курс", "category": "Разработка", "total_lessons": 5, "cover": image},
    )
    assert response.status_code == 302
    course = Course.objects.get(title="Новый курс")
    assert course.cover.name.startswith("courses/")
    assert response.url == course.get_absolute_url()


def test_short_title_is_rejected(api_client):
    response = api_client.post(
        reverse("courses:create"),
        {"title": "AB", "category": "QA", "total_lessons": 5},
    )
    assert response.status_code == 200
    assert "не менее трёх символов" in response.content.decode()
