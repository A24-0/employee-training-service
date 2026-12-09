from django.db import migrations


# =====================================================================
# ДЕМОНСТРАЦИЯ 2. МИГРАЦИЯ ДАННЫХ: is_cancelled (True/False) -> status
# =====================================================================
# Цепочка из трёх миграций:
#   0002 — AddField(status, default='active')  : колонка появилась, у ВСЕХ
#          строк стоит 'active' (значение по умолчанию, не смысл записи);
#   0003 — RunPython(migrate_statuses)         : данные ПЕРЕСЧИТАНЫ;
#   0004 — RemoveField(is_cancelled)           : старое поле удалено.
# Разделение обязательно: RemoveField необратим — после него исходное
# значение True/False брать неоткуда. Пока is_cancelled ещё в таблице,
# 0003 читает его и переносит смысл в status. Если удалить поле раньше,
# информация об отменах теряется безвозвратно, и уже никакая миграция
# не восстановит, какие назначения были отменены.
#
# Порядок операций внутри migrate_statuses для существующих записей:
#   1) is_cancelled = True   -> status = 'cancelled';
#   2) is_cancelled = False и lessons_completed >= total_lessons
#                            -> status = 'completed';
#   3) is_cancelled = False, уроки не все
#                            -> status = 'active'.
# Вопрос «при наличии завершённых бронирований»: завершённые назначения
# в старой схеме не имели отдельного флага — они определяются по данным
# (пройдены все уроки курса), поэтому восстанавливаются через
# select_related("course") и сравнение lessons_completed с total_lessons.
# Отмена имеет приоритет над завершением: отменённая запись не может
# считаться завершённой, даже если уроки были пройдены.
# apps.get_model(...) вместо прямого импорта модели — обязателен: миграция
# должна работать с ТОЙ версией модели, которая была на этом шаге истории,
# иначе при будущих изменениях старые миграции сломаются.
# =====================================================================


def migrate_statuses(apps, schema_editor):
    Enrollment = apps.get_model("enrollments", "Enrollment")
    # Отменённые назначения получают статус cancelled,
    # остальные — active, а при пройденных уроках — completed
    Enrollment.objects.filter(is_cancelled=True).update(status="cancelled")
    for enrollment in Enrollment.objects.filter(
        is_cancelled=False
    ).select_related("course"):
        if enrollment.lessons_completed >= enrollment.course.total_lessons:
            new_status = "completed"
        else:
            new_status = "active"
        Enrollment.objects.filter(pk=enrollment.pk).update(status=new_status)


def reverse_statuses(apps, schema_editor):
    Enrollment = apps.get_model("enrollments", "Enrollment")
    # Возвращаем булево поле при откате миграции
    Enrollment.objects.filter(status="cancelled").update(is_cancelled=True)
    Enrollment.objects.exclude(status="cancelled").update(is_cancelled=False)


class Migration(migrations.Migration):

    dependencies = [
        ("enrollments", "0002_enrollment_status_alter_enrollment_deadline"),
    ]

    operations = [
        migrations.RunPython(migrate_statuses, reverse_statuses),
    ]
