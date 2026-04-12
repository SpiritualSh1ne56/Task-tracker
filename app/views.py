from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render, redirect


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


def authorization_page(request: WSGIRequest):
    context = {}

    if request.method == "POST":
        return redirect("/")
    return render(request, "pages/authorization_page.html", context)



def authorization2_page(request: WSGIRequest):
    context = {}
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        password_repeat = request.POST.get("password_repeat")


        if password == password_repeat:
            from django.contrib.auth.models import User
            user = User.objects.create_user(username, password)
            user.save()
            return redirect("/")
    return render(request, "pages/authorization2_page.html", context)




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



