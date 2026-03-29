from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


def teams(request: WSGIRequest):
    context = {}
    return render(request, "pages/teams.html", context)


def index(request: WSGIRequest):
    context = {}
    return render(request, "pages/index.html", context)