from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


def team(request: WSGIRequest):
    context = {}
    return render(request, "pages/team.html", context)

def teams(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams.html", context)


def index(request: WSGIRequest):
    context = {}
    return render(request, "pages/index.html", context)

def create_task(request: WSGIRequest):
    context = {}
    return render(request, "pages/create_task.html", context)

def tasks(request: WSGIRequest):
    context = {}
    return render(request, "pages/tasks.html", context)

def profile(request: WSGIRequest):
    context = {}
    return render(request, "pages/profile.html", context)