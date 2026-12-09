#!/usr/bin/env bash
# Демонстрация ПР12: модель -> makemigrations -> migrate, данные и формы.
# Запуск из корня проекта:  source .venv/bin/activate && bash demo_pr12.sh
set -u
cd "$(dirname "$0")"

echo '=========== 1. МОДЕЛЬ ИЗМЕНЕНА ==========='
echo 'Поле description в courses/models.py: показать в редакторе, затем:'
python manage.py makemigrations courses
echo '(если миграция 0006 уже создана — будет "No changes detected": файл-описание уже есть)'

echo
echo '=========== 2. ЧТО ЗАПИСАНО В ФАЙЛ МИГРАЦИИ ==========='
python manage.py sqlmigrate courses 0006

echo
echo '=========== 3. ПРИМЕНЕНИЕ К БАЗЕ ==========='
python manage.py migrate courses
python manage.py showmigrations courses

echo
echo '--- схема таблицы: колонка description (TEXT NOT NULL DEFAULT "") ---'
sqlite3 db.sqlite3 "PRAGMA table_info(courses_course);"
echo '--- старые строки получили значение по умолчанию ---'
sqlite3 -header -column db.sqlite3 "SELECT id, title, length(description) AS len_desc FROM courses_course;"

echo
echo '=========== 4. МИГРАЦИЯ ДАННЫХ: is_cancelled -> status ==========='
echo '--- текущие статусы ---'
sqlite3 -header -column db.sqlite3 "SELECT status, count(*) AS cnt FROM enrollments_enrollment GROUP BY status;"
echo '--- какие записи завершены: все уроки пройдены ---'
sqlite3 -header -column db.sqlite3 "SELECT e.id, e.lessons_completed, c.total_lessons, e.status
  FROM enrollments_enrollment e JOIN courses_course c ON c.id = e.course_id
  ORDER BY e.status, e.id;"
echo
echo '--- откат к 0002: status исчезает, is_cancelled возвращается (reverse_statuses) ---'
python manage.py migrate enrollments 0002
sqlite3 -header -column db.sqlite3 "SELECT is_cancelled, count(*) AS cnt FROM enrollments_enrollment GROUP BY is_cancelled;"
echo '--- повторный migrate: 0003 пересчитывает данные из is_cancelled и lessons_completed ---'
python manage.py migrate enrollments
sqlite3 -header -column db.sqlite3 "SELECT status, count(*) AS cnt FROM enrollments_enrollment GROUP BY status;"

echo
echo '=========== 5. ПРОВЕРКИ ==========='
python manage.py check
python manage.py makemigrations --check --dry-run
echo 'Готово: http://127.0.0.1:8000/enrollments/'
