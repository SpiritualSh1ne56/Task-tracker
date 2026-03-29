from django.urls import path

from . import views

app_name = "app"

urlpatterns = [
    path("", views.main, name="home"),
    path("tasks/", views.task_list, name="task-list"),
    path("tasks/create/", views.task_create, name="task-create"),
    path("tasks/<int:pk>/", views.task_detail, name="task-detail"),
    path("tasks/<int:pk>/edit/", views.task_update, name="task-update"),
    path("tasks/<int:pk>/toggle-status/", views.task_toggle_status, name="task-toggle-status"),
    path("tasks/<int:pk>/move/", views.task_move, name="task-move"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="task-delete"),
]
