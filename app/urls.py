from django.urls import path

from . import views

app_name = "app"

urlpatterns = [
    path("", views.main, name="home"),
    path("projects/", views.project_list, name="project-list"),
    path("projects/create/", views.project_create, name="project-create"),
    path("projects/<int:pk>/edit/", views.project_update, name="project-update"),
    path("projects/<int:pk>/", views.project_detail, name="project-detail"),
    #path("tasks/", views.task_list, name="task-list"),
    path("tasks/create/", views.task_create, name="task-create"),
    path("tasks/<int:pk>/", views.task_detail, name="task-detail"),
    path("tasks/<int:pk>/edit/", views.task_update, name="task-update"),
    path("tasks/<int:pk>/move/", views.task_move, name="task-move"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="task-delete"),
    path("team/", views.team, name="team-page"),
    path("team/choice/", views.team_choice, name="team_choice"),
    path("team/create/", views.team_create, name="team_create"),
    path("team/join/", views.team_join, name="team_join"),
    path("team/edit/", views.team_edit, name="team-edit"),
    path("team/member/<int:member_id>/remove/", views.team_member_remove_confirm, name="team-member-remove-confirm"),
    path("team/delete/", views.team_delete, name="team-delete"),
    #path("teams/", views.teams, name="teams"),
    path("profile/", views.profile, name="profile-page"),
    path('rating_page/', views.rating_page, name='rating'),
    path('shop/', views.shop_page, name='shop'),
]
