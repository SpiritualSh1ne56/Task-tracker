from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render
from .models import Task

# Create your views here.

def tasks_page(request: WSGIRequest):
    tasks = Task.objects.all()

    context = {"items" : tasks}
    return render(request, "tasks_page.html", context)
