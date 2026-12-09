"""Тесты разграничения доступа к назначениям."""

from django.urls import reverse

from enrollments.models import Enrollment


PROTECTED_URLS = [
    ("enrollments:list", None),
    ("enrollments:create", None),
    ("employees:profile", None),
    ("employees:profile_edit", None),
    ("employees:password_change", None),
]


def test_anonymous_is_redirected_to_login(api_client):
    for name, kwargs in PROTECTED_URLS:
        response = api_client.get(reverse(name, kwargs=kwargs))
        assert response.status_code == 302, name
        assert reverse("employees:login") in response.url, name


def test_anonymous_cannot_post_enrollment(api_client, python_course):
    response = api_client.post(reverse("enrollments:create"), {"course": python_course.pk})
    assert response.status_code == 302
    assert reverse("employees:login") in response.url
    assert Enrollment.objects.count() == 0


def test_anonymous_redirected_from_detail(api_client, enrollment):
    response = api_client.get(
        reverse("enrollments:detail", kwargs={"enrollment_id": enrollment.pk})
    )
    assert response.status_code == 302
    assert reverse("employees:login") in response.url


def test_user_sees_only_own_enrollments_in_list(auth_client, enrollment, foreign_enrollment):
    response = auth_client.get(reverse("enrollments:list"))
    ids = [item.pk for item in response.context["page_obj"].object_list]
    assert ids == [enrollment.pk]


def test_user_cannot_open_foreign_enrollment(auth_client, foreign_enrollment):
    response = auth_client.get(
        reverse("enrollments:detail", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 403


def test_user_cannot_edit_foreign_enrollment(auth_client, foreign_enrollment):
    response = auth_client.get(
        reverse("enrollments:edit", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 403


def test_user_cannot_cancel_foreign_enrollment(auth_client, foreign_enrollment):
    response = auth_client.post(
        reverse("enrollments:cancel", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 403


def test_manager_can_open_foreign_enrollment(manager_client, foreign_enrollment):
    response = manager_client.get(
        reverse("enrollments:detail", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 200
