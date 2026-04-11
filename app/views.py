from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.decorators import login_required
from django.db import OperationalError, ProgrammingError
from django.db.models import Q
from django.shortcuts import render

DATABASE_ERRORS = (OperationalError, ProgrammingError)


def _build_profile(user):
    profile = getattr(user, "profile", None)
    if profile is not None:
        return profile

    return SimpleNamespace(
        display_name=user.get_username(),
        bio="",
        timezone="Europe/Moscow",
    )


def _get_model(model_name):
    try:
        return apps.get_model("app", model_name)
    except LookupError:
        return None


@login_required
def account(request):
    """Render the account page with optional profile and progress data."""

    user = request.user
    profile = _build_profile(user)
    context = {
        "profile": profile,
        "total_tasks": 0,
        "completed_tasks": 0,
        "in_progress_tasks": 0,
        "user_level": 1,
        "user_xp": 0,
        "current_streak": 0,
        "longest_streak": 0,
        "team_count": 0,
        "recent_tasks": [],
    }

    TeamMember = _get_model("TeamMember")
    Task = _get_model("Task")
    UserStats = _get_model("UserStats")

    if TeamMember is None or Task is None:
        return render(request, "app/account.html", context)

    try:
        memberships = TeamMember.objects.filter(user=user)
        context["team_count"] = memberships.count()

        tasks = Task.objects.filter(author__user=user).distinct()
        context["total_tasks"] = tasks.count()
        context["completed_tasks"] = tasks.filter(status="done").count()
        context["in_progress_tasks"] = tasks.filter(
            Q(status="in_progress") | Q(status="review")
        ).count()
        context["recent_tasks"] = tasks.order_by("-updated_at")[:5]

        if UserStats is not None:
            stats = UserStats.objects.filter(user__user=user).first()
            if stats is not None:
                context["user_level"] = stats.level
                context["user_xp"] = stats.xp
                context["current_streak"] = stats.current_streak
                context["longest_streak"] = stats.longest_streak
                context["completed_tasks"] = stats.completed_tasks
    except DATABASE_ERRORS:
        pass

    return render(request, "app/account.html", context)
