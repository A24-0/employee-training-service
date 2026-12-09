"""Тесты модели, менеджера и QuerySet назначений."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from enrollments.models import Enrollment

User = get_user_model()


def test_enrollment_str_contains_employee_and_course(enrollment):
    text = str(enrollment)
    assert enrollment.employee.full_name in text
    assert enrollment.course.title in text


def test_default_status_is_active(enrollment):
    assert enrollment.status == Enrollment.Status.ACTIVE


def test_record_progress_marks_completed(enrollment):
    enrollment.record_progress(
        lessons_completed=enrollment.course.total_lessons,
        correct_answers=9,
    )
    enrollment.refresh_from_db()
    assert enrollment.status == Enrollment.Status.COMPLETED
    assert enrollment.accuracy() == 90


def test_cancel_keeps_record(enrollment):
    enrollment.cancel()
    enrollment.refresh_from_db()
    assert enrollment.status == Enrollment.Status.CANCELLED
    assert Enrollment.objects.count() == 1


def test_manager_filters_by_status(enrollment, foreign_enrollment):
    foreign_enrollment.cancel()
    assert list(Enrollment.objects.active()) == [enrollment]
    assert list(Enrollment.objects.cancelled()) == [foreign_enrollment]


def test_overdue_contains_expired_active_enrollment(user, python_course):
    expired = Enrollment.objects.create(
        employee=user,
        course=python_course,
        deadline=timezone.localdate() - timedelta(days=1),
        total_questions=10,
    )
    assert expired in Enrollment.objects.overdue()


def test_with_related_returns_employee_and_course(enrollment):
    loaded = Enrollment.objects.with_related().get(pk=enrollment.pk)
    assert loaded.employee.full_name
    assert loaded.course.title


def test_custom_permission_is_created(db):
    from django.contrib.auth.models import Permission

    assert Permission.objects.filter(
        content_type__app_label="enrollments",
        codename="cancel_any_enrollment",
    ).exists()


def test_accuracy_returns_zero_without_questions(user, python_course):
    enrollment = Enrollment.objects.create(
        employee=user,
        course=python_course,
        deadline=timezone.localdate() + timedelta(days=5),
        total_questions=0,
    )
    assert enrollment.accuracy() == 0
