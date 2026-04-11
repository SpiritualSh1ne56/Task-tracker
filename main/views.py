from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


def team(request: WSGIRequest):
    context = {}
    return render(request, "pages/team.html", context)


def index(request: WSGIRequest):
    context = {}
    return render(request, "pages/index.html", context)