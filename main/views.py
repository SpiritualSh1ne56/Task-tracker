from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render


# Create your views here.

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
    context = {}
    return render(request, "pages/rating_page.html", context)


def settings_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/settings_page.html", context)


def shop_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/shop_page.html", context)

def error_page(request: WSGIRequest):
    context = {}
    return render(request, "pages/error_page.html", context)