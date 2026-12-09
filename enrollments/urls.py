from django.urls import path

from . import views

app_name = "enrollments"

# Классовые представления подключаются через as_view(): он превращает класс
# в вызываемую функцию, которую ожидает маршрутизатор Django
urlpatterns = [
    path("", views.EnrollmentListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("create/", views.EnrollmentCreateView.as_view(), name="create"),
    path(
        "<int:enrollment_id>/",
        views.EnrollmentDetailView.as_view(),
        name="detail",
    ),
    path(
        "<int:enrollment_id>/edit/",
        views.EnrollmentUpdateView.as_view(),
        name="edit",
    ),
    path("<int:enrollment_id>/cancel/", views.enrollment_cancel, name="cancel"),
]
