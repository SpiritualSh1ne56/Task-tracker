from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
from django.shortcuts import render, redirect

from main.models import Profile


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

def login(request: WSGIRequest):
    context = {}

    if request.method == "POST":
        return redirect("/")
    return render(request, "pages/login.html", context)



def registration(request: WSGIRequest):
    context = {}
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        password_repeat = request.POST.get("password_repeat")


        if password == password_repeat:
            from django.contrib.auth.models import User
            user = User.objects.create_user(username, password)
            user.save()
            Profile.objects.create(user=user, display_name=user.username)
            return redirect("/")
    return render(request, "pages/registration.html", context)
