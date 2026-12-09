from django.urls import path

from . import views

app_name = "courses"

# Классовые представления подключаются через as_view()
urlpatterns = [
    path("", views.CourseListView.as_view(), name="list"),
    path("available/", views.available_courses, name="available"),
    path("create/", views.CourseCreateView.as_view(), name="create"),
    path("<slug:slug>/", views.CourseDetailView.as_view(), name="detail"),
]
