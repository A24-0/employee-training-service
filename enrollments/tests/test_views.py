"""Тесты представлений назначений: списки, фильтры, формы, отмена."""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from enrollments.models import Enrollment


def _payload(course, **overrides):
    data = {
        "course": course.pk,
        "deadline": (timezone.localdate() + timedelta(days=7)).isoformat(),
        "total_questions": 10,
        "lessons_completed": 0,
        "correct_answers": 0,
    }
    data.update(overrides)
    return data


def test_list_shows_only_own_enrollments(auth_client, enrollment, foreign_enrollment):
    response = auth_client.get(reverse("enrollments:list"))
    assert response.status_code == 200
    objects = list(response.context["page_obj"].object_list)
    assert objects == [enrollment]


def test_manager_sees_all_enrollments(manager_client, enrollment, foreign_enrollment):
    response = manager_client.get(reverse("enrollments:list"))
    objects = list(response.context["page_obj"].object_list)
    assert len(objects) == 2


def test_status_filter(auth_client, enrollment):
    response = auth_client.get(reverse("enrollments:list"), {"status": "cancelled"})
    assert response.context["page_obj"].paginator.count == 0
    response = auth_client.get(reverse("enrollments:list"), {"status": "active"})
    assert response.context["page_obj"].paginator.count == 1


def test_search_by_employee_name(auth_client, enrollment):
    response = auth_client.get(reverse("enrollments:list"), {"q": "Иванов"})
    assert response.context["page_obj"].paginator.count == 1
    response = auth_client.get(reverse("enrollments:list"), {"q": "Сидоров"})
    assert response.context["page_obj"].paginator.count == 0


def test_sort_by_deadline_desc(auth_client, user, python_course, qa_course):
    Enrollment.objects.create(
        employee=user, course=python_course,
        deadline=timezone.localdate() + timedelta(days=1), total_questions=10,
    )
    Enrollment.objects.create(
        employee=user, course=qa_course,
        deadline=timezone.localdate() + timedelta(days=20), total_questions=10,
    )
    response = auth_client.get(reverse("enrollments:list"), {"sort": "-deadline"})
    deadlines = [item.deadline for item in response.context["page_obj"].object_list]
    assert deadlines == sorted(deadlines, reverse=True)


def test_pagination_splits_list(auth_client, user, python_course, qa_course):
    for _ in range(7):
        Enrollment.objects.create(
            employee=user, course=python_course,
            deadline=timezone.localdate() + timedelta(days=5), total_questions=10,
        )
    Enrollment.objects.update(status=Enrollment.Status.COMPLETED)
    response = auth_client.get(reverse("enrollments:list"))
    assert response.context["page_obj"].paginator.num_pages == 2
    assert len(response.context["page_obj"].object_list) == 5


def test_pagination_keeps_filter_parameters(auth_client, user, python_course):
    for _ in range(7):
        Enrollment.objects.create(
            employee=user, course=python_course,
            deadline=timezone.localdate() + timedelta(days=5), total_questions=10,
        )
    Enrollment.objects.update(status=Enrollment.Status.COMPLETED)
    response = auth_client.get(reverse("enrollments:list"), {"sort": "-deadline"})
    content = response.content.decode()
    assert "sort=-deadline&amp;page=2" in content


def test_detail_shows_own_enrollment(auth_client, enrollment):
    response = auth_client.get(
        reverse("enrollments:detail", kwargs={"enrollment_id": enrollment.pk})
    )
    assert response.status_code == 200
    assert response.context["enrollment"] == enrollment


def test_detail_of_foreign_enrollment_is_forbidden(auth_client, foreign_enrollment):
    response = auth_client.get(
        reverse("enrollments:detail", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 403
    assert "403 – доступ запрещён" in response.content.decode()


def test_detail_of_missing_enrollment_returns_site_404(auth_client):
    response = auth_client.get(reverse("enrollments:detail", kwargs={"enrollment_id": 999}))
    assert response.status_code == 404
    assert "404 – страница не найдена" in response.content.decode()


def test_create_assigns_current_user_and_redirects(auth_client, user, python_course):
    response = auth_client.post(
        reverse("enrollments:create"), _payload(python_course)
    )
    assert response.status_code == 302
    enrollment = Enrollment.objects.get()
    assert enrollment.employee == user
    assert response.url == reverse(
        "enrollments:detail", kwargs={"enrollment_id": enrollment.pk}
    )


def test_create_shows_error_for_past_deadline(auth_client, python_course):
    response = auth_client.post(
        reverse("enrollments:create"),
        _payload(python_course, deadline=(timezone.localdate() - timedelta(days=1)).isoformat()),
    )
    assert response.status_code == 200
    assert "прошедшую дату" in response.content.decode()
    assert Enrollment.objects.count() == 0


def test_create_rejects_duplicate_active_enrollment(auth_client, enrollment):
    response = auth_client.post(
        reverse("enrollments:create"), _payload(enrollment.course)
    )
    assert response.status_code == 200
    assert "уже есть активное назначение" in response.content.decode()
    assert Enrollment.objects.count() == 1


def test_edit_updates_own_enrollment(auth_client, enrollment):
    response = auth_client.post(
        reverse("enrollments:edit", kwargs={"enrollment_id": enrollment.pk}),
        _payload(enrollment.course, total_questions=20),
    )
    enrollment.refresh_from_db()
    assert response.status_code == 302
    assert enrollment.total_questions == 20


def test_edit_of_foreign_enrollment_is_forbidden(auth_client, foreign_enrollment):
    response = auth_client.get(
        reverse("enrollments:edit", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    assert response.status_code == 403


def test_cancel_changes_status_and_keeps_record(auth_client, enrollment):
    response = auth_client.post(
        reverse("enrollments:cancel", kwargs={"enrollment_id": enrollment.pk})
    )
    enrollment.refresh_from_db()
    assert response.status_code == 302
    assert enrollment.status == Enrollment.Status.CANCELLED
    assert Enrollment.objects.count() == 1


def test_cancel_of_foreign_enrollment_is_forbidden(auth_client, foreign_enrollment):
    response = auth_client.post(
        reverse("enrollments:cancel", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    foreign_enrollment.refresh_from_db()
    assert response.status_code == 403
    assert foreign_enrollment.status == Enrollment.Status.ACTIVE


def test_manager_can_cancel_foreign_enrollment(manager_client, foreign_enrollment):
    response = manager_client.post(
        reverse("enrollments:cancel", kwargs={"enrollment_id": foreign_enrollment.pk})
    )
    foreign_enrollment.refresh_from_db()
    assert response.status_code == 302
    assert foreign_enrollment.status == Enrollment.Status.CANCELLED


def test_cancel_requires_post(auth_client, enrollment):
    response = auth_client.get(
        reverse("enrollments:cancel", kwargs={"enrollment_id": enrollment.pk})
    )
    assert response.status_code == 405


def test_statistics_counts_statuses(api_client, enrollment, foreign_enrollment):
    foreign_enrollment.cancel()
    response = api_client.get(reverse("enrollments:statistics"))
    assert response.status_code == 200
    assert response.context["active_count"] == 1
    assert response.context["cancelled_count"] == 1
