from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
from django.utils import timezone
from .models import TeamMember, UserStats, Task
def leaders_page(request: WSGIRequest):
    context={}
    return render(request, 'leaderboard.html', context)

def main_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/main_page.html", context)


def task_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/task_page.html", context)


def profile_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile_page.html", context)


def teams_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams_page.html", context)


def minigame_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/minigame_page.html", context)


def rating_page(request: WSGIRequest):
    context = {
        'pagename': "Таблица лидеров",
        'users': [],
        'teams_rating': [],
        'user_count': 0,
        'team_count': 0,
    }

    return render(request, "pages/rating_page.html", context)


def settings_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/settings_page.html", context)
