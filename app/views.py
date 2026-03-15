from django.core.handlers.wsgi import WSGIRequest
from django.shortcuts import render

def create_task(request: WSGIRequest):
    context = {}
    return render(request, "pages/create_task.html", context)

def index(request: WSGIRequest):
    context = {}
    return render(request, "pages/index.html", context)