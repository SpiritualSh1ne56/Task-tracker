from django.urls import path
from . import views

app_name = "api"

urlpatterns = [
    path("auth/login/", views.api_login, name="api-login"),
    path("auth/check/", views.api_check_auth, name="api-check-auth"),
    path("users/profile/", views.api_profile, name="api-profile"),
    path("users/coins/", views.api_add_coins, name="api-add-coins"),
    path("users/coins/profile/", views.api_add_coins_profile, name="api-add-coins-profile"),
    path("users/stats/", views.api_user_stats, name="api-user-stats"),
    path("users/tasks/", views.api_user_tasks, name="api-user-tasks"),
    path("teams/<int:team_id>/reset-invite-code/", views.api_reset_team_invite_code, name="api-reset-invite-code"),
    path("llm/invoke/", views.api_llm_invoke, name="api-llm-invoke"),
]